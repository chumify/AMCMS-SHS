import api from './api';
import type {
	LoginRequest,
	LoginResponse,
	ChangePasswordRequest,
	PasswordResetConfirmRequest,
	PasswordResetRequest,
	User
} from '$types/auth';
import { setAuth, clearAuth } from '$stores/auth';
import { getSupabaseClient } from '$lib/supabaseClient';

export const authService = {
	/** Login with a student/account ID and password */
	async login(credentials: LoginRequest) {
		const result = await api.post<LoginResponse>('/auth/login', {
			body: credentials,
			skipAuth: true
		});

		if (result.data) {
			setAuth(result.data);
		}

		return result;
	},

	/** Logout the current user */
	async logout() {
		const result = await api.post('/auth/logout');
		const supabase = getSupabaseClient();
		if (supabase) {
			const { error } = await supabase.auth.signOut();
			if (error) console.warn('Could not close the Supabase session:', error.message);
		}
		clearAuth();
		return result;
	},

	async signInWithGoogle() {
		const supabase = getSupabaseClient();
		if (!supabase) return 'Google sign-in is not configured. Contact the system administrator.';

		const { error } = await supabase.auth.signInWithOAuth({
			provider: 'google',
			options: { redirectTo: `${window.location.origin}/auth/callback` }
		});
		return error?.message ?? null;
	},

	async exchangeGoogleSession(accessToken: string) {
		const result = await api.post<LoginResponse>(
			'/auth/google',
			{ body: { access_token: accessToken }, skipAuth: true }
		);
		if (result.data) setAuth(result.data);
		return result;
	},

	/** Change the current user's password */
	async changePassword(data: ChangePasswordRequest) {
		return api.post('/auth/change-password', { body: data });
	},

	async requestPasswordReset(data: PasswordResetRequest) {
		return api.post<{ message: string }>('/auth/password-reset/request', { body: data });
	},

	async confirmPasswordReset(data: PasswordResetConfirmRequest) {
		return api.post<{ message: string }>('/auth/password-reset/confirm', { body: data });
	},

	async updateEmail(email: string) {
		return api.put<{ email: string; email_verified: boolean; message: string }>('/users/me/email', {
			body: { email }
		});
	},

	async verifyEmail(code: string) {
		return api.post<{ message: string }>('/auth/email-verification/confirm', {
			body: { code }
		});
	},

	async verifyEmailLink(token: string) {
		return api.post<{ message: string }>('/auth/email-verification/confirm-link', {
			body: { token },
			skipAuth: true
		});
	},

	/** Get the current user's profile */
	async getProfile() {
		return api.get<User>('/users/me');
	}
};

export default authService;
