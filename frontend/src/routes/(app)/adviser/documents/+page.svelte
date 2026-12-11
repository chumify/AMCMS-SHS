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
			loadError = caseRes.error ?? docRes.error ?? 'Unable to load submitted documents.';
		} else {
			cases = caseRes.data ?? [];
			documentRequests = docRes.data ?? [];
		}
		loading = false;
	}

	async function downloadFile(submissionId: string, filename: string) {
		const res = await api.download(`/documents/submissions/${submissionId}/download`);
		if (!res.data) {
			addToast({ type: 'error', title: 'Download failed', message: res.error ?? 'Unable to open file.' });
			return;
		}
		const url = URL.createObjectURL(res.data);
		const a = document.createElement('a');
		a.href = url;
		a.download = filename;
		a.click();
		URL.revokeObjectURL(url);
	}

	async function reviewSubmission(submissionId: string, decision: 'accepted' | 'resubmission_required') {
		if (decision === 'resubmission_required' && !(remarks[submissionId] ?? '').trim()) {
			addToast({ type: 'error', title: 'Remarks required', message: 'Provide a reason when rejecting or requesting resubmission.' });
			return;
		}
		busyId = submissionId;
		const res = await api.post(`/documents/submissions/${submissionId}/review`, {
			body: { decision, remarks: remarks[submissionId] ?? '' }
		});
		busyId = null;
		if (res.error) {
			addToast({ type: 'error', title: 'Review failed', message: res.error });
			return;
		}
		addToast({
			type: 'success',
			title: 'Adviser decision saved',
			message: decision === 'accepted' ? 'Document accepted and forwarded for Guidance verification.' : 'Student notified to resubmit the document.'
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
		title="Document Review"
		subtitle="First-stage Class Adviser verification of submitted excuse letters and medical certificates."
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
		<Card><p class="text-sm text-body-muted">Loading submitted documents…</p></Card>
	{:else if documentRequests.length === 0}
		<Card title="No document requests found">
			<p class="text-sm text-body-muted">Documents requested under your advisory cases will appear here for review.</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each documentRequests as request (request.id)}
				{@const relatedCase = caseFor(request.case_id)}
				<Card
					title={`${relatedCase?.student_name ?? 'Student'} · ${request.category}`}
					subtitle={relatedCase ? `${relatedCase.subject_name} · ${relatedCase.class_name}` : 'Advisory Case Document'}
				>
					{#snippet headerActions()}
						<Badge
							variant={request.submission?.status === 'accepted' ? 'success' : request.submission?.status === 'guidance_review' ? 'info' : 'warning'}
							size="sm"
						>
							{request.submission ? request.submission.status.replaceAll('_', ' ') : 'Awaiting Student Upload'}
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

							{#if request.submission.status === 'adviser_review' || request.submission.status === 'resubmission_required'}
								<div class="space-y-2 pt-2">
									<label for={`adv-rem-${request.submission.id}`} class="block font-semibold text-deep-forest">
										Adviser Review Remarks (required if rejecting/returning)
									</label>
									<input
										id={`adv-rem-${request.submission.id}`}
										type="text"
										bind:value={remarks[request.submission.id]}
										placeholder="Enter verification notes or rejection reason..."
										class="w-full rounded-xl border border-surface-border px-3 py-2 text-xs"
									/>
									<div class="flex flex-wrap gap-2">
										<Button
											size="sm"
											variant="primary"
											loading={busyId === request.submission.id}
											onclick={() => reviewSubmission(request.submission!.id, 'accepted')}
										>
											Accept &amp; Forward to Guidance
										</Button>
										<Button
											size="sm"
											variant="outline"
											loading={busyId === request.submission.id}
											onclick={() => reviewSubmission(request.submission!.id, 'resubmission_required')}
										>
											Reject / Request Resubmission
										</Button>
									</div>
								</div>
							{/if}
						</div>
					{:else}
						<p class="text-xs text-body-muted">The student has not uploaded this document yet.</p>
					{/if}
				</Card>
			{/each}
		</div>
	{/if}
</div>
