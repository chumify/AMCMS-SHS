<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import api from '$lib/services/api';
	import type {
		DocumentRequest,
		InterventionLevelConfiguration,
		WorkflowCase
	} from '$types/workflow';

	let cases = $state<WorkflowCase[]>([]);
	let documentRequests = $state<DocumentRequest[]>([]);
	let levels = $state<InterventionLevelConfiguration[]>([]);
	let reviewRemarks = $state<Record<string, string>>({});
	let interventionActivity = $state<Record<string, string>>({});
	let interventionOutcome = $state<Record<string, string>>({});
	let interventionLevel = $state<Record<string, number>>({});
	let loading = $state(true);
	let loadError = $state('');
	let busyAction = $state<string | null>(null);

	async function loadData() {
		loading = true;
		loadError = '';
		const [caseResponse, documentResponse, levelResponse] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<DocumentRequest[]>('/documents/'),
			api.get<InterventionLevelConfiguration[]>('/cases/intervention-levels')
		]);
		const failed = [caseResponse.error, documentResponse.error, levelResponse.error].find(Boolean);
		if (failed) {
			loadError = failed ?? 'Unable to load Guidance case data.';
		} else {
			cases = caseResponse.data ?? [];
			documentRequests = documentResponse.data ?? [];
			levels = levelResponse.data ?? [];
			for (const studentCase of cases) {
				interventionLevel[studentCase.id] ??=
					levels.find((level) => level.is_configured)?.level ?? 1;
			}
		}
		loading = false;
	}

	async function reviewCase(studentCase: WorkflowCase) {
		busyAction = `review-${studentCase.id}`;
		const result = await api.post(`/cases/${studentCase.id}/guidance-review`, {
			body: { remarks: reviewRemarks[studentCase.id] ?? '' }
		});
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Guidance review failed', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Guidance review recorded', message: 'The case record was updated and the student notified.' });
		await loadData();
	}

	async function reviewDocument(submissionId: string, decision: 'accepted' | 'resubmission_required') {
		busyAction = submissionId;
		const result = await api.post(`/documents/submissions/${submissionId}/review`, {
			body: { decision, remarks: reviewRemarks[submissionId] ?? '' }
		});
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Document review failed', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Guidance document review recorded', message: `The document was marked ${decision.replaceAll('_', ' ')}.` });
		await loadData();
	}

	async function addIntervention(studentCase: WorkflowCase) {
		const activity = interventionActivity[studentCase.id]?.trim();
		const level = interventionLevel[studentCase.id];
		if (!activity) {
			addToast({ type: 'error', title: 'Activity required', message: 'Describe the intervention before saving.' });
			return;
		}
		busyAction = `intervention-${studentCase.id}`;
		const result = await api.post(`/cases/${studentCase.id}/interventions`, {
			body: { level, activity, outcome: interventionOutcome[studentCase.id]?.trim() || null }
		});
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Intervention not recorded', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Intervention recorded', message: 'The case record and student notification were updated.' });
		interventionActivity[studentCase.id] = '';
		interventionOutcome[studentCase.id] = '';
		await loadData();
	}

	async function endorseCase(studentCase: WorkflowCase) {
		busyAction = `endorse-${studentCase.id}`;
		const result = await api.post(`/cases/${studentCase.id}/endorse`);
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Case cannot be endorsed', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Case endorsed', message: 'The Registrar has been notified that the case is ready for Admission Slip processing.' });
		await loadData();
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Guidance Case Management"
		subtitle="Review adviser-forwarded referrals, complete sequential document reviews, and record configured interventions."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading Guidance cases…</p></Card>
	{:else if cases.length === 0}
		<Card title="No cases awaiting Guidance">
			<p class="text-sm text-body-muted">Cases appear here after the assigned Class Adviser verifies and forwards a referral.</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each cases as studentCase (studentCase.id)}
				<Card title={`${studentCase.student_name} · ${studentCase.subject_name}`} subtitle={`${studentCase.class_name} · ${studentCase.absence_count} recorded absences · ${studentCase.academic_year}`}>
					{#snippet headerActions()}
						<Badge variant={studentCase.status === 'endorsed' || studentCase.status === 'closed' ? 'success' : 'info'} size="sm">
							{studentCase.status.replaceAll('_', ' ')}
						</Badge>
					{/snippet}

					<div class="space-y-4">
						{#if studentCase.adviser_remarks}
							<p class="rounded-lg bg-surface-secondary p-3 text-xs"><strong>Adviser review:</strong> {studentCase.adviser_remarks}</p>
						{/if}
						<label class="block text-xs font-medium">
							Guidance review remarks
							<textarea bind:value={reviewRemarks[studentCase.id]} rows="2" class="mt-1 w-full rounded-xl border border-surface-border p-3" placeholder="Document the review and next steps."></textarea>
						</label>
						{#if ['forwarded_guidance', 'under_guidance_review', 'escalated'].includes(studentCase.status)}
							<div class="flex justify-end">
								<Button size="sm" loading={busyAction === `review-${studentCase.id}`} onclick={() => reviewCase(studentCase)}>Record Guidance review</Button>
							</div>
						{/if}
						{#if studentCase.guidance_remarks}
							<p class="rounded-lg bg-surface-secondary p-3 text-xs"><strong>Latest Guidance review:</strong> {studentCase.guidance_remarks}</p>
						{/if}

						<div class="space-y-3 border-t border-surface-border pt-3">
							<h3 class="text-sm font-semibold">Supporting documents</h3>
							{#each documentRequests.filter((request) => request.case_id === studentCase.id) as request (request.id)}
								<div class="rounded-xl border border-surface-border p-3">
									<p class="text-sm font-semibold">{request.category}{request.is_required ? ' · Required' : ''}</p>
									{#if request.submission}
										<div class="mt-1 flex flex-wrap items-center justify-between gap-2 text-xs">
											<p>{request.submission.original_filename} · Version {request.submission.version} · {request.submission.status.replaceAll('_', ' ')}</p>
											<Button variant="outline" size="sm" onclick={async () => {
												const result = await api.download(`/documents/submissions/${request.submission!.id}/download`);
												if (result.data) {
													const url = URL.createObjectURL(result.data);
													const anchor = document.createElement('a');
													anchor.href = url;
													anchor.download = request.submission!.original_filename;
													anchor.click();
													URL.revokeObjectURL(url);
												} else {
													addToast({ type: 'error', title: 'Download failed', message: result.error ?? 'Unable to download document.' });
												}
											}}>Download</Button>
										</div>
										{#if request.submission.status === 'guidance_review'}
											<div class="mt-3 space-y-2">
												<textarea bind:value={reviewRemarks[request.submission.id]} rows="2" class="w-full rounded-xl border border-surface-border p-3 text-xs" placeholder="Guidance review remarks for this file"></textarea>
												<div class="flex justify-end gap-2">
													<Button variant="outline" size="sm" loading={busyAction === request.submission.id} onclick={() => reviewDocument(request.submission!.id, 'resubmission_required')}>Request correction</Button>
													<Button size="sm" loading={busyAction === request.submission.id} onclick={() => reviewDocument(request.submission!.id, 'accepted')}>Accept</Button>
												</div>
											</div>
										{/if}
									{:else}
										<p class="mt-1 text-xs text-body-muted">Waiting for the student to submit this document.</p>
									{/if}
								</div>
							{:else}
								<p class="text-xs text-body-muted">No documents have been requested for this case.</p>
							{/each}
						</div>

						{#if studentCase.interventions.length}
							<div class="space-y-2 border-t border-surface-border pt-3">
								<h3 class="text-sm font-semibold">Intervention history</h3>
								{#each studentCase.interventions as intervention (intervention.id)}
									<div class="rounded-lg bg-surface-secondary p-3 text-xs">
										<p class="font-semibold">Level {intervention.level} · {intervention.created_at ? new Date(intervention.created_at).toLocaleString() : ''}</p>
										<p class="mt-1">{intervention.activity}</p>
										{#if intervention.outcome}<p class="mt-1 text-body-muted">Outcome: {intervention.outcome}</p>{/if}
									</div>
								{/each}
							</div>
						{/if}

						{#if ['under_guidance_review', 'escalated'].includes(studentCase.status)}
							<form class="space-y-3 border-t border-surface-border pt-3" onsubmit={(event) => {
								event.preventDefault();
								void addIntervention(studentCase);
							}}>
								<h3 class="text-sm font-semibold">Record a configured intervention</h3>
								<label class="block text-xs font-medium">
									Intervention level
									<select bind:value={interventionLevel[studentCase.id]} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
										{#each levels as level (level.level)}
											<option value={level.level} disabled={!level.is_configured}>Level {level.level} · {level.is_configured ? level.name : 'not configured'}</option>
										{/each}
									</select>
								</label>
								<label class="block text-xs font-medium">
									Activity
									<textarea bind:value={interventionActivity[studentCase.id]} required rows="2" class="mt-1 w-full rounded-xl border border-surface-border p-3" placeholder="Record the completed school-approved activity."></textarea>
								</label>
								<label class="block text-xs font-medium">
									Outcome
									<textarea bind:value={interventionOutcome[studentCase.id]} rows="2" class="mt-1 w-full rounded-xl border border-surface-border p-3" placeholder="Record outcome or follow-up."></textarea>
								</label>
								<div class="flex flex-wrap justify-end gap-2">
									<Button variant="outline" size="sm" type="submit" loading={busyAction === `intervention-${studentCase.id}`} disabled={!levels.some((level) => level.level === interventionLevel[studentCase.id] && level.is_configured)}>Save intervention</Button>
									<Button size="sm" loading={busyAction === `endorse-${studentCase.id}`} onclick={() => endorseCase(studentCase)}>Endorse to Registrar</Button>
								</div>
								{#if !levels.some((level) => level.is_configured)}
									<p class="text-xs text-warning-dark">The Administrator must configure an intervention level before it can be recorded.</p>
								{/if}
							</form>
						{/if}
					</div>
				</Card>
			{/each}
		</div>
	{/if}
</div>
