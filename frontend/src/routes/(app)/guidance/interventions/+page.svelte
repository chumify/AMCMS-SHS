<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { WorkflowCase, WorkflowIntervention } from '$types/workflow';

	interface InterventionRow extends WorkflowIntervention {
		case_id: string;
	}

	let records = $state<InterventionRow[]>([]);
	let cases = $state<WorkflowCase[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadData() {
		loading = true;
		loadError = '';
		const [interventionResponse, caseResponse] = await Promise.all([
			api.get<InterventionRow[]>('/cases/interventions'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (interventionResponse.error || caseResponse.error) {
			loadError = interventionResponse.error ?? caseResponse.error ?? 'Unable to load intervention history.';
		} else {
			records = interventionResponse.data ?? [];
			cases = caseResponse.data ?? [];
		}
		loading = false;
	}

	function caseForRecord(record: InterventionRow) {
		return cases.find((studentCase) => studentCase.id === record.case_id);
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Intervention Records"
		subtitle="Auditable records of Guidance activities documented against configured school intervention levels."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<Card>
		{#if loading}
			<p class="text-sm text-body-muted">Loading intervention history…</p>
		{:else if records.length === 0}
			<p class="text-sm text-body-muted">No Guidance interventions have been recorded.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student / case</th>
							<th class="px-4 py-3">Configured level</th>
							<th class="px-4 py-3">Activity</th>
							<th class="px-4 py-3">Outcome</th>
							<th class="px-4 py-3">Recorded</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each records as record (record.id)}
							{@const relatedCase = caseForRecord(record)}
							<tr>
								<td class="px-4 py-3">
									<p class="font-semibold">{relatedCase?.student_name ?? 'Case'}</p>
									<p class="text-body-muted">{relatedCase?.subject_name ?? record.case_id}</p>
								</td>
								<td class="px-4 py-3">Level {record.level}</td>
								<td class="max-w-sm px-4 py-3">{record.activity}</td>
								<td class="max-w-sm px-4 py-3 text-body-muted">{record.outcome ?? '—'}</td>
								<td class="whitespace-nowrap px-4 py-3">{record.created_at ? new Date(record.created_at).toLocaleString() : '—'}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
