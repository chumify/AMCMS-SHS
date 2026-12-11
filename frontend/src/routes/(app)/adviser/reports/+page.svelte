<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface AttendanceReport {
		summary: {
			total_sessions: number;
			present: number;
			late: number;
			absent: number;
			attendance_rate: number;
		};
		by_subject: Array<{
			subject_name: string;
			sessions: number;
			present: number;
			late: number;
			absent: number;
			attendance_rate: number;
		}>;
	}

	let report = $state<AttendanceReport | null>(null);
	let loading = $state(true);
	let loadError = $state('');

	async function loadReport() {
		loading = true;
		loadError = '';
		const res = await api.get<AttendanceReport>('/reports/attendance');
		if (res.error) {
			loadError = res.error;
		} else {
			report = res.data;
		}
		loading = false;
	}

	async function exportCsv() {
		const res = await api.download('/reports/attendance/export');
		if (!res.data) {
			addToast({ type: 'error', title: 'Export failed', message: res.error ?? 'Could not export section report.' });
			return;
		}
		const url = URL.createObjectURL(res.data);
		const a = document.createElement('a');
		a.href = url;
		a.download = 'adviser-section-attendance.csv';
		a.click();
		URL.revokeObjectURL(url);
	}

	onMount(() => {
		void loadReport();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Advisory Section Reports"
		subtitle="Section-level attendance summaries across all subjects in your advisory class."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadReport}>Refresh</Button>
			<Button variant="primary" size="sm" onclick={exportCsv}>Export CSV</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
		<StatCard title="Sessions Recorded" value={loading ? '—' : report?.summary.total_sessions ?? 0} variant="primary" />
		<StatCard title="Section Attendance" value={loading ? '—' : `${report?.summary.attendance_rate ?? 0}%`} variant="success" />
		<StatCard title="Late Check-ins" value={loading ? '—' : report?.summary.late ?? 0} variant="warning" />
		<StatCard title="Recorded Absences" value={loading ? '—' : report?.summary.absent ?? 0} variant="sand" />
	</div>

	<Card title="Attendance Breakdown by Subject">
		{#if loading}
			<p class="text-sm text-body-muted">Loading section attendance report…</p>
		{:else if !report?.by_subject.length}
			<p class="text-sm text-body-muted">No attendance records available for your advisory section yet.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Subject</th>
							<th class="px-4 py-3">Sessions</th>
							<th class="px-4 py-3">Present</th>
							<th class="px-4 py-3">Late</th>
							<th class="px-4 py-3">Absent</th>
							<th class="px-4 py-3 text-right">Attendance Rate</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each report.by_subject as row}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">{row.subject_name}</td>
								<td class="px-4 py-3">{row.sessions}</td>
								<td class="px-4 py-3 text-success-dark font-semibold">{row.present}</td>
								<td class="px-4 py-3 text-warning-dark font-semibold">{row.late}</td>
								<td class="px-4 py-3 text-error-dark font-semibold">{row.absent}</td>
								<td class="px-4 py-3 text-right">
									<Badge variant={row.attendance_rate >= 85 ? 'success' : 'warning'} size="sm">{row.attendance_rate}%</Badge>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
