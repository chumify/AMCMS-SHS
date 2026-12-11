<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import api from '$lib/services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface AdmissionSlip {
		id: string;
		case_id: string;
		student_id: string;
		student_name: string;
		reference_number: string | null;
		status: string;
		issued_at: string | null;
		eligibility_requirements: string[];
	}

	interface Eligibility {
		case_id: string;
		eligible: boolean;
		requirements: string[];
	}

	let slips = $state<AdmissionSlip[]>([]);
	let cases = $state<WorkflowCase[]>([]);
	let eligibility = $state<Record<string, Eligibility>>({});
	let loading = $state(true);
	let loadError = $state('');
	let busyCase = $state<string | null>(null);

	async function loadData() {
		loading = true;
		loadError = '';
		const [slipResponse, caseResponse] = await Promise.all([
			api.get<AdmissionSlip[]>('/admission-slips/'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (slipResponse.error || caseResponse.error) {
			loadError = slipResponse.error ?? caseResponse.error ?? 'Unable to load Admission Slip queue.';
			loading = false;
			return;
		}
		slips = slipResponse.data ?? [];
		cases = caseResponse.data ?? [];
		const checks = await Promise.all(
			cases.map(async (studentCase) => {
				const result = await api.get<Eligibility>(`/admission-slips/eligibility/${studentCase.id}`);
				return result.data ? ([studentCase.id, result.data] as const) : null;
			})
		);
		eligibility = Object.fromEntries(checks.filter((item): item is NonNullable<typeof item> => item !== null));
		loading = false;
	}

	async function issueSlip(studentCase: WorkflowCase) {
		busyCase = studentCase.id;
		const result = await api.post<AdmissionSlip>('/admission-slips/', { body: { case_id: studentCase.id } });
		busyCase = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Admission Slip not issued', message: result.error });
			return;
		}
		addToast({
			type: 'success',
			title: 'Admission Slip issued',
			message: `Reference ${result.data?.reference_number ?? ''} issued and student notified.`
		});
		await loadData();
	}

	async function downloadSlip(slip: AdmissionSlip) {
		const result = await api.download(`/admission-slips/${slip.id}/download`);
		if (!result.data) {
			addToast({ type: 'error', title: 'Download failed', message: result.error ?? 'Unable to download Admission Slip.' });
			return;
		}
		const url = URL.createObjectURL(result.data);
		const anchor = document.createElement('a');
		anchor.href = url;
		anchor.download = `${slip.reference_number ?? 'admission-slip'}.pdf`;
		anchor.click();
		URL.revokeObjectURL(url);
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Admission Slip Management"
		subtitle="Process and issue official Admission Slips only after all required documents are accepted and Guidance interventions are documented."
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
		<Card><p class="text-sm text-body-muted">Loading Admission Slip queue…</p></Card>
	{:else}
		<Card title="Case Admission Slip Eligibility">
			{#if cases.length === 0}
				<p class="text-sm text-body-muted">No Guidance-managed cases are currently queued for Admission Slip issuance.</p>
			{:else}
				<div class="space-y-4">
					{#each cases as studentCase (studentCase.id)}
						{@const check = eligibility[studentCase.id]}
						{@const issuedSlip = slips.find((s) => s.case_id === studentCase.id && s.status === 'issued')}
						<div class="rounded-2xl border border-surface-border p-4 space-y-3">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<div>
									<p class="font-semibold text-deep-forest">{studentCase.student_name} · {studentCase.subject_name}</p>
									<p class="text-xs text-body-muted">{studentCase.class_name} · {studentCase.absence_count} recorded absences</p>
								</div>
								<Badge variant={issuedSlip ? 'success' : check?.eligible ? 'info' : 'warning'} size="sm">
									{issuedSlip ? 'Issued' : check?.eligible ? 'Eligible for Issuance' : 'Requirements Incomplete'}
								</Badge>
							</div>

							{#if check?.requirements.length}
								<ul class="list-disc pl-5 text-xs text-body-muted space-y-1">
									{#each check.requirements as requirement}
										<li>{requirement}</li>
									{/each}
								</ul>
							{/if}

							<div class="flex justify-end gap-2">
								{#if issuedSlip}
									<Button size="sm" variant="outline" onclick={() => downloadSlip(issuedSlip)}>
										Download Slip PDF ({issuedSlip.reference_number})
									</Button>
								{:else}
									<Button
										size="sm"
										variant="primary"
										disabled={!check?.eligible}
										loading={busyCase === studentCase.id}
										onclick={() => issueSlip(studentCase)}
									>
										Process &amp; Issue Admission Slip
									</Button>
								{/if}
							</div>
						</div>
					{/each}
				</div>
			{/if}
		</Card>

		<Card title="Issued Admission Slips History">
			{#if slips.length === 0}
				<p class="text-sm text-body-muted">No Admission Slips have been issued yet.</p>
			{:else}
				<div class="space-y-3">
					{#each slips as slip (slip.id)}
						<div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-border p-3">
							<div>
								<p class="font-semibold text-deep-forest">{slip.student_name}</p>
								<p class="text-xs text-body-muted">{slip.reference_number} · {slip.issued_at ? new Date(slip.issued_at).toLocaleString() : ''}</p>
							</div>
							<div class="flex items-center gap-2">
								<Badge variant="success" size="sm">{slip.status}</Badge>
								<Button size="sm" variant="outline" onclick={() => downloadSlip(slip)}>Download PDF</Button>
							</div>
						</div>
					{/each}
				</div>
			{/if}
		</Card>
	{/if}
</div>
