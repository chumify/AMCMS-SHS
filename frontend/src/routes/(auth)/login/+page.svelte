<script lang="ts">
	import { goto } from '$app/navigation';
	import { getDashboardPath } from '$stores/auth';
	import { addToast } from '$stores/toast';
	import authService from '$services/auth';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';
	import Modal from '$components/ui/Modal.svelte';
	import LegalNotice from '$components/legal/LegalNotice.svelte';

	let identifier = $state('');
	let password = $state('');
	let loading = $state(false);
	let googleLoading = $state(false);
	let error = $state('');
	let legalModalOpen = $state(false);
	let legalNotice = $state<'terms' | 'privacy'>('terms');

	function openLegalNotice(notice: 'terms' | 'privacy') {
		legalNotice = notice;
		legalModalOpen = true;
	}

	async function handleLogin(e?: Event) {
		if (e) e.preventDefault();
		loading = true;
		error = '';

		try {
			const result = await authService.login({
				identifier: identifier.trim(),
				password
			});

			if (result.error || !result.data) {
				error = result.error ?? 'Unable to sign in. Please try again.';
				return;
			}

			const { user } = result.data;
			addToast({
				type: 'success',
				title: 'Welcome to AMCMS',
				message: `Logged in as ${user.first_name} ${user.last_name}`
			});

			goto(user.must_change_password ? '/account/settings?required=1' : getDashboardPath(user.role));
		} catch (err) {
			error = err instanceof Error ? err.message : 'Unable to sign in. Please try again.';
		} finally {
			loading = false;
		}
	}

	async function handleGoogleLogin() {
		googleLoading = true;
		error = '';
		try {
			const signInError = await authService.signInWithGoogle();
			if (signInError) error = signInError;
		} catch (err) {
			error = err instanceof Error ? err.message : 'Google sign-in could not be started.';
		} finally {
			googleLoading = false;
		}
	}
</script>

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
				<p class="auth-eyebrow">Attendance · Guidance · Growth</p>
				<h2 class="auth-story-title">Stay connected.<br /><span>Stay on track.</span></h2>
				<p class="auth-story-description">
					One secure place for attendance, student support, and the people who help every learner thrive.
				</p>
			</div>

			<p class="auth-story-note"><span></span> A calmer way to keep your school day moving.</p>
		</aside>

		<main class="auth-panel">
			<div class="auth-panel-heading">
				<p class="auth-eyebrow">Student &amp; Staff Portal</p>
				<h1 class="auth-panel-title">Welcome back</h1>
				<p class="auth-panel-description">Sign in with your school account to continue.</p>
			</div>

			<div class="auth-card">
				<form class="space-y-4" onsubmit={handleLogin}>
					<Input
						label="Student ID / Account ID"
						type="text"
						placeholder="Enter your student or account ID"
						autocomplete="username"
						bind:value={identifier}
						required
					/>

					<Input
						label="Password"
						type="password"
						placeholder="••••••••"
						autocomplete="current-password"
						showPasswordToggle
						bind:value={password}
						required
					/>

					<p class="text-xs text-body-muted leading-relaxed">
						Please review our
						<button
							type="button"
							class="font-semibold text-primary underline underline-offset-2"
							onclick={() => openLegalNotice('terms')}>Terms and Conditions</button
						>
						and
						<button
							type="button"
							class="font-semibold text-primary underline underline-offset-2"
							onclick={() => openLegalNotice('privacy')}>Privacy Policy</button
						>.
					</p>

					{#if error}
						<div class="p-3 rounded-xl bg-error-light text-error text-xs font-semibold">
							{error}
						</div>
					{/if}

					<div class="flex justify-end text-xs">
						<a href="/forgot-password" class="font-semibold text-burnt hover:underline underline-offset-2">
							Forgot password?
						</a>
					</div>

					<Button type="submit" variant="primary" class="w-full rounded-xl py-3 text-sm font-bold" {loading}>
						Sign In to Portal
					</Button>

					<div class="flex items-center gap-3 text-xs text-body-muted" aria-hidden="true">
						<span class="h-px flex-1 bg-surface-border"></span>
						<span>or continue with</span>
						<span class="h-px flex-1 bg-surface-border"></span>
					</div>

					<Button
						type="button"
						variant="outline"
						class="w-full rounded-xl py-3 text-sm font-bold"
						disabled={loading}
						loading={googleLoading}
						onclick={handleGoogleLogin}
					>
						<span aria-hidden="true" class="font-bold text-base">G</span>
						Sign in with Google
					</Button>
				</form>
			</div>

			<p class="auth-footer">Senior High School Department <span aria-hidden="true">·</span> Academic Year 2026–2027</p>
		</main>
	</div>
</div>

<Modal
	bind:open={legalModalOpen}
	title={legalNotice === 'terms' ? 'Terms and Conditions' : 'Privacy Policy'}
	size="xl"
>
	<LegalNotice type={legalNotice} />
</Modal>
