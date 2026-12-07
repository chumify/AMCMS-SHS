<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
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
		title="Attendance Analytics & Telemetry"
		subtitle="Macro-level attendance figures and compliance monitoring across SHS grade levels"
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

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading attendance telemetry…</p></Card>
	{:else if report}
		<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
			<StatCard
				title="Overall Attendance"
				value={`${report.summary.attendance_rate}%`}
				subtitle={`${report.summary.total_records} total record(s)`}
				variant="primary"
			/>
			<StatCard
				title="Sessions Conducted"
				value={String(report.summary.total_sessions)}
				subtitle={`${report.by_section.length} active section(s)`}
				variant="sand"
			/>
			<StatCard
				title="On-Time Adherence"
				value={`${report.summary.on_time_rate}%`}
				subtitle={`${report.summary.present} present on time`}
				variant="success"
			/>
			<StatCard
				title="Recorded Absences"
				value={String(report.summary.absent)}
				subtitle={`${report.summary.excused} excused`}
				variant="default"
			/>
		</div>

		<Card title="Monthly Attendance Trends">
			{#if report.monthly_trends.length === 0}
				<p class="text-sm text-body-muted">No monthly attendance records have been recorded yet.</p>
			{:else}
				<div class="overflow-x-auto rounded-xl border border-surface-border">
					<table class="w-full text-left text-xs">
						<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
							<tr>
								<th class="px-4 py-3">Month</th>
								<th class="px-4 py-3">Verified Present</th>
								<th class="px-4 py-3">Late</th>
								<th class="px-4 py-3">Absences</th>
								<th class="px-4 py-3 text-right">Attendance Rate</th>
							</tr>
						</thead>
						<tbody class="divide-y divide-surface-border">
							{#each report.monthly_trends as m (m.month)}
								<tr class="hover:bg-cream/30 transition-colors">
									<td class="px-4 py-3 font-semibold text-deep-forest">{m.month}</td>
									<td class="px-4 py-3 text-success-dark font-semibold">{m.present.toLocaleString()}</td>
									<td class="px-4 py-3 text-warning-dark font-semibold">{m.late.toLocaleString()}</td>
									<td class="px-4 py-3 text-error-dark font-semibold">{m.absent.toLocaleString()}</td>
									<td class="px-4 py-3 text-right">
										<Badge variant="primary" size="sm">{m.attendance_rate}%</Badge>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		</Card>
	{/if}
</div>
