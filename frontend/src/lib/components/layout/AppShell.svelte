<script lang="ts">
	import type { Snippet } from 'svelte';
	import Sidebar from './Sidebar.svelte';
	import TopBar from './TopBar.svelte';
	import MobileNav from './MobileNav.svelte';
	import { user } from '$stores/auth';
	import authService from '$services/auth';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { ROLE_LABELS } from '$constants/index';
	import { roleNavItems } from '$lib/constants/portalNavigation';
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import PortalGuide from './PortalGuide.svelte';

	interface Props {
		children?: Snippet;
		guideOpen?: boolean;
	}

	let { children, guideOpen = $bindable(false) }: Props = $props();

	let mobileDrawerOpen = $state(false);
	let currentPath = $derived($page?.url?.pathname ?? '');
	let navLinks = $derived(roleNavItems[$user?.role ?? 'student']);

	$effect(() => {
		if (guideOpen && typeof window !== 'undefined' && window.matchMedia('(max-width: 1023px)').matches) {
			mobileDrawerOpen = true;
		} else if (!guideOpen) {
			mobileDrawerOpen = false;
		}
	});

	function toggleMobileDrawer() {
		mobileDrawerOpen = !mobileDrawerOpen;
	}

	function closeMobileDrawer() {
		mobileDrawerOpen = false;
	}

	async function handleLogout() {
		await authService.logout();
		goto('/login');
	}
</script>

<div class="app-workspace min-h-screen bg-cream flex" inert={guideOpen}>
	<!-- Desktop Sidebar -->
	<Sidebar />

	<!-- Mobile Drawer Overlay -->
	{#if mobileDrawerOpen}
		<div
			class="fixed inset-0 z-40 bg-deep-forest/50 backdrop-blur-sm lg:hidden transition-opacity"
			onclick={closeMobileDrawer}
			role="presentation"
		></div>
		
		<!-- Mobile Drawer Content -->
		<div class="fixed top-0 bottom-0 left-0 z-50 w-72 bg-gradient-to-b from-deep-forest via-deep-forest to-deep-forest-800 text-cream flex flex-col lg:hidden animate-slide-in-right shadow-modal">
			<div class="p-6 border-b border-white/10 flex items-center justify-between">
				<div class="flex items-center gap-3">
					<SchoolLogo size="md" />
					<div>
						<h2 class="font-heading font-bold text-sm text-white">AMCMS</h2>
						<p class="text-[10px] text-cream/60">CELTECH SHS</p>
					</div>
				</div>
				<button
					type="button"
					onclick={closeMobileDrawer}
					class="p-1 rounded-lg text-cream/70 hover:bg-white/10 text-lg"
				>
					<AppIcon name="close" size={20} />
				</button>
			</div>

			<div class="p-4 border-b border-white/5 bg-white/5 flex items-center justify-between">
				<span class="text-xs text-cream/70 font-medium">Logged in as</span>
				<span class="text-[10px] px-2 py-0.5 rounded-full bg-primary/30 text-sand font-semibold uppercase">
					{$user?.role ? ROLE_LABELS[$user.role] : ''}
				</span>
			</div>

			<nav class="flex-1 overflow-y-auto px-4 py-3 space-y-1">
				{#each navLinks as item}
					<a
						href={item.href}
						data-guide-href={item.href}
						onclick={closeMobileDrawer}
						class="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm {currentPath === item.href ? 'bg-gradient-to-r from-primary-600 to-burnt text-white font-semibold' : 'text-cream/75 hover:bg-white/10'}"
					>
						<AppIcon name={item.icon} size={18} />
						{item.label}
					</a>
				{/each}
			</nav>

			<div class="p-4 border-t border-white/10">
				<button
					type="button"
					onclick={handleLogout}
					class="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl text-xs font-medium text-cream/90 bg-burnt/30 hover:bg-burnt/50 transition-colors"
				>
					<AppIcon name="logout" size={16} /> Sign Out
				</button>
			</div>
		</div>
	{/if}

	<!-- Main Workspace Area -->
	<div class="flex-1 flex flex-col min-w-0 pb-16 lg:pb-0">
		<TopBar onToggleMobile={toggleMobileDrawer} />
		<main class="flex-1 p-4 md:p-6 lg:p-8 max-w-7xl w-full mx-auto animate-fade-in">
			{#if children}
				{@render children()}
			{/if}
		</main>
	</div>

	<!-- Mobile Bottom Navigation -->
	<MobileNav />
</div>

<PortalGuide bind:open={guideOpen} role={$user?.role ?? 'student'} />
