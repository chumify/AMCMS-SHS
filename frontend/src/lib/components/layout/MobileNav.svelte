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

	const adminMobileItems: MobileNavItem[] = [
		{ label: 'Home', href: '/admin/dashboard', icon: 'home' },
		{ label: 'Users', href: '/admin/users', icon: 'users' },
		{ label: 'Students', href: '/admin/students', icon: 'student' },
		{ label: 'Schedules', href: '/admin/schedules', icon: 'calendar' },
		{ label: 'Settings', href: '/admin/configuration', icon: 'settings' }
	];

	// Bottom navigation shortcuts for frequent actions on mobile
	const mobileRoleItems: Record<UserRole, MobileNavItem[]> = {
		student: [
			{ label: 'Home', href: '/student/dashboard', icon: 'home' },
			{ label: 'Attendance', href: '/student/attendance', icon: 'calendar' },
			{ label: 'Docs', href: '/student/documents', icon: 'document' },
			{ label: 'Slip', href: '/student/admission-slip', icon: 'ticket' },
			{ label: 'Alerts', href: '/student/notifications', icon: 'bell' }
		],
		teacher: [
			{ label: 'Home', href: '/teacher/dashboard', icon: 'home' },
			{ label: 'Classes', href: '/teacher/classes', icon: 'book' },
			{ label: 'QR Scan', href: '/teacher/attendance', icon: 'camera' },
			{ label: 'Records', href: '/teacher/attendance/records', icon: 'notes' },
			{ label: 'Reports', href: '/teacher/reports', icon: 'report' }
		],
		adviser: [
			{ label: 'Home', href: '/adviser/dashboard', icon: 'home' },
			{ label: 'Section', href: '/adviser/class', icon: 'users' },
			{ label: 'Monitor', href: '/adviser/monitoring', icon: 'monitor' },
			{ label: 'Docs', href: '/adviser/documents', icon: 'document' },
			{ label: 'Referrals', href: '/adviser/interventions', icon: 'shield' }
		],
		guidance: [
			{ label: 'Home', href: '/guidance/dashboard', icon: 'home' },
			{ label: 'Cases', href: '/guidance/cases', icon: 'folder' },
			{ label: 'Docs', href: '/guidance/documents', icon: 'document' },
			{ label: 'Slips', href: '/guidance/admission-slips', icon: 'ticket' },
			{ label: 'Schedule', href: '/guidance/appointments', icon: 'appointment' }
		],
		principal: [
			{ label: 'Home', href: '/principal/dashboard', icon: 'home' },
			{ label: 'Attendance', href: '/principal/attendance', icon: 'trend' },
			{ label: 'Cases', href: '/principal/monitoring', icon: 'eye' },
			{ label: 'Monitor', href: '/principal/interventions', icon: 'shield' },
			{ label: 'Reports', href: '/principal/reports', icon: 'report' }
		],
		registrar: adminMobileItems,
		admin: adminMobileItems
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
