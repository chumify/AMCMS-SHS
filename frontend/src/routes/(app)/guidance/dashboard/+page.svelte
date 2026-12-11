<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface Appointment {
		id: string;
		status: string;
	}

	let cases = $state<WorkflowCase[]>([]);
	let appointments = $state<Appointment[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let activeCases = $derived(cases.filter((studentCase) => studentCase.status !== 'closed'));
	let scheduledAppointments = $derived(appointments.filter((appointment) => appointment.status === 'scheduled').length);
	let interventionCount = $derived(cases.reduce((count, studentCase) => count + studentCase.interventions.length, 0));

	async function loadData() {
		loading = true;
		loadError = '';
		const [caseResponse, appointmentResponse] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<Appointment[]>('/appointments/')
		]);
		if (caseResponse.error || appointmentResponse.error) {
			loadError = caseResponse.error ?? appointmentResponse.error ?? 'Unable to load Guidance dashboard.';
		} else {
			cases = caseResponse.data ?? [];
			appointments = appointmentResponse.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<div class="rounded-3xl bg-deep-forest p-6 text-cream shadow-card md:p-8">
		<span class="rounded-full bg-success/30 px-2.5 py-1 text-xs font-semibold uppercase tracking-wider text-sand">Guidance Office</span>
		<h1 class="mt-2 font-heading text-2xl font-extrabold text-white md:text-3xl">Welcome, {$user?.honorific ? `${$user.honorific} ` : ''}{$user?.first_name}</h1>
		<p class="mt-1 text-xs text-cream/70 md:text-sm">Live referrals, configured interventions, and case-linked appointments.</p>
		<div class="mt-4 flex flex-wrap gap-2">
			<a href="/guidance/cases" class="btn btn-primary text-xs"><AppIcon name="folder" size={18} /> Student Cases</a>
			<a href="/guidance/documents" class="btn btn-outline text-xs bg-white/10 text-white border-white/20 hover:bg-white/20"><AppIcon name="document" size={18} /> Documents</a>
			<a href="/guidance/admission-slips" class="btn btn-outline text-xs bg-white/10 text-white border-white/20 hover:bg-white/20"><AppIcon name="ticket" size={18} /> Admission Slips</a>
			<a href="/guidance/appointments" class="btn btn-outline text-xs bg-white/10 text-white border-white/20 hover:bg-white/20"><AppIcon name="appointment" size={18} /> Appointments</a>
		</div>
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-3">
		<StatCard title="Cases in queue" value={loading ? '—' : activeCases.length} subtitle="Adviser-forwarded referrals" variant="primary" />
		<StatCard title="Documented interventions" value={loading ? '—' : interventionCount} subtitle="Recorded against cases" variant="warning" />
		<StatCard title="Scheduled appointments" value={loading ? '—' : scheduledAppointments} subtitle="Case-linked" variant="sand" />
	</div>

	<Card title="Guidance case queue" subtitle="A referral is shown after the assigned Class Adviser forwards it.">
		{#if loading}
			<p class="text-sm text-body-muted">Loading Guidance cases…</p>
		{:else if activeCases.length === 0}
			<p class="text-sm text-body-muted">No referrals have been forwarded for Guidance review.</p>
		{:else}
			<div class="space-y-3">
				{#each activeCases.slice(0, 6) as studentCase (studentCase.id)}
					<div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-border p-3">
						<div>
							<p class="font-semibold">{studentCase.student_name} · {studentCase.subject_name}</p>
							<p class="text-xs text-body-muted">{studentCase.class_name} · {studentCase.absence_count} recorded absences</p>
						</div>
						<Badge variant={studentCase.status === 'endorsed' ? 'success' : 'info'} size="sm">{studentCase.status.replaceAll('_', ' ')}</Badge>
					</div>
				{/each}
			</div>
		{/if}
		{#snippet footer()}
			<a href="/guidance/cases" class="text-xs font-semibold text-primary hover:underline">Manage case queue</a>
		{/snippet}
	</Card>
</div>
