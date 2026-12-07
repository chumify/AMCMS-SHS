<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { getAttendanceReport, type AttendanceReportResponse } from '$lib/services/reports';

	let report = $state<AttendanceReportResponse | null>(null);
	let loading = $state(true);
	let error = $state('');

	async function loadReport() {
		loading = true;
		error = '';
		const res = await getAttendanceReport();
		if (res.error) {
			error = res.error;
		} else {
			report = res.data;
		}
		loading = false;
	}

	onMount(() => {
		void loadReport();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="School-Wide Attendance Logs"
		subtitle="Comprehensive records compiled from Senior High School QR check-in sessions"
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadReport} disabled={loading}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if error}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{error}
		</div>
	{/if}

	<Card title="Department Attendance Summary">
		{#if loading}
			<p class="text-sm text-body-muted">Loading attendance summary…</p>
		{:else if !report || report.by_section.length === 0}
			<p class="text-sm text-body-muted">No attendance sessions have been recorded yet.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
						<tr>
							<th class="px-4 py-3">Class Section</th>
							<th class="px-4 py-3">Enrolled</th>
							<th class="px-4 py-3">Sessions</th>
							<th class="px-4 py-3">Present</th>
							<th class="px-4 py-3">Late</th>
							<th class="px-4 py-3">Absences</th>
							<th class="px-4 py-3 text-right">Attendance Rate</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each report.by_section as log (log.class_name)}
							<tr class="hover:bg-cream/30 transition-colors">
								<td class="px-4 py-3 font-bold text-primary">{log.class_name}</td>
								<td class="px-4 py-3 text-body-muted">{log.enrolled}</td>
								<td class="px-4 py-3 text-body-muted">{log.sessions}</td>
								<td class="px-4 py-3 text-success-dark font-semibold">{log.present}</td>
								<td class="px-4 py-3 text-warning-dark font-semibold">{log.late}</td>
								<td class="px-4 py-3 text-error-dark font-semibold">{log.absent}</td>
								<td class="px-4 py-3 text-right">
									<Badge variant="primary" size="sm">{log.attendance_rate}%</Badge>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
