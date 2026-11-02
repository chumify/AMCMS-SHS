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
	let eligibleCases = $state<WorkflowCase[]>([]);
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
			loadError = slipResponse.error ?? caseResponse.error ?? 'Unable to load Admission Slip records.';
			loading = false;
			return;
		}
		slips = slipResponse.data ?? [];
		eligibleCases = caseResponse.data ?? [];
		const checks = await Promise.all(
			eligibleCases.map(async (studentCase) => {
				const result = await api.get<Eligibility>(`/admission-slips/eligibility/${studentCase.id}`);
				return result.data ? [studentCase.id, result.data] as const : null;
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
		addToast({ type: 'success', title: 'Admission Slip issued', message: `Reference ${result.data?.reference_number ?? ''} was created and the student notified.` });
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
		title="Admission Slip Processing"
		subtitle="Issue and retrieve official slips only after the required adviser, Guidance, intervention, and document reviews are complete."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading slip queue…</p></Card>
	{:else}
		<Card title="Issued Admission Slips">
			{#if slips.length === 0}
				<p class="text-sm text-body-muted">No slips have been issued.</p>
			{:else}
				<div class="space-y-3">
					{#each slips as slip (slip.id)}
						<div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-border p-3">
							<div>
								<p class="font-semibold">{slip.student_name}</p>
								<p class="text-xs text-body-muted">{slip.reference_number} · {slip.issued_at ? new Date(slip.issued_at).toLocaleString() : ''}</p>
							</div>
							<div class="flex items-center gap-2">
								<Badge variant={slip.eligibility_requirements.length ? 'warning' : 'success'} size="sm">{slip.status}</Badge>
								<Button size="sm" variant="outline" onclick={() => downloadSlip(slip)}>Download PDF</Button>
							</div>
						</div>
					{/each}
				</div>
			{/if}
		</Card>

		<Card title="Guidance-Endorsed Cases" subtitle="Issuance is blocked until every server-side eligibility requirement is satisfied.">
			{#if eligibleCases.length === 0}
				<p class="text-sm text-body-muted">No cases have been endorsed by Guidance.</p>
			{:else}
				<div class="space-y-4">
					{#each eligibleCases as studentCase (studentCase.id)}
						{@const check = eligibility[studentCase.id]}
						<div class="space-y-3 rounded-xl border border-surface-border p-4">
							<div class="flex flex-wrap items-start justify-between gap-2">
								<div>
									<h3 class="font-semibold">{studentCase.student_name} · {studentCase.subject_name}</h3>
									<p class="text-xs text-body-muted">{studentCase.class_name} · {studentCase.absence_count} recorded absences</p>
								</div>
								<Badge variant={check?.eligible ? 'success' : 'warning'} size="sm">
									{check ? (check.eligible ? 'Eligible' : 'Requirements incomplete') : 'Checking eligibility'}
								</Badge>
							</div>
							{#if check && !check.eligible}
								<ul class="list-disc space-y-1 pl-5 text-xs text-body-muted">
									{#each check.requirements as requirement}
										<li>{requirement}</li>
									{/each}
								</ul>
							{/if}
							<div class="flex justify-end">
								<Button
									size="sm"
									disabled={!check?.eligible || slips.some((slip) => slip.case_id === studentCase.id && slip.status === 'issued')}
									loading={busyCase === studentCase.id}
									onclick={() => issueSlip(studentCase)}
								>Issue Admission Slip</Button>
							</div>
						</div>
					{/each}
				</div>
			{/if}
		</Card>
	{/if}
</div>
