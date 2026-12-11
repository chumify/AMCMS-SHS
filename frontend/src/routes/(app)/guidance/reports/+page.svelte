<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface InterventionReport {
		summary: {
			total_cases: number;
			pending_adviser: number;
			under_guidance: number;
			endorsed: number;
			slip_issued: number;
			escalated: number;
			total_interventions: number;
			resolved_rate: number;
		};
		by_level: Array<{ level: number; count: number }>;
	}

	let report = $state<InterventionReport | null>(null);
	let slipCount = $state(0);
	let loading = $state(true);
	let loadError = $state('');

	async function loadReport() {
		loading = true;
		loadError = '';
		const [repRes, slipRes] = await Promise.all([
			api.get<InterventionReport>('/reports/interventions'),
			api.get<Array<{ id: string }>>('/admission-slips/')
		]);
		if (repRes.error) {
			loadError = repRes.error;
		} else {
			report = repRes.data;
			slipCount = slipRes.data?.length ?? 0;
		}
		loading = false;
	}

	async function exportCsv() {
		const res = await api.download('/reports/interventions/export');
		if (!res.data) {
			addToast({ type: 'error', title: 'Export failed', message: res.error ?? 'Could not export intervention report.' });
			return;
		}
		const url = URL.createObjectURL(res.data);
		const a = document.createElement('a');
		a.href = url;
		a.download = 'guidance-intervention-report.csv';
		a.click();
		URL.revokeObjectURL(url);
	}

	onMount(() => {
		void loadReport();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Guidance Case & Intervention Reports"
		subtitle="Summary of case referrals, intervention levels, and Admission Slip issuances."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadReport}>Refresh</Button>
			<Button variant="primary" size="sm" onclick={exportCsv}>Export CSV</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
		<StatCard title="Total Cases" value={loading ? '—' : report?.summary.total_cases ?? 0} variant="primary" />
		<StatCard title="Under Guidance" value={loading ? '—' : report?.summary.under_guidance ?? 0} variant="warning" />
		<StatCard title="Interventions Logged" value={loading ? '—' : report?.summary.total_interventions ?? 0} variant="sand" />
		<StatCard title="Admission Slips Issued" value={loading ? '—' : slipCount} variant="success" />
	</div>

	<Card title="Interventions by Configured Level">
		{#if loading}
			<p class="text-sm text-body-muted">Loading intervention breakdown…</p>
		{:else if !report?.by_level.length}
			<p class="text-sm text-body-muted">No interventions recorded yet.</p>
		{:else}
			<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
				{#each report.by_level as lvl}
					<div class="rounded-2xl border border-surface-border bg-surface-secondary/60 p-4">
						<p class="text-xs font-semibold uppercase tracking-wider text-body-muted">Level {lvl.level}</p>
						<p class="mt-2 font-heading text-2xl font-bold text-deep-forest">{lvl.count}</p>
						<p class="text-xs text-body-muted">Documented activities</p>
					</div>
				{/each}
			</div>
		{/if}
	</Card>
</div>
