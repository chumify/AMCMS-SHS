import { writable, derived, get } from 'svelte/store';
import type { User as SupabaseUser } from '@supabase/supabase-js';
import type { User, UserRole, LoginResponse } from '$types/auth';

// ---- State ----
export const user = writable<User | null>(null);
export const portalGuidePending = writable(false);
export const accessToken = writable<string | null>(null);
export const refreshToken = writable<string | null>(null);
export const isAuthLoading = writable<boolean>(true);
export const supabaseAuthUser = writable<SupabaseUser | null>(null);
export const supabaseAuthLoading = writable<boolean>(true);
export const supabaseEmailVerified = derived(
	supabaseAuthUser,
	($supabaseAuthUser) => Boolean($supabaseAuthUser?.email_confirmed_at)
);

// ---- Derived ----
export const isAuthenticated = derived(user, ($user) => $user !== null);
export const userRole = derived(user, ($user) => $user?.role ?? null);
export const userName = derived(user, ($user) =>
	$user
		? `${$user.honorific ? `${$user.honorific} ` : ''}${$user.first_name} ${$user.last_name}`
		: ''
);
export const userInitials = derived(user, ($user) =>
	$user ? `${$user.first_name[0]}${$user.last_name[0]}`.toUpperCase() : ''
);

// ---- Actions ----

/** Initialize auth state from localStorage */
export function initAuth(): void {
	if (typeof window === 'undefined') return;

	try {
		const storedToken = localStorage.getItem('amcms_access_token');
		const storedRefresh = localStorage.getItem('amcms_refresh_token');
		const storedUser = localStorage.getItem('amcms_user');

		if (storedToken && storedUser) {
			accessToken.set(storedToken);
			refreshToken.set(storedRefresh);
			user.set(JSON.parse(storedUser));
		}
	} catch {
		clearAuth();
	} finally {
		isAuthLoading.set(false);
	}
}

/** Set auth state after successful login */
export function setAuth(response: LoginResponse): void {
	accessToken.set(response.access_token);
	refreshToken.set(response.refresh_token);
	user.set(response.user);
	portalGuidePending.set(true);

	if (typeof window !== 'undefined') {
		localStorage.setItem('amcms_access_token', response.access_token);
		localStorage.setItem('amcms_refresh_token', response.refresh_token);
		localStorage.setItem('amcms_user', JSON.stringify(response.user));
	}
}

/** Replace tokens after a successful access-token refresh. */
export function updateAuthTokens(access: string, refresh: string): void {
	accessToken.set(access);
	refreshToken.set(refresh);

	if (typeof window !== 'undefined') {
		localStorage.setItem('amcms_access_token', access);
		localStorage.setItem('amcms_refresh_token', refresh);
	}
}

/** Update the signed-in user's locally persisted profile fields. */
export function updateCurrentUser(updates: Partial<User>): void {
	user.update((currentUser) => {
		if (!currentUser) return currentUser;
		const updatedUser = { ...currentUser, ...updates };
		if (typeof window !== 'undefined') {
			localStorage.setItem('amcms_user', JSON.stringify(updatedUser));
		}
		return updatedUser;
	});
}

/** Clear auth state on logout */
export function clearAuth(): void {
	accessToken.set(null);
	refreshToken.set(null);
	user.set(null);
	portalGuidePending.set(false);

	if (typeof window !== 'undefined') {
		localStorage.removeItem('amcms_access_token');
		localStorage.removeItem('amcms_refresh_token');
		localStorage.removeItem('amcms_user');
	}
}

/** Get the dashboard path for a given role */
export function getDashboardPath(role: UserRole): string {
	const paths: Record<UserRole, string> = {
		student: '/student/dashboard',
		teacher: '/teacher/dashboard',
		adviser: '/adviser/dashboard',
		registrar: '/admin/dashboard',
		guidance: '/guidance/dashboard',
		principal: '/principal/dashboard',
		admin: '/admin/dashboard'
	};
	return paths[role] ?? '/login';
}

/** Get the canonical portal prefix for a role */
export function getPortalPrefix(role: UserRole): string {
	return role === 'registrar' ? 'admin' : role;
}

/** Check if the current user has one of the required roles */
export function hasRole(...roles: UserRole[]): boolean {
	const currentUser = get(user);
	if (!currentUser) return false;
	return roles.includes(currentUser.role);
}

// Hydrate auth synchronously on client module load so child onMount hooks have the token ready.
if (typeof window !== 'undefined') {
	initAuth();
}
