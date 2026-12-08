<script lang="ts">
	import { page } from '$app/stores';
	import { user, clearAuth } from '$stores/auth';
	import { goto } from '$app/navigation';
	import type { UserRole } from '$types/auth';
	import { ROLE_LABELS } from '$constants/index';
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';

	interface NavItem {
		label: string;
		href: string;
		icon: string;
		badge?: number;
	}

	const roleNavItems: Record<UserRole, NavItem[]> = {
		student: [
			{ label: 'Dashboard', href: '/student/dashboard', icon: 'dashboard' },
			{ label: 'Attendance', href: '/student/attendance', icon: 'calendar' },
			{ label: 'History', href: '/student/attendance/history', icon: 'clipboard' },
			{ label: 'Appointments', href: '/student/appointments', icon: 'appointmentPeople' },
			{ label: 'Interventions', href: '/student/cases', icon: 'shield' },
			{ label: 'Notifications', href: '/student/notifications', icon: 'bell' },
			{ label: 'Account Settings', href: '/account/settings', icon: 'user' }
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

	let currentPath = $derived($page?.url?.pathname ?? '');
	let role = $derived($user?.role || 'student');
	let navLinks = $derived(roleNavItems[role] || []);

	function isActive(item: NavItem): boolean {
		if (currentPath === item.href) return true;
		if (item.href === `/${role}/dashboard` || !currentPath.startsWith(`${item.href}/`)) {
			return false;
		}

		return !navLinks.some(
			(candidate) =>
				candidate.href.startsWith(`${item.href}/`) &&
				(currentPath === candidate.href || currentPath.startsWith(`${candidate.href}/`))
		);
	}

	function handleLogout() {
		clearAuth();
		goto('/login');
	}
</script>

<aside class="hidden lg:flex flex-col w-64 bg-gradient-to-b from-deep-forest via-deep-forest to-deep-forest-800 text-cream h-screen sticky top-0 border-r border-deep-forest-800 z-30 select-none">
	<!-- Branding Header -->
	<div class="p-5 border-b border-white/10 flex items-center gap-3">
		<SchoolLogo size="md" />
		<div class="leading-tight">
			<h1 class="font-heading font-bold text-base text-white tracking-wide">AMCMS</h1>
			<p class="text-[11px] text-cream/60 font-body">SHS CELTECH</p>
		</div>
	</div>

	<!-- User Portal Tag -->
	<div class="px-6 py-3 bg-white/5 border-b border-white/5 flex items-center justify-between">
		<span class="text-xs text-cream/70 font-medium">Portal</span>
		<span class="text-[11px] px-2 py-0.5 rounded-full bg-primary/30 text-sand font-semibold uppercase tracking-wider">
			{ROLE_LABELS[role]}
		</span>
	</div>

	<!-- Navigation Menu -->
	<nav class="flex-1 overflow-y-auto px-4 py-4 space-y-1.5 custom-scrollbar">
		{#each navLinks as item}
			{@const active = isActive(item)}
			<a
				href={item.href}
				class="flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200
				{active 
					? 'bg-gradient-to-r from-primary-600 to-burnt text-white shadow-sm font-semibold'
					: 'text-cream/75 hover:bg-white/10 hover:text-white'}"
			>
				<div class="flex items-center gap-3">
					<AppIcon name={item.icon} size={18} />
					<span>{item.label}</span>
				</div>
				{#if item.badge}
					<span class="px-1.5 py-0.5 text-[10px] rounded-full bg-burnt text-white font-bold">
						{item.badge}
					</span>
				{/if}
			</a>
		{/each}
	</nav>

	<!-- Footer Profile & Logout -->
	<div class="p-4 border-t border-white/10 bg-black/10">
		<div class="flex items-center gap-3 mb-3 px-2">
			<div class="w-8 h-8 rounded-full bg-primary/40 flex items-center justify-center text-xs font-bold text-sand border border-white/20">
				{$user?.first_name?.[0] || 'U'}{$user?.last_name?.[0] || ''}
			</div>
			<div class="min-w-0 flex-1">
				<p class="text-xs font-semibold text-white truncate">{$user?.first_name} {$user?.last_name}</p>
				<p class="text-[10px] text-cream/50 truncate">{$user?.email}</p>
			</div>
		</div>
		<button
			type="button"
			onclick={handleLogout}
			class="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-medium text-cream/80 hover:bg-burnt/20 hover:text-white transition-colors border border-white/5"
		>
			<AppIcon name="logout" size={16} />
			<span>Sign Out</span>
		</button>
	</div>
</aside>
