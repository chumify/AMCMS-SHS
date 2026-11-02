<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';

	interface AttendanceRow {
		id: string;
		subject_name: string;
		status: string;
	}

	interface SubjectSummary {
		name: string;
		present: number;
		late: number;
		absent: number;
		rate: number;
	}

	let records = $state<AttendanceRow[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let subjects = $derived.by(() => {
		const grouped = new Map<string, SubjectSummary>();
		for (const record of records) {
			const subject = grouped.get(record.subject_name) ?? {
				name: record.subject_name,
				present: 0,
				late: 0,
				absent: 0,
				rate: 0
			};
			if (record.status === 'present') subject.present += 1;
			else if (record.status === 'late') subject.late += 1;
			else if (record.status === 'absent' || record.status === 'excused') subject.absent += 1;
			grouped.set(record.subject_name, subject);
		}
		for (const subject of grouped.values()) {
			const total = subject.present + subject.late + subject.absent;
			subject.rate = total ? Math.round(((subject.present + subject.late) / total) * 100) : 0;
		}
		return [...grouped.values()].sort((a, b) => a.name.localeCompare(b.name));
	});

	let totalPresent = $derived(records.filter((record) => record.status === 'present').length);
	let totalLate = $derived(records.filter((record) => record.status === 'late').length);
	let totalAbsences = $derived(records.filter((record) => ['absent', 'excused'].includes(record.status)).length);
	let attendanceRate = $derived(
		records.length
			? Math.round((records.filter((record) => ['present', 'late'].includes(record.status)).length / records.length) * 100)
			: 0
	);

	async function loadAttendance() {
		loading = true;
		loadError = '';
		const response = await api.get<AttendanceRow[]>('/attendance/records');
		if (response.error) {
			loadError = response.error;
		} else {
			records = response.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadAttendance();
	});
</script>

<div class="space-y-6">
	<PageHeader title="Attendance Overview" subtitle="Attendance totals from your recorded class sessions.">
		{#snippet actions()}
			<a href="/student/attendance/history" class="btn btn-primary text-xs">Detailed History</a>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadAttendance}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
		<StatCard title="Attendance Rate" value={loading ? '—' : `${attendanceRate}%`} subtitle="Present or late records" variant="primary" />
		<StatCard title="Present" value={loading ? '—' : totalPresent} subtitle="Recorded sessions" variant="success" />
		<StatCard title="Late" value={loading ? '—' : totalLate} subtitle="Recorded sessions" variant="warning" />
		<StatCard title="Absences" value={loading ? '—' : totalAbsences} subtitle="Excused absences included" variant="default" />
	</div>

	<div class="space-y-4">
		<h2 class="font-heading text-base font-semibold text-deep-forest">Subject-by-Subject Attendance</h2>
		{#if loading}
			<Card><p class="text-sm text-body-muted">Loading attendance records…</p></Card>
		{:else if subjects.length === 0}
			<Card><p class="text-sm text-body-muted">No attendance records are available yet.</p></Card>
		{:else}
			<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
				{#each subjects as subject (subject.name)}
					<Card>
						<div class="space-y-3">
							<div class="flex items-start justify-between gap-3">
								<h3 class="font-heading text-sm font-bold text-deep-forest">{subject.name}</h3>
								<strong class="font-heading text-base {subject.rate >= 90 ? 'text-success-dark' : subject.rate >= 80 ? 'text-warning-dark' : 'text-error-dark'}">{subject.rate}%</strong>
							</div>
							<div class="h-2 w-full overflow-hidden rounded-full bg-surface-secondary">
								<div class="h-full rounded-full bg-primary" style="width: {subject.rate}%"></div>
							</div>
							<div class="flex items-center justify-between border-t border-surface-border/60 pt-1 text-xs">
								<span class="text-body-muted">Present: <strong class="text-success-dark">{subject.present}</strong></span>
								<span class="text-body-muted">Late: <strong class="text-warning-dark">{subject.late}</strong></span>
								<span class="text-body-muted">Absent: <strong class="text-error-dark">{subject.absent}</strong></span>
							</div>
						</div>
					</Card>
				{/each}
			</div>
		{/if}
	</div>
</div>
