import { get } from 'svelte/store';
import { accessToken, clearAuth } from '$stores/auth';
import { addToast } from '$stores/toast';

const API_BASE = '/api';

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
		const response = await fetch(url, {
			method,
			headers,
			body: body ? (isFormData ? body : JSON.stringify(body)) : undefined
		});

		// Handle 401 - unauthorized (token expired, etc.)
		if (response.status === 401 && !skipAuth) {
			clearAuth();
			if (typeof window !== 'undefined') {
				window.location.href = '/login';
			}
			return { data: null, error: 'Session expired. Please log in again.', status: 401 };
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
	download: async (endpoint: string): Promise<ApiResponse<Blob>> => {
		const token = get(accessToken);
		try {
			const response = await fetch(`${API_BASE}${endpoint}`, {
				headers: token ? { Authorization: 'Bearer ' + token } : {}
			});
			if (response.status === 401) {
				clearAuth();
				if (typeof window !== 'undefined') window.location.href = '/login';
				return { data: null, error: 'Session expired. Please log in again.', status: 401 };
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
