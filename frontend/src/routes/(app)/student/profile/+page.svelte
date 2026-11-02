<script lang="ts">
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
</script>

<div class="space-y-6">
	<PageHeader title="Student Profile & Security" subtitle="Review your account information and security settings." />
	<div class="grid grid-cols-1 gap-6 lg:grid-cols-3">
		<div class="lg:col-span-2">
			<Card title="Account Information" subtitle="Details associated with your AMCMS account">
				<div class="grid grid-cols-1 gap-4 text-xs sm:grid-cols-2">
					<div class="rounded-xl bg-surface-secondary p-3">
						<span class="block text-[10px] font-semibold uppercase text-body-muted">Full Name</span>
						<span class="text-sm font-bold text-deep-forest">{$user?.honorific ? `${$user.honorific} ` : ''}{$user?.first_name} {$user?.last_name}</span>
					</div>
					<div class="rounded-xl bg-surface-secondary p-3">
						<span class="block text-[10px] font-semibold uppercase text-body-muted">Account ID</span>
						<span class="font-mono text-sm font-bold text-deep-forest">{$user?.account_id}</span>
					</div>
					<div class="rounded-xl bg-surface-secondary p-3">
						<span class="block text-[10px] font-semibold uppercase text-body-muted">Email</span>
						<span class="text-sm font-bold text-deep-forest">{$user?.email}</span>
					</div>
					<div class="rounded-xl bg-surface-secondary p-3">
						<span class="block text-[10px] font-semibold uppercase text-body-muted">Email Verification</span>
						<span class="text-sm font-bold text-deep-forest">{$user?.email_verified ? 'Verified' : 'Not verified'}</span>
					</div>
				</div>
			</Card>
		</div>

		<Card title="Account Security" subtitle="Manage your password and verified email address.">
			<p class="mb-4 text-xs text-body-muted">Keep your password private. Use the account settings page to change your password or update your email.</p>
			<a href="/account/settings" class="btn btn-primary w-full text-xs">Open Account Settings</a>
		</Card>
	</div>
</div>
