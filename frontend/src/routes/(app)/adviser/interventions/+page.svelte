<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import api from '$lib/services/api';
	import type { DocumentRequest, WorkflowCase } from '$types/workflow';

	let cases = $state<WorkflowCase[]>([]);
	let documentRequests = $state<DocumentRequest[]>([]);
	let remarks = $state<Record<string, string>>({});
	let requestCategories = $state<Record<string, string>>({});
	let loading = $state(true);
	let loadError = $state('');
	let busyAction = $state<string | null>(null);

	async function loadData() {
		loading = true;
		loadError = '';
		const [caseResponse, documentResponse] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<DocumentRequest[]>('/documents/')
		]);
		if (caseResponse.error || documentResponse.error) {
			loadError = caseResponse.error ?? documentResponse.error ?? 'Unable to load adviser referrals.';
		} else {
			cases = caseResponse.data ?? [];
			documentRequests = documentResponse.data ?? [];
		}
		loading = false;
	}

	async function reviewDocument(submissionId: string, decision: 'accepted' | 'resubmission_required') {
		busyAction = submissionId;
		const result = await api.post(`/documents/submissions/${submissionId}/review`, {
			body: { decision, remarks: remarks[submissionId] ?? '' }
		});
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Document review failed', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Document reviewed', message: `The document was marked ${decision.replaceAll('_', ' ')}.` });
		await loadData();
	}

	async function reviewCase(studentCase: WorkflowCase, decision: 'verify' | 'return_for_correction') {
		busyAction = studentCase.id;
		const result = await api.post(`/cases/${studentCase.id}/adviser-review`, {
			body: { decision, remarks: remarks[studentCase.id] ?? '' }
		});
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Referral review failed', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Referral review recorded', message: decision === 'verify' ? 'You can now forward the case to Guidance.' : 'The student was notified to correct the referral documents.' });
		await loadData();
	}

	async function forwardCase(studentCase: WorkflowCase) {
		busyAction = studentCase.id;
		const result = await api.post(`/cases/${studentCase.id}/forward`);
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Unable to forward referral', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Referral forwarded', message: 'Guidance has been notified to review this case.' });
		await loadData();
	}

	async function requestDocument(studentCase: WorkflowCase) {
		const category = requestCategories[studentCase.id]?.trim();
		if (!category) {
			addToast({ type: 'error', title: 'Document type required', message: 'Enter the document the student needs to submit.' });
			return;
		}
		busyAction = `request-${studentCase.id}`;
		const result = await api.post(`/cases/${studentCase.id}/documents`, {
			body: { category, is_required: true, requires_guidance_review: true }
		});
		busyAction = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Unable to request document', message: result.error });
			return;
		}
		requestCategories[studentCase.id] = '';
		addToast({ type: 'success', title: 'Document requested', message: 'The student has been notified.' });
		await loadData();
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Adviser Referral Review"
		subtitle="Review attendance referrals and supporting documents before forwarding verified cases to Guidance."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading referrals…</p></Card>
	{:else if cases.length === 0}
		<Card title="No referrals assigned">
			<p class="text-sm text-body-muted">No attendance cases are currently assigned to your adviser account. Class/adviser assignments must be configured by the school administrator.</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each cases as studentCase (studentCase.id)}
				<Card title={`${studentCase.student_name} · ${studentCase.subject_name}`} subtitle={`${studentCase.class_name} · ${studentCase.absence_count} recorded absences`}>
					{#snippet headerActions()}
						<Badge variant={studentCase.status === 'returned_for_correction' ? 'warning' : studentCase.status === 'forwarded_guidance' || studentCase.status === 'endorsed' ? 'success' : 'info'} size="sm">
							{studentCase.status.replaceAll('_', ' ')}
						</Badge>
					{/snippet}

					<div class="space-y-4">
						{#if studentCase.adviser_remarks}
							<p class="rounded-lg bg-surface-secondary p-3 text-xs"><strong>Latest adviser remarks:</strong> {studentCase.adviser_remarks}</p>
						{/if}
						<label class="block text-xs font-medium">
							Review remarks
							<textarea bind:value={remarks[studentCase.id]} rows="2" class="mt-1 w-full rounded-xl border border-surface-border p-3" placeholder="Document what you verified or what needs correction."></textarea>
						</label>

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
										{#if ['adviser_review', 'resubmission_required'].includes(request.submission.status)}
											<div class="mt-3 space-y-2">
												<textarea bind:value={remarks[request.submission.id]} rows="2" class="w-full rounded-xl border border-surface-border p-3 text-xs" placeholder="Document-specific review remarks"></textarea>
												<div class="flex justify-end gap-2">
													<Button variant="outline" size="sm" loading={busyAction === request.submission.id} onclick={() => reviewDocument(request.submission!.id, 'resubmission_required')}>Request correction</Button>
													<Button size="sm" loading={busyAction === request.submission.id} onclick={() => reviewDocument(request.submission!.id, 'accepted')}>Accept adviser review</Button>
												</div>
											</div>
										{/if}
									{:else}
										<p class="mt-1 text-xs text-body-muted">Waiting for the student to submit this document.</p>
									{/if}
								</div>
							{:else}
								<p class="text-xs text-body-muted">No supporting documents have been requested.</p>
							{/each}
						</div>

						<div class="border-t border-surface-border pt-3">
							<label class="block text-xs font-medium">
								Request a supporting document
								<div class="mt-1 flex gap-2">
									<input bind:value={requestCategories[studentCase.id]} list="supporting-document-types" class="min-w-0 flex-1 rounded-xl border border-surface-border px-3 py-2" placeholder="e.g. Medical Certificate" />
									<Button variant="outline" size="sm" loading={busyAction === `request-${studentCase.id}`} onclick={() => requestDocument(studentCase)}>Request</Button>
								</div>
								<datalist id="supporting-document-types">
									<option value="Medical Certificate"></option>
									<option value="Parent/Guardian Explanation Letter"></option>
									<option value="Other Supporting Document"></option>
								</datalist>
							</label>
						</div>

						<div class="flex flex-wrap justify-end gap-2 border-t border-surface-border pt-3">
							{#if ['pending_adviser', 'under_adviser_review', 'document_received', 'escalated'].includes(studentCase.status)}
								<Button variant="outline" size="sm" loading={busyAction === studentCase.id} onclick={() => reviewCase(studentCase, 'return_for_correction')}>Return for correction</Button>
								<Button size="sm" loading={busyAction === studentCase.id} onclick={() => reviewCase(studentCase, 'verify')}>Verify referral</Button>
							{/if}
							{#if studentCase.status === 'verified'}
								<Button size="sm" loading={busyAction === studentCase.id} onclick={() => forwardCase(studentCase)}>Forward to Guidance</Button>
							{/if}
						</div>
					</div>
				</Card>
			{/each}
		</div>
	{/if}
</div>
