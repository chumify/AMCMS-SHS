import { get } from 'svelte/store';
import { env } from '$env/dynamic/public';
import { accessToken, clearAuth, refreshToken, updateAuthTokens, user } from '$stores/auth';
import { addToast } from '$stores/toast';

const API_BASE = env.PUBLIC_API_BASE_URL?.replace(/\/$/, '') || '/api';

type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

interface ApiOptions {
	body?: unknown;
	params?: Record<string, string | number | boolean | undefined>;
	headers?: Record<string, string>;
	skipAuth?: boolean;
}

interface ApiResponse<T> {
	data: T | null;
	error: string | null;
	status: number;
}

let refreshInFlight: Promise<boolean> | null = null;
const getResponseCache = new Map<string, ApiResponse<unknown>>();
const getRequestsInFlight = new Map<string, Promise<ApiResponse<unknown>>>();
let cacheGeneration = 0;
let activeUserId: string | null | undefined;
let activeAccessToken: string | null | undefined;

function invalidateApiCache(): void {
	cacheGeneration += 1;
	getResponseCache.clear();
	getRequestsInFlight.clear();
}

user.subscribe((currentUser) => {
	const nextUserId = currentUser?.id ?? null;
	if (activeUserId !== undefined && activeUserId !== nextUserId) invalidateApiCache();
	activeUserId = nextUserId;
});

accessToken.subscribe((token) => {
	if (activeAccessToken !== undefined && activeAccessToken !== token) invalidateApiCache();
	activeAccessToken = token;
});

function cloneApiResponse<T>(response: ApiResponse<T>): ApiResponse<T> {
	return {
		...response,
		data: response.data === null ? null : structuredClone(response.data)
	};
}

async function refreshAccessToken(): Promise<boolean> {
	const currentRefreshToken = get(refreshToken);
	if (!currentRefreshToken) return false;

	if (!refreshInFlight) {
		refreshInFlight = (async () => {
			const response = await fetch(
				`${API_BASE}/auth/refresh?token_str=${encodeURIComponent(currentRefreshToken)}`,
				{ method: 'POST' }
			);
			if (response.status === 400 || response.status === 401) return false;
			if (!response.ok) throw new Error(`Session refresh failed with status ${response.status}`);

			const tokens = (await response.json()) as {
				access_token?: string;
				refresh_token?: string;
			};
			if (!tokens.access_token) throw new Error('Session refresh returned no access token.');
			updateAuthTokens(tokens.access_token, tokens.refresh_token ?? currentRefreshToken);
			return true;
		})().finally(() => {
			refreshInFlight = null;
		});
	}

	return refreshInFlight;
}

/** Build query string from params */
function buildQueryString(params?: Record<string, string | number | boolean | undefined>): string {
	if (!params) return '';
	const searchParams = new URLSearchParams();
	for (const [key, value] of Object.entries(params)) {
		if (value !== undefined) {
			searchParams.append(key, String(value));
		}
	}
	const query = searchParams.toString();
	return query ? `?${query}` : '';
}

/** Core API request function */
async function request<T>(
	method: HttpMethod,
	endpoint: string,
	options: ApiOptions = {}
): Promise<ApiResponse<T>> {
	const { params, headers: customHeaders, skipAuth = false } = options;
	const url = `${API_BASE}${endpoint}${buildQueryString(params)}`;
	const shouldCache = method === 'GET' && typeof window !== 'undefined';
	const cacheKey = `${get(user)?.id ?? 'anonymous'}:${skipAuth ? 'public' : 'private'}:${url}:${JSON.stringify(customHeaders ?? {})}`;

	if (shouldCache) {
		const cached = getResponseCache.get(cacheKey);
		if (cached) return cloneApiResponse(cached as ApiResponse<T>);

		const pending = getRequestsInFlight.get(cacheKey);
		if (pending) return cloneApiResponse((await pending) as ApiResponse<T>);

		const generation = cacheGeneration;
		const pendingRequest = performRequest<T>(method, endpoint, options);
		getRequestsInFlight.set(cacheKey, pendingRequest as Promise<ApiResponse<unknown>>);
		try {
			const response = await pendingRequest;
			if (response.error === null && generation === cacheGeneration) {
				getResponseCache.set(cacheKey, cloneApiResponse(response));
			}
			return response;
		} finally {
			if (getRequestsInFlight.get(cacheKey) === pendingRequest) {
				getRequestsInFlight.delete(cacheKey);
			}
		}
	}

	const response = await performRequest<T>(method, endpoint, options);
	if (method !== 'GET' && response.error === null) invalidateApiCache();
	return response;
}

