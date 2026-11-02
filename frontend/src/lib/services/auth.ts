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
		clearAuth();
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

	async verifyEmail(token: string) {
		return api.post<{ message: string }>('/auth/email-verification/confirm', {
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
