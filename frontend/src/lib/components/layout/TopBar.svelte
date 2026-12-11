<script lang="ts">
	import { user, clearAuth, getPortalPrefix } from '$stores/auth';
	import { unreadCount } from '$stores/notifications';
	import { ROLE_LABELS } from '$constants/index';
	import { goto } from '$app/navigation';
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';

	interface Props {
		onToggleMobile?: () => void;
	}

	let { onToggleMobile }: Props = $props();

	let dropdownOpen = $state(false);
	let notificationsHref = $derived(
		$user
			? $user.role === 'admin' || $user.role === 'registrar'
				? '/admin/audit-logs'
				: `/${getPortalPrefix($user.role)}/notifications`
			: '/login'
	);

	function toggleDropdown() {
		dropdownOpen = !dropdownOpen;
	}

	function handleSignOut() {
		clearAuth();
		goto('/login');
	}
</script>

<header class="sticky top-0 z-20 h-16 bg-gradient-to-r from-deep-forest via-deep-forest to-deep-forest-800 backdrop-blur-md border-b border-white/10 px-4 lg:px-8 flex items-center justify-between">
	<!-- Left: Mobile menu toggle & Breadcrumbs/Title -->
	<div class="flex items-center gap-3">
		<button
			type="button"
			data-guide-href="/account/settings"
			class="lg:hidden p-2 rounded-xl text-cream hover:bg-white/10 transition-colors"
			onclick={onToggleMobile}
			aria-label="Toggle navigation menu"
		>
			<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
			</svg>
		</button>
		<div class="lg:hidden flex items-center gap-2">
			<SchoolLogo size="sm" />
			<span class="font-heading font-bold text-sm text-white">AMCMS</span>
		</div>
	</div>

	<!-- Right: Actions, Notifications & Profile -->
	<div class="flex items-center gap-3">
		<!-- Notification Bell -->
		{#if $user}
			<a
				href={notificationsHref}
				class="relative p-2 rounded-xl text-cream hover:bg-white/10 transition-colors"
				aria-label="View notifications"
			>
				<AppIcon name="bell" size={20} />
				{#if $unreadCount > 0}
					<span class="absolute top-1.5 right-1.5 w-4 h-4 rounded-full bg-burnt text-white text-[10px] font-bold flex items-center justify-center animate-pulse">
						{$unreadCount}
					</span>
				{/if}
			</a>
		{/if}

		<!-- Profile Menu -->
		<div class="relative">
			<button
				type="button"
				class="flex items-center gap-2 p-1.5 rounded-xl hover:bg-white/10 transition-colors"
				onclick={toggleDropdown}
			>
				<div class="w-8 h-8 rounded-full bg-white/10 text-white flex items-center justify-center text-xs font-heading font-bold border border-white/20">
					{$user?.first_name?.[0] || 'U'}{$user?.last_name?.[0] || ''}
				</div>
				<div class="hidden md:block text-left">
					<p class="text-xs font-semibold text-white leading-tight">{$user?.first_name} {$user?.last_name}</p>
					<p class="text-[10px] text-cream/70">{$user?.role ? ROLE_LABELS[$user.role] : ''}</p>
				</div>
				<span class="hidden md:block text-xs text-cream/70">▾</span>
			</button>

			{#if dropdownOpen}
				<div
					class="fixed inset-0 z-40"
					onclick={() => dropdownOpen = false}
					role="presentation"
				></div>
				<div class="absolute right-0 mt-2 w-52 bg-white rounded-2xl shadow-modal border border-surface-border py-2 z-50 animate-scale-in">
					<div class="px-4 py-2 border-b border-surface-border/60">
						<p class="text-xs font-semibold text-deep-forest">{$user?.first_name} {$user?.last_name}</p>
						<p class="text-[11px] text-body-muted truncate">{$user?.email}</p>
					</div>

					<a
						href="/account/settings"
						class="flex items-center gap-2.5 px-4 py-2 text-xs text-body hover:bg-cream/50 transition-colors"
						onclick={() => dropdownOpen = false}
					>
						<AppIcon name="user" size={16} /> Account Settings
					</a>

					<button
						type="button"
						onclick={() => { dropdownOpen = false; handleSignOut(); }}
						class="w-full text-left flex items-center gap-2.5 px-4 py-2 text-xs text-error hover:bg-error-light/50 transition-colors"
					>
						<AppIcon name="logout" size={16} /> Sign Out
					</button>
				</div>
			{/if}
		</div>
	</div>
</header>
