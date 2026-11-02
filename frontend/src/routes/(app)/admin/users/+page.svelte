<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';

	interface UserAccount {
		id: string;
		account_id: string;
		email: string;
		first_name: string;
		last_name: string;
		honorific: string | null;
		role: string;
		is_active: boolean;
		email_verified: boolean;
	}

	let users = $state<UserAccount[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadUsers() {
		loading = true;
		loadError = '';
		const result = await api.get<UserAccount[]>('/users/');
		if (result.error) {
			loadError = result.error;
		} else {
			users = result.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadUsers();
	});
</script>

<div class="space-y-6">
	<PageHeader title="User Accounts & RBAC" subtitle="Accounts and roles currently provisioned in the AMCMS database.">
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadUsers}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadUsers}>Retry</Button>
		</div>
	{/if}

	<Card title={`${users.length} provisioned accounts`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading user accounts…</p>
		{:else if users.length === 0}
			<p class="text-sm text-body-muted">No user accounts were returned by the database.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Full name</th>
							<th class="px-4 py-3">Account ID</th>
							<th class="px-4 py-3">Email</th>
							<th class="px-4 py-3">System role</th>
							<th class="px-4 py-3">Email verified</th>
							<th class="px-4 py-3 text-right">Status</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each users as account (account.id)}
							<tr>
								<td class="px-4 py-3 font-semibold">{account.honorific ? `${account.honorific} ` : ''}{account.first_name} {account.last_name}</td>
								<td class="px-4 py-3 font-mono">{account.account_id}</td>
								<td class="px-4 py-3">{account.email}</td>
								<td class="px-4 py-3 font-semibold uppercase text-primary">{account.role}</td>
								<td class="px-4 py-3">{account.email_verified ? 'Verified' : 'Not verified'}</td>
								<td class="px-4 py-3 text-right"><Badge variant={account.is_active ? 'success' : 'error'} size="sm">{account.is_active ? 'Active' : 'Inactive'}</Badge></td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
