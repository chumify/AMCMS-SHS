<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import api from '$lib/services/api';
	import type { AuditLogEntry } from '$types/workflow';

	let logs = $state<AuditLogEntry[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadLogs() {
		loading = true;
		loadError = '';
		const result = await api.get<AuditLogEntry[]>('/audit-logs/', { params: { limit: 500 } });
		if (result.error) {
			loadError = result.error;
		} else {
			logs = result.data ?? [];
		}
		loading = false;
	}

	function exportLogs() {
		if (!logs.length) {
			addToast({ type: 'error', title: 'Nothing to export', message: 'No audit entries are currently loaded.' });
			return;
		}
		const columns = ['created_at', 'actor_name', 'actor_role', 'action', 'entity_type', 'entity_id', 'details'];
		const escapeCell = (value: string | null) => `"${(value ?? '').replaceAll('"', '""')}"`;
		const csv = [
			columns.join(','),
			...logs.map((entry) => [
				entry.created_at,
				entry.actor_name,
				entry.actor_role,
				entry.action,
				entry.entity_type,
				entry.entity_id,
				entry.details
			].map(escapeCell).join(','))
		].join('\r\n');
		const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
		const anchor = document.createElement('a');
		anchor.href = url;
		anchor.download = 'amcms-audit-logs.csv';
		anchor.click();
		URL.revokeObjectURL(url);
	}

	onMount(() => {
		void loadLogs();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="System Audit Logs"
		subtitle="Append-only records of authorized attendance and case-management actions."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={exportLogs}>Export loaded entries</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadLogs}>Retry</Button>
		</div>
	{/if}

	<Card title={`${logs.length} recent audit entries`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading audit trail…</p>
		{:else if logs.length === 0}
			<p class="text-sm text-body-muted">No audit entries are available.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Timestamp</th>
							<th class="px-4 py-3">Actor</th>
							<th class="px-4 py-3">Action</th>
							<th class="px-4 py-3">Target</th>
							<th class="px-4 py-3">Details</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each logs as entry (entry.id)}
							<tr>
								<td class="whitespace-nowrap px-4 py-3">{new Date(entry.created_at).toLocaleString()}</td>
								<td class="px-4 py-3">
									<p class="font-semibold">{entry.actor_name}</p>
									<p class="text-body-muted">{entry.actor_role}</p>
								</td>
								<td class="px-4 py-3 font-semibold">{entry.action.replaceAll('_', ' ')}</td>
								<td class="px-4 py-3">{entry.entity_type} · {entry.entity_id}</td>
								<td class="max-w-sm whitespace-pre-wrap px-4 py-3 text-body-muted">{entry.details ?? '—'}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
