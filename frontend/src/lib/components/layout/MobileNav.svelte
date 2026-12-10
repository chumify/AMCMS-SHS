<script lang="ts">
	import { page } from '$app/stores';
	import { user } from '$stores/auth';
	import type { UserRole } from '$types/auth';
	import AppIcon from '$components/ui/AppIcon.svelte';

	interface MobileNavItem {
		label: string;
		href: string;
		icon: string;
	}

	// Bottom navigation shortcuts for frequent actions on mobile
	const mobileRoleItems: Record<UserRole, MobileNavItem[]> = {
		student: [
			{ label: 'Home', href: '/student/dashboard', icon: 'home' },
			{ label: 'Attendance', href: '/student/attendance', icon: 'calendar' },
			{ label: 'Cases', href: '/student/cases', icon: 'shield' },
			{ label: 'Alerts', href: '/student/notifications', icon: 'bell' },
			{ label: 'Account', href: '/account/settings', icon: 'user' }
		],
		teacher: [
			{ label: 'Home', href: '/teacher/dashboard', icon: 'home' },
			{ label: 'Classes', href: '/teacher/classes', icon: 'book' },
			{ label: 'QR Scan', href: '/teacher/attendance', icon: 'phone' },
			{ label: 'Records', href: '/teacher/attendance/records', icon: 'notes' },
			{ label: 'Referrals', href: '/teacher/referrals', icon: 'alert' }
		],
		adviser: [
			{ label: 'Home', href: '/adviser/dashboard', icon: 'home' },
			{ label: 'Class', href: '/adviser/class', icon: 'users' },
			{ label: 'Attendance', href: '/adviser/attendance', icon: 'trend' },
			{ label: 'Monitor', href: '/adviser/monitoring', icon: 'monitor' },
			{ label: 'Cases', href: '/adviser/interventions', icon: 'shield' }
		],
		registrar: [
			{ label: 'Home', href: '/registrar/dashboard', icon: 'home' },
			{ label: 'Students', href: '/registrar/students', icon: 'student' },
			{ label: 'Logs', href: '/registrar/attendance', icon: 'clipboard' },
			{ label: 'Slips', href: '/registrar/admission-slips', icon: 'ticket' },
			{ label: 'Reports', href: '/registrar/reports', icon: 'report' }
		],
		guidance: [
			{ label: 'Home', href: '/guidance/dashboard', icon: 'home' },
			{ label: 'Cases', href: '/guidance/cases', icon: 'folder' },
			{ label: 'Intervene', href: '/guidance/interventions', icon: 'logs' },
			{ label: 'Schedule', href: '/guidance/appointments', icon: 'appointment' },
			{ label: 'Follow-up', href: '/guidance/follow-ups', icon: 'search' }
		],
		principal: [
			{ label: 'Home', href: '/principal/dashboard', icon: 'home' },
			{ label: 'Attendance', href: '/principal/attendance', icon: 'trend' },
			{ label: 'Students', href: '/principal/monitoring', icon: 'eye' },
			{ label: 'Cases', href: '/principal/interventions', icon: 'shield' },
			{ label: 'Reports', href: '/principal/reports', icon: 'dashboard' }
		],
		admin: [
			{ label: 'Home', href: '/admin/dashboard', icon: 'home' },
			{ label: 'Users', href: '/admin/users', icon: 'users' },
			{ label: 'Accounts', href: '/admin/accounts', icon: 'lock' },
			{ label: 'Config', href: '/admin/configuration', icon: 'settings' },
			{ label: 'Logs', href: '/admin/audit-logs', icon: 'logs' }
		]
	};

	let role = $derived($user?.role || 'student');
	let navItems = $derived(mobileRoleItems[role] || []);
</script>

<!-- Mobile Bottom Navigation Bar (Visible only on mobile/tablet) -->
<nav class="lg:hidden fixed bottom-0 left-0 right-0 z-30 bg-white/95 backdrop-blur-md border-t border-surface-border px-2 py-1 safe-bottom shadow-dropdown">
	<div class="flex items-center justify-around">
		{#each navItems as item}
			{@const active = ($page?.url?.pathname ?? '') === item.href}
			<a
				href={item.href}
				data-guide-href={item.href}
				class="flex flex-col items-center justify-center py-1.5 px-2 rounded-xl min-w-[56px] transition-all
				{active ? 'bg-primary-50 text-primary-700 font-semibold' : 'text-body-muted hover:text-body'}"
			>
				<AppIcon name={item.icon} size={20} />
				<span class="text-[10px] mt-1 tracking-tight">{item.label}</span>
				{#if active}
					<span class="w-1 h-1 rounded-full bg-gradient-to-r from-primary to-burnt mt-0.5"></span>
				{/if}
			</a>
		{/each}
	</div>
</nav>
