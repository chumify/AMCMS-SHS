<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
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
	let caseId = $state('');
	let scheduledAt = $state('');
	let purpose = $state('');
	let loading = $state(true);
	let loadError = $state('');
	let saving = $state(false);
	let updatingId = $state<string | null>(null);

	async function loadData() {
		loading = true;
		loadError = '';
		const [appointmentResponse, caseResponse] = await Promise.all([
			api.get<Appointment[]>('/appointments/'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (appointmentResponse.error || caseResponse.error) {
			loadError = appointmentResponse.error ?? caseResponse.error ?? 'Unable to load appointments.';
		} else {
			appointments = appointmentResponse.data ?? [];
			cases = caseResponse.data ?? [];
			caseId ||= cases.find((item) => ['under_guidance_review', 'escalated', 'endorsed'].includes(item.status))?.id ?? '';
		}
		loading = false;
	}

	async function createAppointment(event: SubmitEvent) {
		event.preventDefault();
		if (!caseId || !scheduledAt || !purpose.trim()) return;
		saving = true;
		const result = await api.post<Appointment>('/appointments/', {
			body: {
				case_id: caseId,
				scheduled_at: new Date(scheduledAt).toISOString(),
				purpose: purpose.trim()
			}
		});
		saving = false;
		if (result.error) {
			addToast({ type: 'error', title: 'Appointment not scheduled', message: result.error });
			return;
		}
		purpose = '';
		scheduledAt = '';
		addToast({ type: 'success', title: 'Appointment scheduled', message: 'The student was notified of the appointment.' });
		await loadData();
	}

	async function updateAppointment(appointment: Appointment, status: 'completed' | 'cancelled') {
		updatingId = appointment.id;
		const result = status === 'cancelled'
			? await api.delete(`/appointments/${appointment.id}`)
			: await api.put(`/appointments/${appointment.id}`, { body: { status } });
		updatingId = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Appointment not updated', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Appointment updated', message: `Appointment marked ${status}.` });
		await loadData();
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
		title="Guidance Appointment Schedule"
		subtitle="Schedule and document case-linked follow-up appointments."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<Card title="Schedule an appointment">
		{#if cases.filter((item) => ['under_guidance_review', 'escalated', 'endorsed'].includes(item.status)).length === 0}
			<p class="text-sm text-body-muted">A case must be forwarded by the Adviser and accepted into Guidance review before an appointment can be scheduled.</p>
		{:else}
			<form class="grid gap-3 md:grid-cols-2" onsubmit={createAppointment}>
				<label class="text-xs font-medium">
					Student case
					<select bind:value={caseId} required class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each cases.filter((item) => ['under_guidance_review', 'escalated', 'endorsed'].includes(item.status)) as studentCase (studentCase.id)}
							<option value={studentCase.id}>{studentCase.student_name} · {studentCase.subject_name}</option>
						{/each}
					</select>
				</label>
				<label class="text-xs font-medium">
					Local date and time
					<input type="datetime-local" bind:value={scheduledAt} required class="mt-1 w-full rounded-xl border border-surface-border p-2.5" />
				</label>
				<label class="text-xs font-medium md:col-span-2">
					Purpose
					<textarea bind:value={purpose} required minlength="3" maxlength="2000" rows="2" class="mt-1 w-full rounded-xl border border-surface-border p-3" placeholder="State the appointment purpose."></textarea>
				</label>
				<div class="md:col-span-2 flex justify-end">
					<Button type="submit" loading={saving}>Schedule appointment</Button>
				</div>
			</form>
		{/if}
	</Card>

	<Card title="Scheduled and past appointments">
		{#if loading}
			<p class="text-sm text-body-muted">Loading appointments…</p>
		{:else if appointments.length === 0}
			<p class="text-sm text-body-muted">No appointments have been scheduled.</p>
		{:else}
			<div class="space-y-3">
				{#each appointments as appointment (appointment.id)}
					{@const relatedCase = caseForAppointment(appointment)}
					<div class="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-surface-border p-4">
						<div>
							<p class="font-semibold">{relatedCase?.student_name ?? 'Student case'}</p>
							<p class="text-xs text-body-muted">{relatedCase?.subject_name ?? appointment.case_id} · {new Date(appointment.scheduled_at).toLocaleString()}</p>
							<p class="mt-2 text-sm">{appointment.purpose}</p>
						</div>
						<div class="flex items-center gap-2">
							<Badge variant={appointment.status === 'scheduled' ? 'info' : appointment.status === 'completed' ? 'success' : 'neutral'} size="sm">{appointment.status}</Badge>
							{#if appointment.status === 'scheduled'}
								<Button variant="outline" size="sm" loading={updatingId === appointment.id} onclick={() => updateAppointment(appointment, 'cancelled')}>Cancel</Button>
								<Button size="sm" loading={updatingId === appointment.id} onclick={() => updateAppointment(appointment, 'completed')}>Complete</Button>
							{/if}
						</div>
					</div>
				{/each}
			</div>
		{/if}
	</Card>
</div>
