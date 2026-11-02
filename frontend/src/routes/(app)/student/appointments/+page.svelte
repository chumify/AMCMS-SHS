<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface Appointment {
		id: string;
		case_id: string;
		student_id: string;
		staff_id: string;
		scheduled_at: string;
		purpose: string;
		status: 'scheduled' | 'completed' | 'cancelled';
		created_at: string;
	}

	let appointments = $state<Appointment[]>([]);
	let cases = $state<WorkflowCase[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadData() {
		loading = true;
		loadError = '';
		const [appointmentResponse, caseResponse] = await Promise.all([
			api.get<Appointment[]>('/appointments/'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (appointmentResponse.error || caseResponse.error) {
			loadError = appointmentResponse.error ?? caseResponse.error ?? 'Unable to load your appointments.';
		} else {
			appointments = appointmentResponse.data ?? [];
			cases = caseResponse.data ?? [];
		}
		loading = false;
	}

	function caseForAppointment(appointment: Appointment) {
		return cases.find((item) => item.id === appointment.case_id);
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="My Guidance Appointments"
		subtitle="Review follow-up appointments scheduled for your attendance case."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<Card>
		{#if loading}
			<p class="text-sm text-body-muted">Loading your appointments…</p>
		{:else if appointments.length === 0}
			<div class="py-8 text-center">
				<p class="font-semibold">No appointments scheduled</p>
				<p class="mt-1 text-xs text-body-muted">Guidance appointments linked to your attendance cases will be listed here.</p>
			</div>
		{:else}
			<div class="space-y-3">
				{#each appointments as appointment (appointment.id)}
					{@const relatedCase = caseForAppointment(appointment)}
					<div class="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-surface-border p-4">
						<div>
							<h3 class="font-semibold">{relatedCase?.subject_name ?? 'Attendance case appointment'}</h3>
							<p class="text-xs text-body-muted">{relatedCase?.class_name ?? ''} · {new Date(appointment.scheduled_at).toLocaleString()}</p>
							<p class="mt-2 text-sm">{appointment.purpose}</p>
						</div>
						<div class="flex items-center gap-2">
							<Badge variant={appointment.status === 'scheduled' ? 'info' : appointment.status === 'completed' ? 'success' : 'neutral'} size="sm">{appointment.status}</Badge>
						</div>
					</div>
				{/each}
			</div>
		{/if}
	</Card>
</div>
