<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { PrincipalEscalation } from '$types/workflow';

	let escalations = $state<PrincipalEscalation[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadEscalations() {
		loading = true;
		loadError = '';
		const result = await api.get<PrincipalEscalation[]>('/escalations/');
		if (result.error) {
			loadError = result.error;
		} else {
			escalations = result.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadEscalations();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Principal Attendance Escalations"
		subtitle="Third same-subject absence escalation records. Decisions and rationales are maintained in the review queue."
	>
		{#snippet actions()}
			<a href="/principal/interventions" class="btn btn-primary btn-sm">Open decision queue</a>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadEscalations}>Retry</Button>
		</div>
	{/if}

	<Card title={`${escalations.length} escalation records`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading escalation records…</p>
		{:else if escalations.length === 0}
			<p class="text-sm text-body-muted">No third-absence escalations have been generated.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Subject</th>
							<th class="px-4 py-3">Recorded absences</th>
							<th class="px-4 py-3">Triggered</th>
							<th class="px-4 py-3">Decision status</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each escalations as escalation (escalation.id)}
							<tr>
								<td class="px-4 py-3 font-semibold">{escalation.student_name}</td>
								<td class="px-4 py-3">{escalation.subject}</td>
								<td class="px-4 py-3">{escalation.absence_count}</td>
								<td class="px-4 py-3">{new Date(escalation.triggered_at).toLocaleString()}</td>
								<td class="px-4 py-3"><Badge variant={escalation.status === 'reviewed' ? 'success' : 'warning'} size="sm">{escalation.status}</Badge></td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
