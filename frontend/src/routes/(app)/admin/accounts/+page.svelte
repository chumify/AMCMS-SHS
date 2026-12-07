<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import { ROLE_LABELS } from '$lib/constants';
	import api from '$lib/services/api';
	import type { UserRole } from '$types/auth';

	interface UserAccount {
		id: string;
		account_id: string;
		email: string;
		first_name: string;
		last_name: string;
		honorific: string | null;
		role: UserRole;
		is_active: boolean;
		email_verified: boolean;
	}

	let accounts = $state<UserAccount[]>([]);
	let loading = $state(true);
	let loadError = $state('');
	let busyId = $state<string | null>(null);

	async function loadAccounts() {
		loading = true;
		loadError = '';
		const res = await api.get<UserAccount[]>('/users/');
		if (res.error) {
			loadError = res.error;
		} else {
			accounts = res.data ?? [];
		}
		loading = false;
	}

	async function toggleAccountStatus(acc: UserAccount) {
		busyId = acc.id;
		const nextActive = !acc.is_active;
		const res = await api.put(`/users/${acc.id}`, {
			body: { is_active: nextActive }
		});
		busyId = null;

		if (res.error) {
			addToast({
				type: 'error',
				title: 'Status Update Failed',
				message: res.error
			});
			return;
		}

		accounts = accounts.map((item) =>
			item.id === acc.id ? { ...item, is_active: nextActive } : item
		);
		addToast({
			type: 'success',
			title: nextActive ? 'Account Activated' : 'Account Suspended',
			message: `${acc.account_id} (${acc.first_name} ${acc.last_name}) is now ${nextActive ? 'active' : 'suspended'}.`
		});
	}

	async function resetPassword(acc: UserAccount) {
		busyId = acc.id;
		const res = await api.post<{ message: string }>('/auth/password-reset/request', {
			body: { identifier: acc.account_id }
		});
		busyId = null;

		if (res.error) {
			addToast({
				type: 'error',
				title: 'Reset Request Failed',
				message: res.error
			});
			return;
		}

		addToast({
			type: 'info',
			title: 'Reset Request Processed',
			message: res.data?.message ?? `Password reset instructions sent for ${acc.account_id}.`
		});
	}

	onMount(() => {
		void loadAccounts();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Account Security & Access Control"
		subtitle="Manage password resets, verification status, and active account access"
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadAccounts} disabled={loading}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadAccounts}>Retry</Button>
		</div>
	{/if}

	<Card title={`${accounts.length} Managed Accounts`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading account security records…</p>
		{:else if accounts.length === 0}
			<p class="text-sm text-body-muted">No accounts found.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
						<tr>
							<th class="px-4 py-3">Account</th>
							<th class="px-4 py-3">Email</th>
							<th class="px-4 py-3">Role</th>
							<th class="px-4 py-3">Email Verified</th>
							<th class="px-4 py-3">Status</th>
							<th class="px-4 py-3 text-right">Actions</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each accounts as acc (acc.id)}
							<tr class="hover:bg-cream/30 transition-colors">
								<td class="px-4 py-3">
									<div class="font-semibold text-deep-forest">
										{acc.honorific ? `${acc.honorific} ` : ''}{acc.first_name} {acc.last_name}
									</div>
									<div class="font-mono text-[11px] text-body-muted">{acc.account_id}</div>
								</td>
								<td class="px-4 py-3 text-body-muted">{acc.email}</td>
								<td class="px-4 py-3 text-body font-medium">{ROLE_LABELS[acc.role] ?? acc.role}</td>
								<td class="px-4 py-3">
									<Badge variant={acc.email_verified ? 'success' : 'warning'} size="sm">
										{acc.email_verified ? 'Verified' : 'Unverified'}
									</Badge>
								</td>
								<td class="px-4 py-3">
									<Badge variant={acc.is_active ? 'success' : 'error'} size="sm">
										{acc.is_active ? 'Active' : 'Suspended'}
									</Badge>
								</td>
								<td class="px-4 py-3 text-right">
									<div class="inline-flex items-center gap-2">
										<Button
											variant="outline"
											size="sm"
											disabled={busyId === acc.id}
											onclick={() => toggleAccountStatus(acc)}
										>
											{acc.is_active ? 'Suspend' : 'Activate'}
										</Button>
										<Button
											variant="outline"
											size="sm"
											disabled={busyId === acc.id}
											onclick={() => resetPassword(acc)}
										>
											Reset Password
										</Button>
									</div>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
