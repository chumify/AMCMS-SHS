<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import api from '$lib/services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface TeachingClass {
		class_name: string;
		subject_name: string;
		academic_year: string;
		grading_period: string;
		total_enrolled: number;
	}

	interface AttendanceSession {
		id: string;
		class_name: string;
		subject_name: string;
		status: 'active' | 'closed';
		created_at: string;
		attendees: Array<{ id: string; student_id: string; name: string; time: string; status: string }>;
	}

	let classes = $state<TeachingClass[]>([]);
	let sessions = $state<AttendanceSession[]>([]);
	let cases = $state<WorkflowCase[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let activeSession = $derived(sessions.find((session) => session.status === 'active'));
	let enrollmentPlaces = $derived(classes.reduce((total, item) => total + item.total_enrolled, 0));

	async function loadData() {
		loading = true;
		loadError = '';
		const [classResponse, sessionResponse, caseResponse] = await Promise.all([
			api.get<TeachingClass[]>('/attendance/classes'),
			api.get<AttendanceSession[]>('/attendance/sessions'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		const failed = [classResponse.error, sessionResponse.error, caseResponse.error].find(Boolean);
		if (failed) {
			loadError = failed ?? 'Unable to load teacher dashboard.';
		} else {
			classes = classResponse.data ?? [];
			sessions = sessionResponse.data ?? [];
			cases = caseResponse.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<div class="rounded-3xl bg-deep-forest p-6 text-cream shadow-card md:p-8">
		<span class="rounded-full bg-primary/30 px-2.5 py-1 text-xs font-semibold uppercase tracking-wider text-sand">Teacher Portal</span>
		<h1 class="mt-2 font-heading text-2xl font-extrabold text-white md:text-3xl">Welcome, {$user?.honorific ? `${$user.honorific} ` : ''}{$user?.first_name}</h1>
		<p class="mt-1 text-xs text-cream/70 md:text-sm">Use the assigned-class attendance flow to scan student QR codes.</p>
		<div class="mt-4 flex flex-wrap gap-2">
			<a href="/teacher/attendance" class="btn btn-primary text-xs"><AppIcon name="camera" size={18} /> Attendance scanner</a>
			<a href="/teacher/classes" class="btn btn-outline text-xs">Assigned classes</a>
		</div>
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
		<StatCard title="Teaching assignments" value={loading ? '—' : classes.length} subtitle="Configured class-subject periods" variant="primary" />
		<StatCard title="Enrolled subject places" value={loading ? '—' : enrollmentPlaces} subtitle="May include students in multiple subjects" variant="default" />
		<StatCard title="Active session" value={loading ? '—' : activeSession ? '1' : '0'} subtitle={activeSession ? activeSession.class_name : 'No session open'} variant="success" />
		<StatCard title="Attendance referrals" value={loading ? '—' : cases.length} subtitle="Automatically generated" variant="warning" />
	</div>

	<div class="grid grid-cols-1 gap-6 lg:grid-cols-3">
		<div class="space-y-4 lg:col-span-2">
			<Card title="Assigned classes" subtitle="Attendance is restricted to these class, subject, and term assignments.">
				{#if loading}
					<p class="text-sm text-body-muted">Loading assignments…</p>
				{:else if classes.length === 0}
					<p class="text-sm text-body-muted">No classes are assigned. Contact the school administrator to configure your teaching load.</p>
				{:else}
					<div class="divide-y divide-surface-border">
						{#each classes as teachingClass (`${teachingClass.class_name}-${teachingClass.subject_name}-${teachingClass.academic_year}-${teachingClass.grading_period}`)}
							<div class="flex flex-wrap items-center justify-between gap-3 py-3">
								<div>
									<h3 class="font-semibold">{teachingClass.subject_name}</h3>
									<p class="text-xs text-body-muted">{teachingClass.class_name} · {teachingClass.academic_year} · {teachingClass.grading_period} · {teachingClass.total_enrolled} enrolled</p>
								</div>
								<a href="/teacher/attendance" class="btn btn-primary btn-sm">Start QR attendance</a>
							</div>
						{/each}
					</div>
				{/if}
			</Card>
		</div>

		<Card title="Automatic attendance referrals" subtitle="Referral thresholds are subject-specific; teachers do not create them manually.">
			{#if loading}
				<p class="text-sm text-body-muted">Loading referrals…</p>
			{:else if cases.length === 0}
				<p class="text-sm text-body-muted">No referrals have been generated for your classes.</p>
			{:else}
				<div class="space-y-3">
					{#each cases.slice(0, 5) as studentCase (studentCase.id)}
						<div class="rounded-xl border border-surface-border p-3">
							<div class="flex items-start justify-between gap-2">
								<p class="text-xs font-semibold">{studentCase.student_name}</p>
								<Badge variant={studentCase.absence_count >= 3 ? 'error' : 'warning'} size="sm">{studentCase.absence_count} absences</Badge>
							</div>
							<p class="mt-1 text-[11px] text-body-muted">{studentCase.class_name} · {studentCase.subject_name}</p>
							<p class="mt-1 text-[11px]">{studentCase.status.replaceAll('_', ' ')}</p>
						</div>
					{/each}
				</div>
			{/if}
			{#snippet footer()}
				<a href="/teacher/referrals" class="text-xs font-semibold text-primary hover:underline">View referral status</a>
			{/snippet}
		</Card>
	</div>
</div>
