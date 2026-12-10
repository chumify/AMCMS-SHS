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

		const result = await authService.verifyEmailLink(token);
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

<main class="auth-page">
	<div class="auth-centered-card space-y-5">
		<SchoolLogo size="lg" class="mx-auto" />
		<p class="auth-eyebrow">AMCMS account security</p>
		<h1 class="font-heading text-2xl font-bold text-deep-forest">Email Verification</h1>
		<p class:error class="text-sm text-body-muted" role="status">{message}</p>
		<a href="/login" class="btn btn-primary w-full text-sm">Return to Sign In</a>
	</div>
</main>
