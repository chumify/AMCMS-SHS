<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';
	import type { WorkflowCase } from '$types/workflow';

	interface AttendanceRow {
		id: string;
		student_id: string;
		student_name: string;
		class_name: string;
		subject_name: string;
		status: string;
		timestamp: string;
	}

	interface MonitoringRow {
		studentId: string;
		studentName: string;
		className: string;
		subjectName: string;
		absences: number;
		lastAbsent: string | null;
		caseRecord?: WorkflowCase;
	}

	let records = $state<AttendanceRow[]>([]);
	let cases = $state<WorkflowCase[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let monitoredStudents = $derived.by(() => {
		const grouped = new Map<string, MonitoringRow>();
		for (const record of records) {
			if (!['absent', 'excused'].includes(record.status)) continue;
			const key = `${record.student_id}:${record.subject_name}`;
			const row = grouped.get(key) ?? {
				studentId: record.student_id,
				studentName: record.student_name,
				className: record.class_name,
				subjectName: record.subject_name,
				absences: 0,
				lastAbsent: null
			};
			row.absences += 1;
			if (!row.lastAbsent || record.timestamp > row.lastAbsent) row.lastAbsent = record.timestamp;
			grouped.set(key, row);
		}
		for (const row of grouped.values()) {
			row.caseRecord = cases.find(
				studentCase => studentCase.student_id === row.studentId && studentCase.subject_name === row.subjectName
			);
		}
		return [...grouped.values()].sort((a, b) => b.absences - a.absences);
	});

	async function loadData() {
		loading = true;
		loadError = '';
		const [recordResponse, caseResponse] = await Promise.all([
			api.get<AttendanceRow[]>('/attendance/records'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (recordResponse.error || caseResponse.error) {
			loadError = recordResponse.error ?? caseResponse.error ?? 'Unable to load attendance monitoring data.';
		} else {
			records = recordResponse.data ?? [];
			cases = caseResponse.data ?? [];
		}
		loading = false;
	}

	function addToCaseLink(studentCase?: WorkflowCase) {
		if (!studentCase) {
			addToast({ type: 'error', title: 'No referral yet', message: 'A referral is created automatically after the second same-subject absence is finalized.' });
		}
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Subject Attendance Monitoring"
		subtitle="Recorded absences are counted per student and subject. Referrals begin at the system's configured second-absence threshold."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<Card title="Recorded absences by student and subject">
		{#if loading}
			<p class="text-sm text-body-muted">Loading attendance records…</p>
		{:else if monitoredStudents.length === 0}
			<p class="text-sm text-body-muted">No absences have been recorded in your assigned classes.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Class / Subject</th>
							<th class="px-4 py-3">Recorded absences</th>
							<th class="px-4 py-3">Referral status</th>
							<th class="px-4 py-3">Latest absence</th>
							<th class="px-4 py-3 text-right">Case</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each monitoredStudents as item (`${item.studentId}-${item.subjectName}`)}
							<tr>
								<td class="px-4 py-3 font-semibold">{item.studentName}</td>
								<td class="px-4 py-3">{item.className} · {item.subjectName}</td>
								<td class="px-4 py-3 font-bold">{item.absences}</td>
								<td class="px-4 py-3">
									{#if item.caseRecord}
										<Badge variant={item.caseRecord.status === 'endorsed' || item.caseRecord.status === 'closed' ? 'success' : 'warning'} size="sm">{item.caseRecord.status.replaceAll('_', ' ')}</Badge>
									{:else}
										<span class="text-body-muted">No referral</span>
									{/if}
								</td>
								<td class="px-4 py-3">{item.lastAbsent ? new Date(item.lastAbsent).toLocaleDateString() : '—'}</td>
								<td class="px-4 py-3 text-right">
									{#if item.caseRecord}
										<a class="font-semibold text-primary hover:underline" href="/adviser/interventions">Review case</a>
									{:else}
										<button type="button" class="font-semibold text-primary hover:underline" onclick={() => addToCaseLink(item.caseRecord)}>Threshold info</button>
									{/if}
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
