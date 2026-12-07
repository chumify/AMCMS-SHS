<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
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
		title="Class Attendance Analytics"
		subtitle="Cross-subject attendance trends and statistics for your advisory section(s)"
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
		<Card><p class="text-sm text-body-muted">Loading attendance analytics…</p></Card>
	{:else if report}
		<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
			<StatCard
				title="Overall Attendance"
				value={`${report.summary.attendance_rate}%`}
				subtitle={`${report.summary.total_sessions} session(s)`}
				variant="primary"
			/>
			<StatCard
				title="On-Time Rate"
				value={`${report.summary.on_time_rate}%`}
				subtitle={`${report.summary.present} present record(s)`}
				variant="success"
			/>
			<StatCard
				title="Late Arrivals"
				value={String(report.summary.late)}
				subtitle="Recorded late scans"
				variant="warning"
			/>
			<StatCard
				title="Absences"
				value={String(report.summary.absent)}
				subtitle={`${report.summary.excused} excused`}
				variant="default"
			/>
		</div>

		<Card title="Attendance Rates Across Assigned Subjects">
			{#if report.by_subject.length === 0}
				<p class="text-sm text-body-muted">No attendance sessions have been recorded for your advisory class yet.</p>
			{:else}
				<div class="space-y-4">
					{#each report.by_subject as sa (sa.subject_name)}
						<div class="space-y-1.5 p-3 rounded-xl hover:bg-cream/30 transition-colors">
							<div class="flex items-center justify-between text-xs">
								<span class="font-bold text-deep-forest">{sa.subject_name}</span>
								<span class="font-mono font-bold {sa.attendance_rate >= 90 ? 'text-success-dark' : 'text-warning-dark'}">{sa.attendance_rate}%</span>
							</div>
							<div class="w-full h-2 rounded-full bg-surface-secondary overflow-hidden">
								<div
									class="h-full rounded-full {sa.attendance_rate >= 95 ? 'bg-primary' : sa.attendance_rate >= 90 ? 'bg-sand' : 'bg-burnt'}"
									style="width: {sa.attendance_rate}%"
								></div>
							</div>
							<div class="flex justify-between text-[11px] text-body-muted pt-0.5">
								<span>Present: {sa.present}</span>
								<span>Late: {sa.late}</span>
								<span>Absent: {sa.absent}</span>
								<span>Sessions: {sa.sessions}</span>
							</div>
						</div>
					{/each}
				</div>
			{/if}
		</Card>
	{/if}
</div>
