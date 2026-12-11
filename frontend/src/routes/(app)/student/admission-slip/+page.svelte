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

	let cases = $state<WorkflowCase[]>([]);
	let slips = $state<AdmissionSlip[]>([]);
	let eligibility = $state<Record<string, Eligibility>>({});
	let loading = $state(true);
	let loadError = $state('');

	async function loadSlips() {
		loading = true;
		loadError = '';
		const [caseRes, slipRes] = await Promise.all([
			api.get<WorkflowCase[]>('/cases/'),
			api.get<AdmissionSlip[]>('/admission-slips/')
		]);
		if (caseRes.error || slipRes.error) {
			loadError = caseRes.error ?? slipRes.error ?? 'Unable to load Admission Slip status.';
			loading = false;
			return;
		}
		cases = caseRes.data ?? [];
		slips = slipRes.data ?? [];
		const checks = await Promise.all(
			cases.map(async (c) => {
				const res = await api.get<Eligibility>(`/admission-slips/eligibility/${c.id}`);
				return res.data ? ([c.id, res.data] as const) : null;
			})
		);
		eligibility = Object.fromEntries(checks.filter((x): x is NonNullable<typeof x> => x !== null));
		loading = false;
	}

	async function downloadSlip(slip: AdmissionSlip) {
		const res = await api.download(`/admission-slips/${slip.id}/download`);
		if (!res.data) {
			addToast({ type: 'error', title: 'Download failed', message: res.error ?? 'Unable to download Admission Slip.' });
			return;
		}
		const url = URL.createObjectURL(res.data);
		const a = document.createElement('a');
		a.href = url;
		a.download = `${slip.reference_number ?? 'admission-slip'}.pdf`;
		a.click();
		URL.revokeObjectURL(url);
	}

	onMount(() => {
		void loadSlips();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Admission Slip"
		subtitle="View Admission Slip eligibility and download your approved slip once Guidance completes processing."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadSlips}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadSlips}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Checking Admission Slip records…</p></Card>
	{:else if cases.length === 0 && slips.length === 0}
		<Card title="No Admission Slip required">
			<p class="text-sm text-body-muted">
				You currently have no attendance referral requiring an Admission Slip.
			</p>
		</Card>
	{:else}
		<div class="space-y-4">
			{#each cases as studentCase (studentCase.id)}
				{@const slip = slips.find((s) => s.case_id === studentCase.id)}
				{@const check = eligibility[studentCase.id]}
				<Card
					title={`${studentCase.subject_name} · ${studentCase.class_name}`}
					subtitle={`${studentCase.absence_count} recorded absences · Case ${studentCase.id.slice(0, 8)}`}
				>
					{#snippet headerActions()}
						{#if slip?.status === 'issued'}
							<Badge variant="success" size="sm">Issued</Badge>
						{:else if check?.eligible}
							<Badge variant="info" size="sm">Ready for Guidance Issuance</Badge>
						{:else}
							<Badge variant="warning" size="sm">Requirements Pending</Badge>
						{/if}
					{/snippet}

					{#if slip?.status === 'issued'}
						<div class="flex flex-col justify-between gap-3 rounded-2xl border border-success/30 bg-success-light/30 p-4 sm:flex-row sm:items-center">
							<div>
								<p class="text-sm font-bold text-deep-forest">Reference: {slip.reference_number}</p>
								<p class="text-xs text-body-muted">
									Issued by Guidance Personnel on {slip.issued_at ? new Date(slip.issued_at).toLocaleString() : '—'}
								</p>
							</div>
							<Button variant="primary" size="sm" onclick={() => downloadSlip(slip)}>
								Download Approved Slip (PDF)
							</Button>
						</div>
					{:else if check?.eligible}
						<div class="rounded-2xl border border-info/30 bg-info-light/30 p-4 text-xs text-deep-forest">
							All required documents and interventions are complete. Guidance Personnel can now issue your Admission Slip.
						</div>
					{:else}
						<div class="space-y-2 rounded-2xl border border-warning/30 bg-warning-light/30 p-4 text-xs">
							<p class="font-semibold text-deep-forest">Remaining requirements before Admission Slip issuance:</p>
							<ul class="list-disc pl-5 space-y-1 text-body-muted">
								{#each check?.requirements ?? ['Pending Adviser and Guidance verification.'] as req}
									<li>{req}</li>
								{/each}
							</ul>
							<div class="pt-2">
								<a href="/student/documents" class="text-xs font-semibold text-primary hover:underline">
									Go to Submit Documents →
								</a>
							</div>
						</div>
					{/if}
				</Card>
			{/each}
		</div>
	{/if}
</div>
