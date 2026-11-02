/** User roles in the AMCMS system */
export type UserRole =
	| 'student'
	| 'teacher'
	| 'adviser'
	| 'registrar'
	| 'guidance'
	| 'principal'
	| 'admin';

/** User object returned from the API */
export interface User {
	id: string;
	account_id: string;
	email: string;
	email_verified: boolean;
	must_change_password: boolean;
	first_name: string;
	last_name: string;
	honorific?: string | null;
	role: UserRole;
	is_active: boolean;
	created_at: string;
	updated_at?: string;
	avatar_url?: string;
}

/** Student-specific profile data */
export interface StudentProfile {
	id: string;
	user_id: string;
	student_id_number: string;
	grade_level: number;
	section: string;
	strand: string;
}

/** Teacher-specific profile data */
export interface TeacherProfile {
	id: string;
	user_id: string;
	department: string;
}

/** Login request payload */
export interface LoginRequest {
	identifier: string;
	password: string;
}

/** Login response from the API */
export interface LoginResponse {
	access_token: string;
	refresh_token: string;
	token_type: string;
	user: User;
}

/** Change password request */
export interface ChangePasswordRequest {
	current_password: string;
	new_password: string;
}

export interface PasswordResetRequest {
	email: string;
}

export interface PasswordResetConfirmRequest {
	token: string;
	new_password: string;
}

/** JWT token payload */
export interface TokenPayload {
	sub: string;
	role: UserRole;
	exp: number;
	iat: number;
}
