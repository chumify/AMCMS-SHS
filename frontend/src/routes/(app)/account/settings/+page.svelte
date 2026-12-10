<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import authService from '$services/auth';
	import { getDashboardPath, updateCurrentUser, user } from '$stores/auth';

	let email = $state('');
	let currentPassword = $state('');
	let newPassword = $state('');
	let confirmPassword = $state('');
	let emailSaving = $state(false);
	let verificationCode = $state('');
	let verificationSaving = $state(false);
	let passwordSaving = $state(false);
	let emailMessage = $state('');
	let emailError = $state('');
	let verificationError = $state('');
	let passwordError = $state('');
	let passwordRequired = $state(false);

	onMount(() => {
		email = $user?.email ?? '';
		passwordRequired = new URLSearchParams(window.location.search).get('required') === '1';
	});

	async function saveEmail(event: Event) {
		event.preventDefault();
		emailSaving = true;
		emailMessage = '';
		emailError = '';
		try {
			const result = await authService.updateEmail(email.trim());
			if (result.error || !result.data) {
				emailError = result.error ?? 'Could not update your email address.';
				return;
			}
			email = result.data.email;
			updateCurrentUser({
				email: result.data.email,
				email_verified: result.data.email_verified
			});
			emailMessage = result.data.message;
		} finally {
			emailSaving = false;
		}
	}

	async function verifyEmail(event: Event) {
		event.preventDefault();
		verificationError = '';
		emailMessage = '';
		const code = verificationCode.replace(/\D/g, '');
		if (code.length !== 6) {
			verificationError = 'Enter the six-digit code from your email.';
			return;
		}
		verificationSaving = true;
		try {
			const result = await authService.verifyEmail(code);
			if (result.error) {
				verificationError = result.error;
				return;
			}
			verificationCode = '';
			updateCurrentUser({ email_verified: true });
			emailMessage = result.data?.message ?? 'Email verified successfully.';
		} finally {
			verificationSaving = false;
		}
	}

	function handleVerificationCodeInput(event: Event) {
		const codeInput = event.currentTarget as HTMLInputElement;
		const digitsOnly = codeInput.value.replace(/\D/g, '').slice(0, 6);
		codeInput.value = digitsOnly;
		verificationCode = digitsOnly;
	}

	async function changePassword(event: Event) {
		event.preventDefault();
		passwordError = '';
		if (newPassword !== confirmPassword) {
			passwordError = 'The new passwords do not match.';
			return;
		}
		if (newPassword.length < 12) {
			passwordError = 'Use at least 12 characters for your new password.';
			return;
		}

		passwordSaving = true;
		try {
			const result = await authService.changePassword({
				current_password: currentPassword,
				new_password: newPassword
			});
			if (result.error) {
				passwordError = result.error;
				return;
			}

			updateCurrentUser({ must_change_password: false });
			currentPassword = '';
			newPassword = '';
			confirmPassword = '';
			passwordRequired = false;
			if ($user) goto(getDashboardPath($user.role), { replaceState: true });
		} finally {
			passwordSaving = false;
		}
	}
</script>

<svelte:head>
	<title>Account Settings | AMCMS</title>
</svelte:head>

<div class="space-y-6">
	<PageHeader title="Account Settings" subtitle="Manage your recovery email and password" />

	{#if passwordRequired}
		<div role="alert" class="rounded-2xl border border-burnt/30 bg-burnt/10 p-4 text-sm text-deep-forest">
			<strong>Change your default password before continuing.</strong>
			<p class="mt-1">This protects your account from anyone using the shared demonstration password.</p>
		</div>
	{/if}

	<div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
		<Card title="Recovery Email" subtitle="Verify an email address before using password recovery">
			<p class="mb-4 text-sm text-body-muted">
				Verification status:
				<strong class:text-success-dark={$user?.email_verified} class:text-burnt={!$user?.email_verified}>
					{$user?.email_verified ? 'Verified' : 'Not verified'}
				</strong>
			</p>
			<form onsubmit={saveEmail} class="space-y-4">
				<Input
					label="Email address"
					type="email"
					autocomplete="email"
					bind:value={email}
					required
				/>
				{#if emailError}
					<p role="alert" class="text-sm text-error">{emailError}</p>
				{/if}
				{#if emailMessage}
					<p role="status" class="text-sm text-success-dark">{emailMessage}</p>
				{/if}
				<Button type="submit" variant="primary" class="w-full" loading={emailSaving}>
					Save and Send Verification
				</Button>
			</form>
			{#if !$user?.email_verified}
				<form onsubmit={verifyEmail} class="mt-5 space-y-4 border-t border-surface-border pt-5">
					<label for="email-verification-code" class="block text-sm font-medium text-body">
						Email verification code
					</label>
					<input
						id="email-verification-code"
						name="code"
						type="text"
						inputmode="numeric"
						autocomplete="one-time-code"
						placeholder="000000"
						maxlength="12"
						value={verificationCode}
						oninput={handleVerificationCodeInput}
						required
						class="w-full rounded-xl border border-surface-border bg-white px-4 py-2.5 font-mono text-lg tracking-[0.3em] text-body placeholder:text-body-muted/50 focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
					/>
					{#if verificationError}
						<p role="alert" class="text-sm text-error">{verificationError}</p>
					{/if}
					<Button type="submit" variant="primary" class="w-full" loading={verificationSaving}>
						Verify Email
					</Button>
				</form>
			{/if}
		</Card>

		<Card title="Change Password" subtitle="Use a unique password only you know">
			<form onsubmit={changePassword} class="space-y-4">
				<Input
					label="Current Password"
					type="password"
					autocomplete="current-password"
					bind:value={currentPassword}
					required
				/>
				<Input
					label="New Password"
					type="password"
					autocomplete="new-password"
					bind:value={newPassword}
					required
					helperText="At least 12 characters."
				/>
				<Input
					label="Confirm New Password"
					type="password"
					autocomplete="new-password"
					bind:value={confirmPassword}
					required
				/>
				{#if passwordError}
					<p role="alert" class="text-sm text-error">{passwordError}</p>
				{/if}
				<Button type="submit" variant="primary" class="w-full" loading={passwordSaving}>
					Update Password
				</Button>
			</form>
		</Card>
	</div>

	{#if $user}
		<p class="text-xs text-body-muted">
			Account ID: <strong class="font-mono text-deep-forest">{$user.account_id}</strong>
		</p>
	{/if}
</div>
