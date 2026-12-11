import type { UserRole } from '$types/auth';

export interface PortalNavItem {
	label: string;
	href: string;
	icon: string;
	badge?: number;
}

const adminNavItems: PortalNavItem[] = [
	{ label: 'Dashboard', href: '/admin/dashboard', icon: 'dashboard' },
	{ label: 'User Management', href: '/admin/users', icon: 'users' },
	{ label: 'Student Management', href: '/admin/students', icon: 'student' },
	{ label: 'Section Management', href: '/admin/sections', icon: 'folder' },
	{ label: 'Subject Management', href: '/admin/subjects', icon: 'book' },
	{ label: 'Schedule Management', href: '/admin/schedules', icon: 'calendar' },
	{ label: 'Attendance Records', href: '/admin/attendance', icon: 'clipboard' },
	{ label: 'System Logs', href: '/admin/audit-logs', icon: 'logs' },
	{ label: 'System Settings', href: '/admin/configuration', icon: 'settings' },
	{ label: 'My Profile', href: '/account/settings', icon: 'user' }
];

export const roleNavItems: Record<UserRole, PortalNavItem[]> = {
	student: [
		{ label: 'Dashboard', href: '/student/dashboard', icon: 'dashboard' },
		{ label: 'My Attendance', href: '/student/attendance', icon: 'calendar' },
		{ label: 'My Cases', href: '/student/cases', icon: 'shield' },
		{ label: 'Appointments', href: '/student/appointments', icon: 'appointmentPeople' },
		{ label: 'Submit Documents', href: '/student/documents', icon: 'document' },
		{ label: 'Admission Slip', href: '/student/admission-slip', icon: 'ticket' },
		{ label: 'Notifications', href: '/student/notifications', icon: 'bell' },
		{ label: 'My Profile', href: '/student/profile', icon: 'user' }
	],
	teacher: [
		{ label: 'Dashboard', href: '/teacher/dashboard', icon: 'dashboard' },
		{ label: 'My Classes', href: '/teacher/classes', icon: 'book' },
		{ label: 'QR Scanner', href: '/teacher/attendance', icon: 'camera' },
		{ label: 'Attendance Records', href: '/teacher/attendance/records', icon: 'notes' },
		{ label: 'Attendance Reports', href: '/teacher/reports', icon: 'report' },
		{ label: 'Notifications', href: '/teacher/notifications', icon: 'bell' },
		{ label: 'My Profile', href: '/account/settings', icon: 'user' }
	],
	adviser: [
		{ label: 'Dashboard', href: '/adviser/dashboard', icon: 'dashboard' },
		{ label: 'My Section', href: '/adviser/class', icon: 'users' },
		{ label: 'Attendance Monitoring', href: '/adviser/monitoring', icon: 'monitor' },
		{ label: 'Student Records', href: '/adviser/attendance', icon: 'student' },
		{ label: 'Document Review', href: '/adviser/documents', icon: 'document' },
		{ label: 'Referrals', href: '/adviser/interventions', icon: 'shield' },
		{ label: 'Reports', href: '/adviser/reports', icon: 'report' },
		{ label: 'Notifications', href: '/adviser/notifications', icon: 'bell' },
		{ label: 'My Profile', href: '/account/settings', icon: 'user' }
	],
	guidance: [
		{ label: 'Dashboard', href: '/guidance/dashboard', icon: 'dashboard' },
		{ label: 'Student Cases', href: '/guidance/cases', icon: 'folder' },
		{ label: 'Intervention Management', href: '/guidance/interventions', icon: 'logs' },
		{ label: 'Appointments', href: '/guidance/appointments', icon: 'appointment' },
		{ label: 'Document Verification', href: '/guidance/documents', icon: 'document' },
		{ label: 'Admission Slip Management', href: '/guidance/admission-slips', icon: 'ticket' },
		{ label: 'Case Monitoring', href: '/guidance/follow-ups', icon: 'search' },
		{ label: 'Reports', href: '/guidance/reports', icon: 'report' },
		{ label: 'Notifications', href: '/guidance/notifications', icon: 'bell' },
		{ label: 'My Profile', href: '/account/settings', icon: 'user' }
	],
	principal: [
		{ label: 'Dashboard', href: '/principal/dashboard', icon: 'dashboard' },
		{ label: 'Attendance Overview', href: '/principal/attendance', icon: 'trend' },
		{ label: 'Student Cases', href: '/principal/monitoring', icon: 'eye' },
		{ label: 'Intervention Monitoring', href: '/principal/interventions', icon: 'shield' },
		{ label: 'Reports and Analytics', href: '/principal/reports', icon: 'report' },
		{ label: 'Notifications', href: '/principal/notifications', icon: 'bell' },
		{ label: 'My Profile', href: '/account/settings', icon: 'user' }
	],
	registrar: adminNavItems,
	admin: adminNavItems
};

