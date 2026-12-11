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
			total_records: number;
			present: number;
			late: number;
			absent: number;
			excused: number;
			attendance_rate: number;
			on_time_rate: number;
		};
		by_subject: Array<{
			subject_name: string;
			sessions: number;
			present: number;
			late: number;
			absent: number;
			excused: number;
			attendance_rate: number;
		}>;
	}

	interface AttendanceRow {
		id: string;
		student_id: string;
		student_number: string;
		student_name: string;
		class_name: string;
		subject_name: string;
		status: string;
	}

	let report = $state<AttendanceReport | null>(null);
	let records = $state<AttendanceRow[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let absenceWatchlist = $derived.by(() => {
		const grouped = new Map<string, { student_name: string; student_number: string; class_name: string; subject_name: string; absences: number }>();
		for (const r of records) {
			if (!['absent', 'excused'].includes(r.status)) continue;
			const key = `${r.student_id}:${r.subject_name}`;
			const entry = grouped.get(key) ?? {
				student_name: r.student_name,
				student_number: r.student_number,
				class_name: r.class_name,
				subject_name: r.subject_name,
				absences: 0
			};
			entry.absences += 1;
			grouped.set(key, entry);
		}
		return [...grouped.values()].sort((a, b) => b.absences - a.absences);
	});

	async function loadReport() {
		loading = true;
		loadError = '';
		const [repRes, recRes] = await Promise.all([
			api.get<AttendanceReport>('/reports/attendance'),
			api.get<AttendanceRow[]>('/attendance/records')
		]);
		if (repRes.error || recRes.error) {
			loadError = repRes.error ?? recRes.error ?? 'Unable to load attendance reports.';
		} else {
			report = repRes.data;
			records = recRes.data ?? [];
		}
		loading = false;
	}

	async function exportCsv() {
		const res = await api.download('/reports/attendance/export');
		if (!res.data) {
			addToast({ type: 'error', title: 'Export failed', message: res.error ?? 'Could not export report.' });
			return;
		}
		const url = URL.createObjectURL(res.data);
		const a = document.createElement('a');
		a.href = url;
		a.download = 'teacher-attendance-report.csv';
		a.click();
		URL.revokeObjectURL(url);
	}

	onMount(() => {
		void loadReport();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Subject Attendance Reports"
		subtitle="Attendance summaries and per-subject absence totals across your assigned classes."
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
		<StatCard title="Sessions Conducted" value={loading ? '—' : report?.summary.total_sessions ?? 0} variant="primary" />
		<StatCard title="Attendance Rate" value={loading ? '—' : `${report?.summary.attendance_rate ?? 0}%`} variant="success" />
		<StatCard title="Late Arrivals" value={loading ? '—' : report?.summary.late ?? 0} variant="warning" />
		<StatCard title="Total Absences" value={loading ? '—' : report?.summary.absent ?? 0} variant="sand" />
	</div>

	<Card title="Attendance Summary by Subject">
		{#if loading}
			<p class="text-sm text-body-muted">Loading subject summaries…</p>
		{:else if !report?.by_subject.length}
			<p class="text-sm text-body-muted">No completed sessions found for your subjects yet.</p>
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

	<Card title="Per-Subject Absence Threshold Watchlist" subtitle="Two absences in the same subject triggers an automatic Class Adviser referral.">
		{#if loading}
			<p class="text-sm text-body-muted">Checking absence counts…</p>
		{:else if absenceWatchlist.length === 0}
			<p class="text-sm text-body-muted">No student absences have been recorded in your subjects.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Class & Subject</th>
							<th class="px-4 py-3">Subject Absences</th>
							<th class="px-4 py-3 text-right">Status</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each absenceWatchlist as item}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">
									<div>{item.student_name}</div>
									<div class="font-mono text-[10px] text-body-muted">{item.student_number}</div>
								</td>
								<td class="px-4 py-3">{item.subject_name} · <span class="text-body-muted">{item.class_name}</span></td>
								<td class="px-4 py-3 font-bold text-error-dark">{item.absences}</td>
								<td class="px-4 py-3 text-right">
									<Badge variant={item.absences >= 2 ? 'error' : 'warning'} size="sm">
										{item.absences >= 2 ? 'Referral Threshold Reached' : '1 Absence'}
									</Badge>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
