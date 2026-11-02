<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface Appointment {
		id: string;
		case_id: string;
		student_id: string;
		scheduled_at: string;
		purpose: string;
		status: 'scheduled' | 'completed' | 'cancelled';
	}

	let appointments = $state<Appointment[]>([]);
	let cases = $state<WorkflowCase[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let followUps = $derived(
		appointments.map((appointment) => ({
			appointment,
			studentCase: cases.find((studentCase) => studentCase.id === appointment.case_id)
		}))
	);

	async function loadData() {
		loading = true;
		loadError = '';
		const [appointmentResponse, caseResponse] = await Promise.all([
			api.get<Appointment[]>('/appointments/'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (appointmentResponse.error || caseResponse.error) {
			loadError = appointmentResponse.error ?? caseResponse.error ?? 'Unable to load follow-up appointments.';
		} else {
			appointments = appointmentResponse.data ?? [];
			cases = caseResponse.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Post-Intervention Follow-Ups"
		subtitle="Case-linked appointments scheduled by Guidance."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadData}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading follow-up appointments…</p></Card>
	{:else if followUps.length === 0}
		<Card><p class="text-sm text-body-muted">No follow-up appointments have been scheduled.</p></Card>
	{:else}
		<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
			{#each followUps as followUp (followUp.appointment.id)}
				<Card title={followUp.studentCase?.student_name ?? 'Student'} subtitle={followUp.studentCase?.class_name ?? 'Case-linked appointment'}>
					{#snippet headerActions()}
						<Badge variant={followUp.appointment.status === 'completed' ? 'success' : followUp.appointment.status === 'cancelled' ? 'neutral' : 'warning'} size="sm">
							{followUp.appointment.status}
						</Badge>
					{/snippet}
					<div class="space-y-2 text-xs">
						<p class="text-body-muted"><strong>Scheduled:</strong> {new Date(followUp.appointment.scheduled_at).toLocaleString()}</p>
						<p class="text-body-muted"><strong>Purpose:</strong> {followUp.appointment.purpose}</p>
						{#if followUp.studentCase}
							<p class="text-body-muted"><strong>Subject:</strong> {followUp.studentCase.subject_name}</p>
						{/if}
					</div>
				</Card>
			{/each}
		</div>
	{/if}
</div>
