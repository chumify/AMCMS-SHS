<script lang="ts">
	import AppShell from '$components/layout/AppShell.svelte';
	import { onMount } from 'svelte';
	import { get } from 'svelte/store';
	import { page } from '$app/stores';
	import {
		isAuthLoading,
		user,
		getDashboardPath,
		getPortalPrefix,
		portalGuidePending
	} from '$stores/auth';
	import { addToast } from '$stores/toast';
	import { loadNotifications } from '$stores/notifications';
	import { goto } from '$app/navigation';
	import type { UserRole } from '$types/auth';

	let { children } = $props();
	let guideOpen = $state(false);

	const portalPrefixes = [
		'student',
		'teacher',
		'adviser',
		'registrar',
		'guidance',
		'principal',
		'admin'
	];

	function checkRBACPermission(
		currentPath: string,
		currentUserRole?: UserRole | null,
		mustChangePassword = false
	) {
		if (mustChangePassword && !currentPath.startsWith('/account/settings')) {
			goto('/account/settings?required=1', { replaceState: true });
			return;
		}

		if (!currentUserRole) return;

		const segments = currentPath.split('/').filter(Boolean);
		if (segments.length === 0) return;

		const targetPortal = segments[0];
		const allowedPortal = getPortalPrefix(currentUserRole);

		if (portalPrefixes.includes(targetPortal)) {
			if (targetPortal !== allowedPortal) {
				const authorizedDashboard = getDashboardPath(currentUserRole);
				if (targetPortal !== 'registrar' || allowedPortal !== 'admin') {
					addToast({
						type: 'error',
						title: 'Access Restricted (403)',
						message: `Your account (${currentUserRole.toUpperCase()}) cannot access the ${targetPortal.toUpperCase()} portal.`
					});
				}
				goto(authorizedDashboard, { replaceState: true });
			}
		}
	}

	onMount(() => {
		const validateRoute = () => {
			const currentUser = get(user);
			if (!currentUser) {
				goto('/login', { replaceState: true });
				return;
			}
			void loadNotifications().then((error) => {
				if (error) {
					addToast({ type: 'error', title: 'Notifications unavailable', message: error });
				}
			});
			checkRBACPermission(
				$page?.url?.pathname ?? '',
				currentUser.role,
				currentUser.must_change_password
			);
		};

		if (!get(isAuthLoading)) {
			validateRoute();
			return;
		}

		let unsubscribe = () => {};
		unsubscribe = isAuthLoading.subscribe((loading) => {
			if (!loading) {
				unsubscribe();
				validateRoute();
			}
		});
		return unsubscribe;
	});

	// Reactively enforce RBAC when URL changes
	$effect(() => {
		const pathname = $page?.url?.pathname;
		if ($user && pathname) {
			checkRBACPermission(
				pathname,
				$user.role,
				$user.must_change_password
			);
		}
	});

	$effect(() => {
		if ($user && !$user.must_change_password && $portalGuidePending) {
			guideOpen = true;
			portalGuidePending.set(false);
		}
	});
</script>

{#if !$isAuthLoading && $user}
	<AppShell bind:guideOpen>
		{@render children()}
	</AppShell>
{:else}
	<div class="min-h-screen bg-cream flex items-center justify-center">
		<p class="text-sm font-medium text-body-muted">Loading workspace…</p>
	</div>
{/if}