async function performRequest<T>(
	method: HttpMethod,
	endpoint: string,
	options: ApiOptions = {}
): Promise<ApiResponse<T>> {
	const { body, params, headers: customHeaders, skipAuth = false } = options;
	const token = get(accessToken);

	const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;
	const headers: Record<string, string> = {
		...(isFormData ? {} : { 'Content-Type': 'application/json' }),
		...customHeaders
	};

	if (!skipAuth && token) {
		headers['Authorization'] = 'Bearer ' + token;
	}

	const url = `${API_BASE}${endpoint}${buildQueryString(params)}`;

	try {
		let response = await fetch(url, {
			method,
			headers,
			body: body ? (isFormData ? body : JSON.stringify(body)) : undefined
		});

		// Refresh once on expiry; concurrent API calls share the same refresh request.
		if (response.status === 401 && !skipAuth) {
			if (await refreshAccessToken()) {
				const renewedToken = get(accessToken);
				if (renewedToken) {
					response = await fetch(url, {
						method,
						headers: { ...headers, Authorization: `Bearer ${renewedToken}` },
						body: body ? (isFormData ? body : JSON.stringify(body)) : undefined
					});
				}
			} else {
				clearAuth();
				if (typeof window !== 'undefined') window.location.href = '/login';
				return { data: null, error: 'Session expired. Please log in again.', status: 401 };
			}
		}

		// Parse response
		let data: T | null = null;
		const contentType = response.headers.get('content-type');
		if (contentType?.includes('application/json')) {
			data = await response.json();
		}

		if (!response.ok) {
			const errorMessage =
				(data as Record<string, unknown>)?.detail?.toString() ??
				(data as Record<string, unknown>)?.message?.toString() ??
				`Request failed with status ${response.status}`;
			return { data: null, error: errorMessage, status: response.status };
		}

		return { data, error: null, status: response.status };
	} catch (err) {
		const errorMessage = err instanceof Error ? err.message : 'Network error';
		return { data: null, error: errorMessage, status: 0 };
	}
}

/** API client with typed methods */
export const api = {
	get: <T>(endpoint: string, options?: ApiOptions) => request<T>('GET', endpoint, options),
	post: <T>(endpoint: string, options?: ApiOptions) => request<T>('POST', endpoint, options),
	put: <T>(endpoint: string, options?: ApiOptions) => request<T>('PUT', endpoint, options),
	patch: <T>(endpoint: string, options?: ApiOptions) => request<T>('PATCH', endpoint, options),
	delete: <T>(endpoint: string, options?: ApiOptions) => request<T>('DELETE', endpoint, options),
	invalidateCache: invalidateApiCache,
	download: async (endpoint: string): Promise<ApiResponse<Blob>> => {
		const token = get(accessToken);
		try {
			let response = await fetch(`${API_BASE}${endpoint}`, {
				headers: token ? { Authorization: 'Bearer ' + token } : {}
			});
			if (response.status === 401) {
				if (await refreshAccessToken()) {
					const renewedToken = get(accessToken);
					if (renewedToken) {
						response = await fetch(`${API_BASE}${endpoint}`, {
							headers: { Authorization: `Bearer ${renewedToken}` }
						});
					}
				} else {
					clearAuth();
					if (typeof window !== 'undefined') window.location.href = '/login';
					return { data: null, error: 'Session expired. Please log in again.', status: 401 };
				}
			}
			if (!response.ok) {
				const payload = (await response.json().catch(() => null)) as
					| { detail?: unknown; message?: unknown }
					| null;
				return {
					data: null,
					error:
						payload?.detail?.toString() ??
						payload?.message?.toString() ??
						`Download failed with status ${response.status}`,
					status: response.status
				};
			}
			return { data: await response.blob(), error: null, status: response.status };
		} catch (err) {
			const errorMessage = err instanceof Error ? err.message : 'Network error';
			return { data: null, error: errorMessage, status: 0 };
		}
	}
};

export default api;
