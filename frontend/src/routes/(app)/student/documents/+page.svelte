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
	let selectedFiles = $state<Record<string, File | undefined>>({});
	let loading = $state(true);
	let loadError = $state('');
	let uploadingId = $state<string | null>(null);

	function statusBadge(status?: string): { variant: 'success' | 'warning' | 'error' | 'info' | 'neutral'; label: string } {
		switch (status) {
			case 'accepted':
				return { variant: 'success', label: 'Accepted' };
			case 'guidance_review':
				return { variant: 'info', label: 'Guidance Verification' };
			case 'adviser_review':
				return { variant: 'warning', label: 'Pending Adviser Review' };
			case 'resubmission_required':
				return { variant: 'error', label: 'Resubmission Required' };
			case 'rejected':
				return { variant: 'error', label: 'Rejected' };
			default:
				return { variant: 'warning', label: 'Pending Upload' };
		}
	}

	async function loadDocuments() {
		loading = true;
		loadError = '';
		const [caseRes, docRes] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<DocumentRequest[]>('/documents/')
		]);
		if (caseRes.error || docRes.error) {
			loadError = caseRes.error ?? docRes.error ?? 'Unable to load required documents.';
		} else {
			cases = caseRes.data ?? [];
			documentRequests = docRes.data ?? [];
		}
		loading = false;
	}

	async function uploadDocument(request: DocumentRequest) {
		const file = selectedFiles[request.id];
		if (!file) {
			addToast({ type: 'error', title: 'Select a file', message: 'Choose a PDF, JPG, or PNG file first.' });
			return;
		}
		const formData = new FormData();
		formData.append('file', file);
		uploadingId = request.id;
		const res = await api.post(`/documents/${request.id}/submissions`, { body: formData });
		uploadingId = null;
		if (res.error) {
			addToast({ type: 'error', title: 'Upload failed', message: res.error });
			return;
		}
		selectedFiles[request.id] = undefined;
		addToast({
			type: 'success',
			title: 'Document uploaded',
			message: 'Your document has been sent to your Class Adviser for initial review.'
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
		title="Submit Documents"
		subtitle="Upload excuse letters, medical certificates, and track adviser and Guidance review progress."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadDocuments}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadDocuments}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading document requirements…</p></Card>
	{:else if documentRequests.length === 0}
		<Card title="No pending document requirements">
			<p class="text-sm text-body-muted">
				You currently have no requested excuse letters or medical certificates. When your Class Adviser or Guidance requests a document for an attendance case, it will appear here.
			</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each documentRequests as request (request.id)}
				{@const relatedCase = caseFor(request.case_id)}
				{@const badge = statusBadge(request.submission?.status)}
				<Card
					title={request.category}
					subtitle={relatedCase ? `${relatedCase.subject_name} · ${relatedCase.class_name}` : 'Attendance Referral Requirement'}
				>
					{#snippet headerActions()}
						<Badge variant={badge.variant} size="sm">{badge.label}</Badge>
					{/snippet}

					<div class="space-y-4 text-xs">
						<div class="flex flex-wrap gap-4 text-body-muted">
							<span>Requirement: <strong class="text-deep-forest">{request.is_required ? 'Required' : 'Optional'}</strong></span>
							{#if request.due_date}
								<span>Due Date: <strong class="text-deep-forest">{new Date(request.due_date).toLocaleDateString()}</strong></span>
							{/if}
							{#if request.submission}
								<span>Latest File: <strong class="text-deep-forest">{request.submission.original_filename}</strong> (v{request.submission.version})</span>
							{/if}
						</div>

						{#if request.submission?.reviews.length}
							<div class="space-y-2">
								<p class="font-semibold text-deep-forest">Review History</p>
								{#each request.submission.reviews as review}
									<div class="rounded-xl border border-surface-border bg-surface-secondary/60 p-3">
										<p class="font-semibold capitalize text-deep-forest">
											{review.stage} Review · {review.decision.replaceAll('_', ' ')}
										</p>
										{#if review.remarks}
											<p class="mt-1 text-body-muted">{review.remarks}</p>
										{/if}
										<p class="mt-1 text-[10px] text-body-muted">{new Date(review.reviewed_at).toLocaleString()}</p>
									</div>
								{/each}
							</div>
						{/if}

						{#if !request.submission || request.submission.status === 'resubmission_required' || request.submission.status === 'rejected'}
							<div class="flex flex-col gap-3 rounded-2xl border border-surface-border bg-cream/60 p-4 sm:flex-row sm:items-center">
								<div class="flex-1">
									<label for={`doc-${request.id}`} class="block text-xs font-semibold text-deep-forest mb-1">
										Upload PDF, JPG, or PNG (Max 10 MB)
									</label>
									<input
										id={`doc-${request.id}`}
										type="file"
										accept=".pdf,.jpg,.jpeg,.png"
										onchange={(e) => {
											const input = e.currentTarget as HTMLInputElement;
											selectedFiles[request.id] = input.files?.[0];
										}}
										class="block w-full text-xs text-body-muted file:mr-3 file:rounded-lg file:border-0 file:bg-primary-100 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-primary-700 hover:file:bg-primary-200"
									/>
								</div>
								<Button
									size="sm"
									variant="primary"
									loading={uploadingId === request.id}
									onclick={() => uploadDocument(request)}
								>
									{request.submission ? 'Resubmit Document' : 'Upload Document'}
								</Button>
							</div>
						{/if}
					</div>
				</Card>
			{/each}
		</div>
	{/if}
</div>
