/** Intervention levels in the AMCMS system */
export type InterventionLevel = 1 | 2 | 3 | 4;

export type CaseStatus =
	| 'pending'
	| 'in_progress'
	| 'resolved'
	| 'escalated'
	| 'closed';

export interface Case {
	id: string;
	student_id: string;
	student_name?: string;
	referred_by: string;
	referrer_name?: string;
	reason: string;
	description?: string;
	level: InterventionLevel;
	status: CaseStatus;
	created_at: string;
	updated_at: string;
}

export interface Intervention {
	id: string;
	case_id: string;
	conducted_by: string;
	conductor_name?: string;
	type: string;
	notes: string;
	date: string;
	created_at: string;
}

export type AppointmentStatus =
	| 'scheduled'
	| 'confirmed'
	| 'completed'
	| 'cancelled'
	| 'no_show';

export interface Appointment {
	id: string;
	case_id?: string;
	student_id: string;
	student_name?: string;
	personnel_id: string;
	personnel_name?: string;
	datetime: string;
	duration_minutes?: number;
	status: AppointmentStatus;
	purpose: string;
	notes?: string;
	location?: string;
	created_at: string;
}

export type SlipStatus = 'pending' | 'approved' | 'rejected';

export interface AdmissionSlip {
	id: string;
	student_id: string;
	student_name?: string;
	requested_by: string;
	reason: string;
	date: string;
	status: SlipStatus;
	processed_by?: string;
	processed_at?: string;
	created_at: string;
}

export interface Notification {
	id: string;
	user_id: string;
	type: string;
	title: string;
	message: string;
	read: boolean;
	link?: string;
	created_at: string;
}

