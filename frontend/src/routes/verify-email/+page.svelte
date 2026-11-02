<script lang="ts">
	import { onMount } from 'svelte';
	import authService from '$services/auth';
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';

	let message = $state('Verifying your email address…');
	let error = $state(false);

	onMount(async () => {
		const token = new URLSearchParams(window.location.search).get('token');
		if (!token) {
			message = 'This email verification link is missing its token.';
			error = true;
			return;
		}

		const result = await authService.verifyEmail(token);
		if (result.error) {
			message = result.error;
			error = true;
			return;
		}
		message = 'Your email is verified. You can now use it for password recovery.';
	});
</script>

<svelte:head>
	<title>Verify Email | AMCMS</title>
</svelte:head>

<main class="min-h-screen bg-cream flex flex-col items-center justify-center p-6 text-center">
	<div class="bg-white max-w-md w-full rounded-3xl border border-surface-border shadow-modal p-8 space-y-5">
		<SchoolLogo size="lg" class="mx-auto" />
		<h1 class="font-heading text-2xl font-bold text-deep-forest">Email Verification</h1>
		<p class:error class="text-sm text-body-muted" role="status">{message}</p>
		<a href="/login" class="btn btn-primary inline-block text-xs">Return to Sign In</a>
	</div>
</main>
