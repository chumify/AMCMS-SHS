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
</script>

<div class="min-h-screen bg-cream flex flex-col justify-center py-10 px-4 sm:px-6 lg:px-8">
	<div class="sm:mx-auto sm:w-full sm:max-w-md text-center">
		<div class="mx-auto flex justify-center mb-4">
			<SchoolLogo size="lg" />
		</div>

		<h1 class="font-heading text-2xl sm:text-3xl font-black text-deep-forest tracking-tight">
			AMCMS Portal
		</h1>
		<p class="text-xs sm:text-sm text-body-muted mt-1 max-w-sm mx-auto">
			Attendance Monitoring & Case Management System
		</p>
		<p class="text-[11px] font-bold text-primary tracking-wider uppercase mt-1">
			Central Luzon College of Science and Technology
		</p>
	</div>

	<div class="mt-6 sm:mx-auto sm:w-full sm:max-w-md">
		<div class="bg-white py-8 px-6 sm:px-10 shadow-modal rounded-3xl border border-surface-border">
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
					<button type="button" class="font-semibold text-primary underline" onclick={() => openLegalNotice('terms')}>Terms and Conditions</button>
					and <button type="button" class="font-semibold text-primary underline" onclick={() => openLegalNotice('privacy')}>Privacy Policy</button>.
				</p>

				{#if error}
					<div class="p-3 rounded-xl bg-error-light text-error text-xs font-semibold">
						{error}
					</div>
				{/if}

				<div class="flex justify-end text-xs">
					<a href="/forgot-password" class="font-semibold text-burnt hover:underline">
						Forgot password?
					</a>
				</div>

				<Button type="submit" variant="primary" class="w-full py-3 text-sm font-bold" {loading}>
					Sign In to Portal
				</Button>
			</form>
		</div>

		<!-- Footer note -->
		<p class="text-center text-[11px] text-body-muted mt-6">
			Senior High School Department • Academic Year 2026–2027
		</p>
	</div>
</div>

<Modal
	bind:open={legalModalOpen}
	title={legalNotice === 'terms' ? 'Terms and Conditions' : 'Privacy Policy'}
	size="xl"
>
	<LegalNotice type={legalNotice} />
</Modal>
