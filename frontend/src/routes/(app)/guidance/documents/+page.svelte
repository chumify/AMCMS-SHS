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
	let loading = $state(true);
	let loadError = $state('');
	let busyId = $state<string | null>(null);

	async function loadDocuments() {
		loading = true;
		loadError = '';
		const [caseRes, docRes] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<DocumentRequest[]>('/documents/')
		]);
		if (caseRes.error || docRes.error) {
			loadError = caseRes.error ?? docRes.error ?? 'Unable to load Guidance document queue.';
		} else {
			cases = caseRes.data ?? [];
			documentRequests = docRes.data ?? [];
		}
		loading = false;
	}

	async function downloadFile(submissionId: string, filename: string) {
		const res = await api.download(`/documents/submissions/${submissionId}/download`);
		if (!res.data) {
			addToast({ type: 'error', title: 'Download failed', message: res.error ?? 'Unable to open document.' });
			return;
		}
		const url = URL.createObjectURL(res.data);
		const a = document.createElement('a');
		a.href = url;
		a.download = filename;
		a.click();
		URL.revokeObjectURL(url);
	}

	async function verifySubmission(submissionId: string, decision: 'accepted' | 'resubmission_required') {
		if (decision === 'resubmission_required' && !(remarks[submissionId] ?? '').trim()) {
			addToast({ type: 'error', title: 'Reason required', message: 'Record a clear reason when rejecting or requesting resubmission.' });
			return;
		}
		busyId = submissionId;
		const res = await api.post(`/documents/submissions/${submissionId}/review`, {
			body: { decision, remarks: remarks[submissionId] ?? '' }
		});
		busyId = null;
		if (res.error) {
			addToast({ type: 'error', title: 'Verification failed', message: res.error });
			return;
		}
		addToast({
			type: 'success',
			title: 'Guidance verification recorded',
			message: decision === 'accepted' ? 'Document accepted. Eligible cases can now receive an Admission Slip.' : 'Student notified to submit a corrected document.'
		});
		await loadDocuments();
	}

	function caseFor(caseId: string) {
		return cases.find((c) => c.id === caseId);
	}

	onMount(() => {
		void loadDocuments();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Document Verification"
		subtitle="Verify excuse letters and medical certificates forwarded by Class Advisers before issuing Admission Slips."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadDocuments}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading Guidance document queue…</p></Card>
	{:else if documentRequests.length === 0}
		<Card title="No documents awaiting Guidance verification">
			<p class="text-sm text-body-muted">Documents forwarded by Class Advisers for Guidance cases will appear here.</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each documentRequests as request (request.id)}
				{@const relatedCase = caseFor(request.case_id)}
				<Card
					title={`${relatedCase?.student_name ?? 'Student'} · ${request.category}`}
					subtitle={relatedCase ? `${relatedCase.subject_name} · ${relatedCase.class_name}` : 'Guidance Document Verification'}
				>
					{#snippet headerActions()}
						<Badge
							variant={request.submission?.status === 'accepted' ? 'success' : request.submission?.status === 'guidance_review' ? 'info' : 'warning'}
							size="sm"
						>
							{request.submission ? request.submission.status.replaceAll('_', ' ') : 'Pending Student Upload'}
						</Badge>
					{/snippet}

					{#if request.submission}
						<div class="space-y-3 text-xs">
							<div class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-surface-secondary/70 p-3">
								<div>
									<p class="font-semibold text-deep-forest">{request.submission.original_filename}</p>
									<p class="text-body-muted">Version {request.submission.version} · Uploaded {new Date(request.submission.uploaded_at).toLocaleString()}</p>
								</div>
								<Button variant="outline" size="sm" onclick={() => downloadFile(request.submission!.id, request.submission!.original_filename)}>
									View / Download File
								</Button>
							</div>

							{#if request.submission.reviews.length}
								<div class="space-y-1.5">
									{#each request.submission.reviews as rev}
										<div class="rounded-lg border border-surface-border bg-white p-2.5">
											<span class="font-semibold capitalize">{rev.stage}: {rev.decision.replaceAll('_', ' ')}</span>
											{#if rev.remarks}
												<span class="text-body-muted"> — {rev.remarks}</span>
											{/if}
										</div>
									{/each}
								</div>
							{/if}

							{#if request.submission.status === 'guidance_review'}
								<div class="space-y-2 pt-2">
									<label for={`gdn-rem-${request.submission.id}`} class="block font-semibold text-deep-forest">
										Guidance Verification Remarks (required if rejecting/returning)
									</label>
									<input
										id={`gdn-rem-${request.submission.id}`}
										type="text"
										bind:value={remarks[request.submission.id]}
										placeholder="Record verification remarks or reason for rejection..."
										class="w-full rounded-xl border border-surface-border px-3 py-2 text-xs"
									/>
									<div class="flex flex-wrap gap-2">
										<Button
											size="sm"
											variant="primary"
											loading={busyId === request.submission.id}
											onclick={() => verifySubmission(request.submission!.id, 'accepted')}
										>
											Accept Document
										</Button>
										<Button
											size="sm"
											variant="outline"
											loading={busyId === request.submission.id}
											onclick={() => verifySubmission(request.submission!.id, 'resubmission_required')}
										>
											Reject / Require Resubmission
										</Button>
									</div>
								</div>
							{:else if request.submission.status === 'adviser_review'}
								<p class="text-body-muted">Awaiting initial Class Adviser review before Guidance verification.</p>
							{/if}
						</div>
					{:else}
						<p class="text-xs text-body-muted">The student has not uploaded this requested document yet.</p>
					{/if}
				</Card>
			{/each}
		</div>
	{/if}
</div>
