<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { addToast } from '$stores/toast';
	import { getDashboardPath } from '$stores/auth';
	import authService from '$services/auth';
	import Button from '$components/ui/Button.svelte';
	import { getSupabaseClient } from '$lib/supabaseClient';

	let loading = $state(true);
	let error = $state('');

	onMount(() => {
		void completeGoogleSignIn();
	});

	async function completeGoogleSignIn() {
		const supabase = getSupabaseClient();
		if (!supabase) {
			error = 'Google sign-in is not configured. Contact the system administrator.';
			loading = false;
			return;
		}

		try {
			const { data, error: sessionError } = await supabase.auth.getSession();
			if (sessionError) throw sessionError;
			const session = data.session;
			if (!session) throw new Error('Google sign-in did not return a session. Please try again.');

			const identity = session.user;
			const emailVerified = Boolean(
				identity.email_confirmed_at || identity.user_metadata?.email_verified === true
			);
			if (identity.app_metadata.provider !== 'google' || !identity.email || !emailVerified) {
				throw new Error('A Google account with a verified email is required.');
			}

			const result = await authService.exchangeGoogleSession(session.access_token);
			if (result.error || !result.data) {
				throw new Error(result.error ?? 'Your Google email is not linked to an active AMCMS account.');
			}

			const { user } = result.data;
			addToast({
				type: 'success',
				title: 'Welcome to AMCMS',
				message: `Signed in as ${user.first_name} ${user.last_name}`
			});
			await goto(user.must_change_password ? '/account/settings?required=1' : getDashboardPath(user.role));
		} catch (err) {
			error = err instanceof Error ? err.message : 'Google sign-in failed. Please try again.';
		} finally {
			loading = false;
		}
	}

	async function returnToLogin() {
		const supabase = getSupabaseClient();
		if (supabase) await supabase.auth.signOut();
		await goto('/login');
	}
</script>

<svelte:head>
	<title>Google sign-in · AMCMS</title>
</svelte:head>

<main class="min-h-screen flex items-center justify-center bg-cream p-6">
	<section class="w-full max-w-md rounded-xl border border-surface-border bg-white p-8 text-center shadow-card">
		<h1 class="text-xl font-bold text-deep-forest">Google sign-in</h1>
		{#if loading}
			<p class="mt-3 text-sm text-body-muted" aria-live="polite">Verifying your account…</p>
		{:else if error}
			<p class="mt-4 rounded-lg bg-error-light p-3 text-sm text-error" role="alert">{error}</p>
			<Button class="mt-5 w-full" variant="outline" onclick={returnToLogin}>Return to sign in</Button>
		{/if}
	</section>
</main>