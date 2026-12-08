<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { WorkflowCase } from '$types/workflow';

	let cases = $state<WorkflowCase[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadCases() {
		loading = true;
		loadError = '';
		const result = await api.get<WorkflowCase[]>('/cases/');
		if (result.error) {
			loadError = result.error;
		} else {
			cases = result.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadCases();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Attendance Referral Status"
		subtitle="Referrals are created automatically when the second same-subject absence is finalized. A third absence creates a separate Principal escalation."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadCases}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadCases}>Retry</Button>
		</div>
	{/if}

	<Card title="Cases linked to your teaching assignments">
		{#if loading}
			<p class="text-sm text-body-muted">Loading referral records…</p>
		{:else if cases.length === 0}
			<p class="text-sm text-body-muted">No automatic attendance referrals have been created for your classes.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student number</th>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Year &amp; section</th>
							<th class="px-4 py-3">Class / Subject</th>
							<th class="px-4 py-3">Absences</th>
							<th class="px-4 py-3">Adviser workflow status</th>
							<th class="px-4 py-3">Latest adviser review</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each cases as studentCase (studentCase.id)}
							<tr>
								<td class="px-4 py-3 font-mono text-body-muted">{studentCase.student_number}</td>
								<td class="px-4 py-3 font-semibold">{studentCase.student_name}</td>
								<td class="px-4 py-3 text-body-muted">
									{#if studentCase.year_level || studentCase.section}
										Grade {studentCase.year_level ?? '—'} · {studentCase.section ?? '—'}
									{:else}
										—
									{/if}
								</td>
								<td class="px-4 py-3">{studentCase.class_name} · {studentCase.subject_name}</td>
								<td class="px-4 py-3 font-semibold">{studentCase.absence_count}</td>
								<td class="px-4 py-3"><Badge variant={studentCase.status === 'forwarded_guidance' || studentCase.status === 'endorsed' ? 'success' : 'warning'} size="sm">{studentCase.status.replaceAll('_', ' ')}</Badge></td>
								<td class="max-w-sm px-4 py-3 text-body-muted">{studentCase.adviser_remarks ?? 'Awaiting Adviser review'}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
