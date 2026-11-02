export type AttendanceStatus = 'present' | 'late' | 'absent' | 'excused';

export interface AttendanceSession {
	id: string;
	class_subject_id: string;
	teacher_id: string;
	date: string;
	start_time: string;
	end_time?: string;
	qr_code: string;
	status: 'active' | 'closed' | 'expired';
	created_at: string;
	class_name?: string;
	subject_name?: string;
}

export interface AttendanceRecord {
	id: string;
	session_id: string;
	student_id: string;
	timestamp: string;
	status: AttendanceStatus;
	student_name?: string;
	subject_name?: string;
	class_name?: string;
}

export interface AttendanceSummary {
	total_sessions: number;
	present_count: number;
	late_count: number;
	absent_count: number;
	excused_count: number;
	attendance_rate: number;
}

export interface ClassAttendanceSummary {
	class_id: string;
	class_name: string;
	total_students: number;
	average_attendance_rate: number;
	at_risk_count: number;
}

