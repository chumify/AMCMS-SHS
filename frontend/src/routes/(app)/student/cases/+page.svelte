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

	async function loadData() {
		loading = true;
		loadError = '';
		const [caseResponse, documentResponse] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<DocumentRequest[]>('/documents/')
		]);
		if (caseResponse.error || documentResponse.error) {
			loadError = caseResponse.error ?? documentResponse.error ?? 'Unable to load case information.';
		} else {
			cases = caseResponse.data ?? [];
			documentRequests = documentResponse.data ?? [];
		}
		loading = false;
	}

	async function uploadDocument(request: DocumentRequest) {
		const file = selectedFiles[request.id];
		if (!file) {
			addToast({ type: 'error', title: 'Choose a file', message: 'Select a PDF, JPG, or PNG document first.' });
			return;
		}
		const formData = new FormData();
		formData.append('file', file);
		uploadingId = request.id;
		const result = await api.post(`/documents/${request.id}/submissions`, { body: formData });
		uploadingId = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Upload failed', message: result.error });
			return;
		}
		selectedFiles[request.id] = undefined;
		addToast({ type: 'success', title: 'Document submitted', message: 'Your document is now in the Adviser review queue.' });
		await loadData();
	}

	onMount(loadData);
</script>

<div class="space-y-6">
	<PageHeader
		title="My Attendance Cases"
		subtitle="Review your attendance referrals, requested documents, and case progress."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading your attendance cases…</p></Card>
	{:else if cases.length === 0}
		<Card title="No active attendance cases">
			<p class="text-sm text-body-muted">There are no attendance referrals linked to your account.</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each cases as studentCase (studentCase.id)}
				<Card title={`${studentCase.subject_name} · ${studentCase.class_name}`} subtitle={`${studentCase.absence_count} recorded absences · ${studentCase.academic_year}`}>
					{#snippet headerActions()}
						<Badge variant={studentCase.status === 'returned_for_correction' ? 'warning' : studentCase.status === 'closed' || studentCase.status === 'endorsed' ? 'success' : 'info'} size="sm">
							{studentCase.status.replaceAll('_', ' ')}
						</Badge>
					{/snippet}

					<div class="space-y-3">
						<p class="text-xs text-body-muted">
							Your Class Adviser reviews the referral first. If it is forwarded, Guidance will review it next.
						</p>
						{#if studentCase.adviser_remarks}
							<p class="rounded-lg bg-surface-secondary p-3 text-xs"><strong>Adviser:</strong> {studentCase.adviser_remarks}</p>
						{/if}
						{#if studentCase.guidance_remarks}
							<p class="rounded-lg bg-surface-secondary p-3 text-xs"><strong>Guidance:</strong> {studentCase.guidance_remarks}</p>
						{/if}

						{#if studentCase.interventions.length}
							<div class="space-y-2">
								<h3 class="text-sm font-semibold text-deep-forest">Documented interventions</h3>
								{#each studentCase.interventions as intervention (intervention.id)}
									<div class="rounded-lg border border-surface-border p-3 text-xs">
										<p class="font-semibold">Configured Level {intervention.level}</p>
										<p class="mt-1">{intervention.activity}</p>
										{#if intervention.outcome}<p class="mt-1 text-body-muted">Outcome: {intervention.outcome}</p>{/if}
									</div>
								{/each}
							</div>
						{/if}

						{#if documentRequests.some((request) => request.case_id === studentCase.id)}
							<div class="space-y-3 border-t border-surface-border pt-3">
								<h3 class="text-sm font-semibold text-deep-forest">Requested documents</h3>
								{#each documentRequests.filter((request) => request.case_id === studentCase.id) as request (request.id)}
									<div class="rounded-xl border border-surface-border p-3">
										<div class="flex flex-wrap items-center justify-between gap-2">
											<div>
												<p class="text-sm font-semibold">{request.category}{request.is_required ? ' · Required' : ''}</p>
												<p class="text-xs text-body-muted">
													{request.submission ? `Version ${request.submission.version} · ${request.submission.status.replaceAll('_', ' ')}` : 'No document submitted yet'}
													{#if request.due_date} · Due {request.due_date}{/if}
												</p>
											</div>
											{#if request.submission}
												<Button variant="outline" size="sm" onclick={async () => {
													const downloaded = await api.download(`/documents/submissions/${request.submission!.id}/download`);
													if (downloaded.data) {
														const url = URL.createObjectURL(downloaded.data);
														const anchor = document.createElement('a');
														anchor.href = url;
														anchor.download = request.submission!.original_filename;
														anchor.click();
														URL.revokeObjectURL(url);
													} else {
														addToast({ type: 'error', title: 'Download failed', message: downloaded.error ?? 'Unable to download document.' });
													}
												}}>Download submitted file</Button>
											{/if}
										</div>

										{#if !request.submission || ['resubmission_required', 'rejected'].includes(request.submission.status)}
											<div class="mt-3 flex flex-wrap items-end gap-3">
												<label class="block flex-1 text-xs font-medium">
													<span class="mb-1 block">PDF, JPG, or PNG (maximum 10 MB)</span>
													<input
														type="file"
														accept=".pdf,.jpg,.jpeg,.png"
														onchange={(event) => {
															selectedFiles[request.id] = event.currentTarget.files?.[0];
														}}
														class="block w-full text-xs"
													/>
												</label>
												<Button
													size="sm"
													loading={uploadingId === request.id}
													disabled={!selectedFiles[request.id]}
													onclick={() => uploadDocument(request)}
												>Submit document</Button>
											</div>
										{/if}
									</div>
								{/each}
							</div>
						{:else}
							<p class="border-t border-surface-border pt-3 text-xs text-body-muted">No documents have been requested for this case.</p>
						{/if}
					</div>
				</Card>
			{/each}
		</div>
	{/if}
</div>
