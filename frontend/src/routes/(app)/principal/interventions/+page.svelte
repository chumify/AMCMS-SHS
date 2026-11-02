<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import api from '$lib/services/api';
	import type { PrincipalEscalation } from '$types/workflow';

	let escalations = $state<PrincipalEscalation[]>([]);
	let decisions = $state<Record<string, string>>({});
	let remarks = $state<Record<string, string>>({});
	let loading = $state(true);
	let loadError = $state('');
	let savingId = $state<string | null>(null);

	async function loadEscalations() {
		loading = true;
		loadError = '';
		const result = await api.get<PrincipalEscalation[]>('/escalations/');
		if (result.error) {
			loadError = result.error;
		} else {
			escalations = result.data ?? [];
		}
		loading = false;
	}

	async function recordDecision(escalation: PrincipalEscalation) {
		const decision = decisions[escalation.id]?.trim();
		const decisionRemarks = remarks[escalation.id]?.trim();
		if (!decision || !decisionRemarks) {
			addToast({ type: 'error', title: 'Decision details required', message: 'Enter the decision and supporting remarks.' });
			return;
		}
		savingId = escalation.id;
		const result = await api.post(`/escalations/${escalation.id}/decision`, {
			body: { decision, remarks: decisionRemarks }
		});
		savingId = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Decision not saved', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Principal decision recorded', message: 'The case team has been notified.' });
		await loadEscalations();
	}

	onMount(() => {
		void loadEscalations();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Principal Escalation Review"
		subtitle="Review third-absence escalations and record a school decision with an auditable rationale."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadEscalations}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading principal escalations…</p></Card>
	{:else if escalations.length === 0}
		<Card title="No escalations awaiting review">
			<p class="text-sm text-body-muted">Third same-subject absence escalations will appear here after the teacher closes the attendance session.</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each escalations as escalation (escalation.id)}
				<Card title={`${escalation.student_name} · ${escalation.subject}`} subtitle={`${escalation.absence_count} recorded absences · Triggered ${new Date(escalation.triggered_at).toLocaleString()}`}>
					{#snippet headerActions()}
						<Badge variant={escalation.status === 'reviewed' ? 'success' : 'warning'} size="sm">{escalation.status.replaceAll('_', ' ')}</Badge>
					{/snippet}

					{#if escalation.decisions.length}
						<div class="space-y-2">
							<h3 class="text-sm font-semibold">Decision history</h3>
							{#each escalation.decisions as item}
								<div class="rounded-lg bg-surface-secondary p-3 text-xs">
									<p class="font-semibold">{item.decision} · {new Date(item.created_at).toLocaleString()}</p>
									<p class="mt-1">{item.remarks}</p>
								</div>
							{/each}
						</div>
					{/if}

					{#if escalation.status !== 'reviewed'}
						<form class="mt-4 space-y-3 border-t border-surface-border pt-4" onsubmit={(event) => {
							event.preventDefault();
							void recordDecision(escalation);
						}}>
							<label class="block text-xs font-medium">
								Decision
								<input bind:value={decisions[escalation.id]} required minlength="2" maxlength="100" class="mt-1 w-full rounded-xl border border-surface-border px-3 py-2" placeholder="Record the decision authorized by school policy" />
							</label>
							<label class="block text-xs font-medium">
								Rationale and actions
								<textarea bind:value={remarks[escalation.id]} required minlength="3" maxlength="4000" rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3" placeholder="Document rationale, follow-up, and responsible personnel."></textarea>
							</label>
							<div class="flex justify-end">
								<Button type="submit" size="sm" loading={savingId === escalation.id}>Record decision</Button>
							</div>
						</form>
					{/if}
				</Card>
			{/each}
		</div>
	{/if}
</div>
