<script lang="ts">
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import authService from '$services/auth';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';

	let token = $state('');
	let email = $state('');
	let newPassword = $state('');
	let confirmPassword = $state('');
	let submitted = $state(false);
	let loading = $state(false);
	let error = $state('');

	onMount(() => {
		token = new URLSearchParams(window.location.search).get('token') ?? '';
	});

	async function requestReset(event: Event) {
		event.preventDefault();
		loading = true;
		error = '';
		try {
			const result = await authService.requestPasswordReset({ email: email.trim() });
			if (result.error) {
				error = result.error;
				return;
			}
			submitted = true;
		} finally {
			loading = false;
		}
	}

	async function resetPassword(event: Event) {
		event.preventDefault();
		if (newPassword !== confirmPassword) {
			error = 'The new passwords do not match.';
			return;
		}
		loading = true;
		error = '';
		try {
			const result = await authService.confirmPasswordReset({
				token,
				new_password: newPassword
			});
			if (result.error) {
				error = result.error;
				return;
			}
			goto('/login?passwordReset=1', { replaceState: true });
		} finally {
			loading = false;
		}
	}
</script>

<svelte:head>
	<title>Password Recovery | AMCMS</title>
</svelte:head>

<div class="auth-page">
	<div class="auth-layout">
		<aside class="auth-story">
			<div class="auth-brand">
				<div class="auth-brand-logo"><SchoolLogo size="md" /></div>
				<div>
					<p class="auth-brand-name">AMCMS PORTAL</p>
					<p class="auth-brand-caption">CELTECH · SENIOR HIGH SCHOOL</p>
				</div>
			</div>

			<div class="auth-story-copy">
				<p class="auth-eyebrow">Account support</p>
				<h2 class="auth-story-title">A fresh start,<br /><span>when you need it.</span></h2>
				<p class="auth-story-description">
					Use your verified school email to securely regain access to your account.
				</p>
			</div>

			<p class="auth-story-note"><span></span> Your account security always comes first.</p>
		</aside>

		<main class="auth-panel">
			<div class="auth-panel-heading">
				<p class="auth-eyebrow">Secure account recovery</p>
				<h1 class="auth-panel-title">{token ? 'Set a new password' : 'Password recovery'}</h1>
				<p class="auth-panel-description">
					{token ? 'Choose a new password for your account.' : 'Enter the verified email address saved in your account.'}
				</p>
			</div>

			<div class="auth-card">
				{#if token}
					<form onsubmit={resetPassword} class="space-y-4">
						<Input
							label="New Password"
							type="password"
							autocomplete="new-password"
							bind:value={newPassword}
							required
						/>
						<Input
							label="Confirm New Password"
							type="password"
							autocomplete="new-password"
							bind:value={confirmPassword}
							required
						/>
						<p class="text-xs text-body-muted">Use at least 12 characters.</p>
						{#if error}
							<p role="alert" class="p-3 rounded-xl bg-error-light text-error text-xs font-semibold">{error}</p>
						{/if}
						<Button type="submit" variant="primary" class="w-full rounded-xl py-3 text-sm font-semibold" {loading}>
							Reset Password
						</Button>
					</form>
				{:else if submitted}
					<div class="text-center space-y-4">
						<div class="w-12 h-12 rounded-full bg-success/20 text-success-dark flex items-center justify-center text-2xl mx-auto">
							<AppIcon name="check" size={18} />
						</div>
						<h2 class="font-heading font-bold text-base text-deep-forest">Check Your Email</h2>
						<p class="text-xs text-body-muted leading-relaxed">
							If <strong class="text-deep-forest">{email}</strong> is the verified email on an active account,
							a one-time password reset link will be sent.
						</p>
						<a href="/login" class="btn btn-primary w-full text-xs">Return to Sign In</a>
					</div>
				{:else}
					<form onsubmit={requestReset} class="space-y-4">
						<Input
							label="Verified profile email"
							type="email"
							autocomplete="email"
							bind:value={email}
							required
							helperText="Enter the email address saved and verified in your account settings."
						/>
						{#if error}
							<p role="alert" class="p-3 rounded-xl bg-error-light text-error text-xs font-semibold">{error}</p>
						{/if}
						<Button type="submit" variant="primary" class="w-full rounded-xl py-3 text-sm font-semibold" {loading}>
							Send Recovery Link
						</Button>
					</form>
				{/if}
				<div class="text-center pt-5">
					<a href="/login" class="text-xs font-semibold text-primary hover:underline underline-offset-2">← Back to Sign In</a>
				</div>
			</div>
		</main>
	</div>
</div>
