<script lang="ts">
	import { onMount } from 'svelte';
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface AttendanceRow {
		id: string;
		student_id: string;
		class_name: string;
		status: string;
	}

	let cases = $state<WorkflowCase[]>([]);
	let records = $state<AttendanceRow[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let attendanceRate = $derived(
		records.length
			? Math.round((records.filter((record) => ['present', 'late'].includes(record.status)).length / records.length) * 100)
			: null
	);
	let studentCount = $derived(new Set(records.map((record) => record.student_id)).size);
	let classCount = $derived(new Set(records.map((record) => record.class_name)).size);

	async function loadData() {
		loading = true;
		loadError = '';
		const [caseResponse, recordResponse] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<AttendanceRow[]>('/attendance/records')
		]);
		if (caseResponse.error || recordResponse.error) {
			loadError = caseResponse.error ?? recordResponse.error ?? 'Unable to load adviser dashboard data.';
		} else {
			cases = caseResponse.data ?? [];
			records = recordResponse.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<div class="rounded-3xl bg-deep-forest p-6 text-cream shadow-card md:p-8">
		<span class="rounded-full bg-sand/30 px-2.5 py-1 text-xs font-semibold uppercase tracking-wider text-sand">Class Adviser Portal</span>
		<h1 class="mt-2 font-heading text-2xl font-extrabold text-white md:text-3xl">Welcome, {$user?.honorific ? `${$user.honorific} ` : ''}{$user?.first_name}</h1>
		<p class="mt-1 text-xs text-cream/70 md:text-sm">Live case and attendance totals for your assigned classes.</p>
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
		<StatCard title="Assigned class sections" value={loading ? '—' : classCount} subtitle="With recorded attendance" variant="primary" />
		<StatCard title="Students observed" value={loading ? '—' : studentCount} subtitle="In attendance records" variant="success" />
		<StatCard title="Attendance rate" value={loading ? '—' : attendanceRate === null ? '—' : `${attendanceRate}%`} subtitle="Present or late records" variant="sand" />
		<StatCard title="Active referrals" value={loading ? '—' : cases.length} subtitle="Per-subject cases" variant="warning" />
	</div>

	<Card title="Assigned attendance referrals" subtitle="Referrals are created by the system after the second same-subject absence.">
		{#if loading}
			<p class="text-sm text-body-muted">Loading referrals…</p>
		{:else if cases.length === 0}
			<p class="text-sm text-body-muted">No referrals are assigned to your adviser account.</p>
		{:else}
			<div class="space-y-3">
				{#each cases.slice(0, 5) as studentCase (studentCase.id)}
					<div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-border p-3">
						<div>
							<p class="font-semibold">{studentCase.student_name} · {studentCase.subject_name}</p>
							<p class="text-xs text-body-muted">{studentCase.class_name} · {studentCase.absence_count} recorded absences</p>
						</div>
						<Badge variant={studentCase.status === 'endorsed' || studentCase.status === 'closed' ? 'success' : 'warning'} size="sm">{studentCase.status.replaceAll('_', ' ')}</Badge>
					</div>
				{/each}
			</div>
		{/if}
		{#snippet footer()}
			<a href="/adviser/interventions" class="text-xs font-semibold text-primary hover:underline">Open referral queue</a>
		{/snippet}
	</Card>
</div>
