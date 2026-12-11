import type { UserRole } from '$types/auth';

/** Role display labels */
export const ROLE_LABELS: Record<UserRole, string> = {
	student: 'Student',
	teacher: 'Subject Teacher',
	adviser: 'Class Adviser',
	registrar: 'Registrar / Admin',
	guidance: 'Guidance Personnel',
	principal: 'Principal',
	admin: 'Registrar / System Admin'
};

/** Role colors for badges and indicators */
export const ROLE_COLORS: Record<UserRole, string> = {
	student: 'badge-primary',
	teacher: 'badge-info',
	adviser: 'badge-sand',
	registrar: 'badge-warning',
	guidance: 'badge-success',
	principal: 'badge-error',
	admin: 'badge-primary'
};

/** Attendance status labels */
export const ATTENDANCE_STATUS_LABELS: Record<string, string> = {
	present: 'Present',
	late: 'Late',
	absent: 'Absent',
	excused: 'Excused'
};

/** Attendance status badge classes */
export const ATTENDANCE_STATUS_COLORS: Record<string, string> = {
	present: 'badge-success',
	late: 'badge-warning',
	absent: 'badge-error',
	excused: 'badge-info'
};

/** Case status labels */
export const CASE_STATUS_LABELS: Record<string, string> = {
	pending: 'Pending',
	in_progress: 'In Progress',
	resolved: 'Resolved',
	escalated: 'Escalated',
	closed: 'Closed'
};

/** Case status badge classes */
export const CASE_STATUS_COLORS: Record<string, string> = {
	pending: 'badge-warning',
	in_progress: 'badge-info',
	resolved: 'badge-success',
	escalated: 'badge-error',
	closed: 'badge-primary'
};

/** Intervention level labels */
export const INTERVENTION_LEVELS: Record<number, string> = {
	1: 'Level 1 – Initial Conference',
	2: 'Level 2 – Follow-up Intervention',
	3: 'Level 3 – Administrative Referral',
	4: 'Level 4 – Final Intervention'
};

/** Appointment status labels */
export const APPOINTMENT_STATUS_LABELS: Record<string, string> = {
	scheduled: 'Scheduled',
	confirmed: 'Confirmed',
	completed: 'Completed',
	cancelled: 'Cancelled',
	no_show: 'No Show'
};

/** Late threshold in minutes */
export const LATE_THRESHOLD_MINUTES = 10;

/** QR code expiry in minutes */
export const QR_EXPIRY_MINUTES = 10;

/** Application name */
export const APP_NAME = 'AMCMS';

/** Application full title */
export const APP_FULL_NAME = 'Attendance Monitoring and Case Management System';

/** School name */
export const SCHOOL_NAME = 'Central Luzon College of Science and Technology';

/** Department */
export const DEPARTMENT_NAME = 'Senior High School Department';

