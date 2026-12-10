import type { UserRole } from '$types/auth';

export interface PortalNavItem {
	label: string;
	href: string;
	icon: string;
	badge?: number;
}

export const roleNavItems: Record<UserRole, PortalNavItem[]> = {
	student: [
		{ label: 'Dashboard', href: '/student/dashboard', icon: 'dashboard' },
		{ label: 'Attendance', href: '/student/attendance', icon: 'calendar' },
		{ label: 'History', href: '/student/attendance/history', icon: 'clipboard' },
		{ label: 'Appointments', href: '/student/appointments', icon: 'appointmentPeople' },
		{ label: 'Interventions', href: '/student/cases', icon: 'shield' },
		{ label: 'Notifications', href: '/student/notifications', icon: 'bell' },
		{ label: 'Student Profile', href: '/student/profile', icon: 'user' },
		{ label: 'Account Settings', href: '/account/settings', icon: 'settings' }
	],
	teacher: [
		{ label: 'Dashboard', href: '/teacher/dashboard', icon: 'dashboard' },
		{ label: 'Classes & Subjects', href: '/teacher/classes', icon: 'book' },
		{ label: 'QR Attendance', href: '/teacher/attendance', icon: 'camera' },
		{ label: 'Attendance Records', href: '/teacher/attendance/records', icon: 'notes' },
		{ label: 'Case Referrals', href: '/teacher/referrals', icon: 'alert' },
		{ label: 'Notifications', href: '/teacher/notifications', icon: 'bell' }
	],
	adviser: [
		{ label: 'Dashboard', href: '/adviser/dashboard', icon: 'dashboard' },
		{ label: 'My Class', href: '/adviser/class', icon: 'users' },
		{ label: 'Attendance Overview', href: '/adviser/attendance', icon: 'trend' },
		{ label: 'Student Monitoring', href: '/adviser/monitoring', icon: 'monitor' },
		{ label: 'Interventions', href: '/adviser/interventions', icon: 'shield' },
		{ label: 'Notifications', href: '/adviser/notifications', icon: 'bell' }
	],
	registrar: [
		{ label: 'Dashboard', href: '/registrar/dashboard', icon: 'dashboard' },
		{ label: 'Student Records', href: '/registrar/students', icon: 'student' },
		{ label: 'Attendance Logs', href: '/registrar/attendance', icon: 'clipboard' },
		{ label: 'Admission Slips', href: '/registrar/admission-slips', icon: 'ticket' },
		{ label: 'Official Reports', href: '/registrar/reports', icon: 'report' },
		{ label: 'Notifications', href: '/registrar/notifications', icon: 'bell' }
	],
	guidance: [
		{ label: 'Dashboard', href: '/guidance/dashboard', icon: 'dashboard' },
		{ label: 'Case Management', href: '/guidance/cases', icon: 'folder' },
		{ label: 'Intervention Records', href: '/guidance/interventions', icon: 'logs' },
		{ label: 'Appointments', href: '/guidance/appointments', icon: 'appointment' },
		{ label: 'Follow-ups', href: '/guidance/follow-ups', icon: 'search' },
		{ label: 'Notifications', href: '/guidance/notifications', icon: 'bell' }
	],
	principal: [
		{ label: 'Dashboard', href: '/principal/dashboard', icon: 'dashboard' },
		{ label: 'Attendance Statistics', href: '/principal/attendance', icon: 'trend' },
		{ label: 'Student Monitoring', href: '/principal/monitoring', icon: 'eye' },
		{ label: 'Intervention Overview', href: '/principal/interventions', icon: 'shield' },
		{ label: 'Reports & Analytics', href: '/principal/reports', icon: 'report' }
	],
	admin: [
		{ label: 'Dashboard', href: '/admin/dashboard', icon: 'dashboard' },
		{ label: 'User Management', href: '/admin/users', icon: 'users' },
		{ label: 'Account Controls', href: '/admin/accounts', icon: 'lock' },
		{ label: 'System Config', href: '/admin/configuration', icon: 'settings' },
		{ label: 'Audit Logs', href: '/admin/audit-logs', icon: 'logs' }
	]
};

export const portalPageDescriptions: Record<string, string> = {
	'/student/dashboard': 'See your attendance, appointments, and student-support updates at a glance.',
	'/student/attendance': 'Review your attendance status and recent attendance activity.',
	'/student/attendance/history': 'Browse your past attendance records and dates.',
	'/student/appointments': 'View and manage your guidance appointment requests.',
	'/student/cases': 'Check support cases and interventions related to you.',
	'/student/notifications': 'Read important reminders and updates from your school.',
	'/student/profile': 'Review your account information and security details.',
	'/teacher/dashboard': 'Get a quick overview of your classes, attendance, and referrals.',
	'/teacher/classes': 'Review the classes and subjects assigned to you.',
	'/teacher/attendance': 'Start a QR attendance session for a class.',
	'/teacher/attendance/records': 'Review attendance records captured during your sessions.',
	'/teacher/referrals': 'Submit or follow up on student case referrals.',
	'/teacher/notifications': 'Read important reminders and updates.',
	'/adviser/dashboard': 'See a summary of your class attendance and student-support activity.',
	'/adviser/class': 'Review your advisory class and its students.',
	'/adviser/attendance': 'Track attendance trends for your advisory class.',
	'/adviser/monitoring': 'Review student indicators that may need follow-up.',
	'/adviser/interventions': 'Track interventions and support for students in your class.',
	'/adviser/notifications': 'Read important reminders and updates.',
	'/registrar/dashboard': 'See an overview of student records and registrar activity.',
	'/registrar/students': 'Find and review student records.',
	'/registrar/attendance': 'Review attendance logs across the school.',
	'/registrar/admission-slips': 'Review and process admission slips.',
	'/registrar/reports': 'Generate official school reports.',
	'/registrar/notifications': 'Read important reminders and updates.',
	'/guidance/dashboard': 'See a summary of cases, appointments, and follow-ups.',
	'/guidance/cases': 'Review and manage student guidance cases.',
	'/guidance/interventions': 'Record and track interventions provided to students.',
	'/guidance/appointments': 'Manage student guidance appointments.',
	'/guidance/follow-ups': 'Review students and cases that need follow-up.',
	'/guidance/notifications': 'Read important reminders and updates.',
	'/principal/dashboard': 'Get a school-wide overview of attendance and student support.',
	'/principal/attendance': 'Review school attendance statistics and trends.',
	'/principal/monitoring': 'Review student monitoring information across the school.',
	'/principal/interventions': 'See an overview of student-support interventions.',
	'/principal/reports': 'Explore school reports and analytics.',
	'/admin/dashboard': 'See a summary of system activity and account status.',
	'/admin/users': 'Create, review, and manage user accounts.',
	'/admin/accounts': 'Manage account access and status.',
	'/admin/configuration': 'Review and update system configuration.',
	'/admin/audit-logs': 'Inspect the history of important system actions.',
	'/account/settings': 'Update your account details, email address, and password.'
};
