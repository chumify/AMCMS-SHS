<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';
	import type { WorkflowCase } from '$types/workflow';

	interface AdmissionSlip {
		id: string;
		status: string;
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

	let readyCount = $derived(cases.filter((studentCase) => eligibility[studentCase.id]?.eligible).length);

	async function loadDashboard() {
		loading = true;
		loadError = '';
		const [slipResponse, caseResponse] = await Promise.all([
			api.get<AdmissionSlip[]>('/admission-slips/'),
			api.get<WorkflowCase[]>('/cases/')
		]);
		if (slipResponse.error || caseResponse.error) {
			loadError = slipResponse.error ?? caseResponse.error ?? 'Unable to load registrar dashboard data.';
			loading = false;
			return;
		}
		slips = slipResponse.data ?? [];
		cases = caseResponse.data ?? [];
		const checks = await Promise.all(
			cases.map(async (studentCase) => {
				const result = await api.get<Eligibility>(`/admission-slips/eligibility/${studentCase.id}`);
				return { id: studentCase.id, data: result.data, error: result.error };
			})
		);
		const failedCheck = checks.find((item) => item.error);
		if (failedCheck) {
			loadError = failedCheck.error ?? 'Unable to check Admission Slip eligibility.';
		}
		eligibility = Object.fromEntries(
			checks.flatMap((item) => item.data ? [[item.id, item.data] as const] : [])
		);
		loading = false;
	}

	onMount(() => {
		void loadDashboard();
	});
</script>

<div class="space-y-6">
	<div class="rounded-3xl bg-deep-forest text-cream p-6 md:p-8 shadow-card flex flex-col md:flex-row md:items-center md:justify-between gap-4">
		<div>
			<span class="text-xs font-semibold px-2.5 py-1 rounded-full bg-warning/30 text-sand uppercase tracking-wider">
				Office of the Registrar • Senior High School
			</span>
			<h1 class="font-heading text-2xl md:text-3xl font-extrabold text-white mt-2">
				Registrar Portal: {$user?.first_name}
			</h1>
			<p class="text-xs md:text-sm text-cream/70 mt-1">
				Student records management, admission slips, and DepEd attendance reporting (SF2)
			</p>
		</div>

		<div>
			<a href="/registrar/admission-slips" class="btn btn-primary text-xs">
				<span><AppIcon name="ticket" size={18} /></span> Process Admission Slips
			</a>
		</div>
	</div>

	<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
		<StatCard title="Cases for review" value={loading ? '—' : cases.length} subtitle="Returned by case workflow" variant="primary" />
		<StatCard title="Eligible cases" value={loading ? '—' : readyCount} subtitle="Admission Slip requirements met" variant="success" />
		<StatCard title="Issued slips" value={loading ? '—' : slips.filter((slip) => slip.status === 'issued').length} subtitle="Returned by Admission Slip records" variant="warning" />
		<StatCard title="Eligibility blockers" value={loading ? '—' : Object.values(eligibility).filter((item) => !item.eligible).length} subtitle="Cases needing requirements" variant="default" />
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadDashboard}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
		<div class="lg:col-span-2 space-y-4">
			<Card title="Admission Slip eligibility" subtitle="Cases require completed Adviser, Guidance, intervention, and document reviews.">
				{#snippet headerActions()}
					<a href="/registrar/admission-slips" class="text-xs font-semibold text-primary hover:underline">
						Open Queue →
					</a>
				{/snippet}

				{#if loading}
					<p class="text-sm text-body-muted">Loading case eligibility…</p>
				{:else if cases.length === 0}
					<p class="text-sm text-body-muted">No cases are currently in the Registrar review queue.</p>
				{:else}
					<div class="space-y-3">
						{#each cases.slice(0, 5) as studentCase (studentCase.id)}
							<div class="flex flex-col justify-between gap-3 rounded-2xl border border-surface-border bg-surface-secondary/70 p-4 sm:flex-row sm:items-center">
								<div>
									<div class="flex items-center gap-2">
										<h4 class="font-heading text-sm font-bold text-deep-forest">{studentCase.student_name}</h4>
										<Badge variant={eligibility[studentCase.id]?.eligible ? 'success' : 'warning'} size="sm">
											{eligibility[studentCase.id]?.eligible ? 'Eligible' : 'Requirements pending'}
										</Badge>
									</div>
									<p class="mt-0.5 text-xs text-body-muted">{studentCase.class_name} · {studentCase.subject_name}</p>
									{#if eligibility[studentCase.id] && !eligibility[studentCase.id].eligible}
										<p class="mt-1 text-xs text-body-muted">{eligibility[studentCase.id].requirements.join(' ')}</p>
									{/if}
								</div>
								<a href="/registrar/admission-slips" class="btn btn-primary btn-sm">Review eligibility</a>
							</div>
						{/each}
					</div>
				{/if}
			</Card>
		</div>

		<Card title="Quick Registrar Actions" subtitle="Standard DepEd forms">
			<div class="space-y-2">
				<a href="/registrar/reports" class="btn btn-outline btn-sm w-full justify-start gap-2">
					<span><AppIcon name="document" size={18} /></span> Generate DepEd School Form 2 (SF2)
				</a>
				<a href="/registrar/students" class="btn btn-outline btn-sm w-full justify-start gap-2">
					<span><AppIcon name="student" size={18} /></span> Student Directory & Enrollment
				</a>
				<a href="/registrar/attendance" class="btn btn-outline btn-sm w-full justify-start gap-2">
					<span><AppIcon name="clipboard" size={18} /></span> Cross-Section Attendance Logs
				</a>
			</div>
		</Card>
	</div>
</div>