export const portalPageDescriptions: Record<string, string> = {
	'/student/dashboard': 'Overview of your attendance, recent notifications, active cases, and pending requirements.',
	'/student/attendance': 'View your attendance records by subject, date, and attendance status.',
	'/student/attendance/history': 'Browse your past attendance records and dates.',
	'/student/cases': 'Track attendance-related referrals and intervention progress.',
	'/student/appointments': 'View scheduled guidance appointments and appointment details.',
	'/student/documents': 'Upload excuse letters, medical certificates, and track review status.',
	'/student/admission-slip': 'View Admission Slip eligibility and download your approved slip when issued.',
	'/student/notifications': 'View attendance alerts, case updates, and document review notifications.',
	'/student/profile': 'View your personal and school account details and security settings.',
	'/teacher/dashboard': 'Overview of today’s classes, attendance activity, and students needing attention.',
	'/teacher/classes': 'View your assigned subjects, sections, and class schedules.',
	'/teacher/attendance': 'Scan students’ dynamic QR codes during scheduled class sessions.',
	'/teacher/attendance/records': 'View, filter, and review attendance records for assigned subjects.',
	'/teacher/reports': 'View attendance summaries and per-subject absence counts for your classes.',
	'/teacher/notifications': 'Read relevant reminders and attendance-related alerts.',
	'/adviser/dashboard': 'Overview of section attendance, concerns, pending document reviews, and referrals.',
	'/adviser/class': 'View assigned students in your advisory section and their school information.',
	'/adviser/monitoring': 'Monitor attendance records and identify students with repeated per-subject absences.',
	'/adviser/attendance': 'Review student attendance records and subject summaries in your section.',
	'/adviser/documents': 'Review submitted excuse letters and medical certificates as first reviewer.',
	'/adviser/interventions': 'Review referrals, request documents, and forward verified cases to Guidance.',
	'/adviser/reports': 'View section-level attendance summaries and export reports.',
	'/adviser/notifications': 'Receive alerts about attendance concerns, document submissions, and case updates.',
	'/guidance/dashboard': 'Overview of active cases, pending referrals, document reviews, appointments, and slips.',
	'/guidance/cases': 'Manage student cases forwarded by Class Advisers and document interventions.',
	'/guidance/interventions': 'Record and review intervention actions, levels, outcomes, and progress.',
	'/guidance/appointments': 'Schedule and manage student guidance appointments.',
	'/guidance/documents': 'Verify documents forwarded by Class Advisers and record acceptance or rejection.',
	'/guidance/admission-slips': 'Verify requirements and process/issue official Admission Slips.',
	'/guidance/follow-ups': 'Monitor case progress, intervention history, and follow-up outcomes.',
	'/guidance/reports': 'Generate case, intervention, and Admission Slip summaries.',
	'/guidance/notifications': 'Receive new referrals, document updates, and appointment alerts.',
	'/principal/dashboard': 'Department-wide overview of attendance statistics and escalated cases.',
	'/principal/attendance': 'Filter and review attendance summaries by grade level, section, and subject.',
	'/principal/monitoring': 'Review student cases escalated for higher-level oversight.',
	'/principal/interventions': 'Monitor intervention activities and record principal decisions on escalations.',
	'/principal/reports': 'View attendance trends, frequently absent students, and intervention analytics.',
	'/principal/notifications': 'Receive important escalations and department-level alerts.',
	'/admin/dashboard': 'Overview of accounts, student records, sections, schedules, and system activity.',
	'/admin/users': 'Create, update, activate, deactivate, and assign roles to school-provisioned accounts.',
	'/admin/students': 'Manage student information, LRN, strands, and section enrollments.',
	'/admin/sections': 'Create and manage grade levels, strands, sections, and adviser assignments.',
	'/admin/subjects': 'Manage subjects and subject codes used in attendance monitoring.',
	'/admin/schedules': 'Assign subjects, Subject Teachers, sections, and class schedules.',
	'/admin/attendance': 'Inspect attendance records and perform authorized, audited corrections.',
	'/admin/audit-logs': 'Review system activity logs with actor and timestamp details.',
	'/admin/configuration': 'Manage configurable late thresholds, QR expiry, and intervention level policies.',
	'/account/settings': 'Update your account details, verified email address, and password.'
};
