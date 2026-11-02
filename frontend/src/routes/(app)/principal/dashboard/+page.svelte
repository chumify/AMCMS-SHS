<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import type { PrincipalEscalation } from '$types/workflow';

	let escalations = $state<PrincipalEscalation[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let pendingDecisions = $derived(escalations.filter((item) => item.status !== 'reviewed').length);
	let reviewedDecisions = $derived(escalations.filter((item) => item.status === 'reviewed').length);

	async function loadData() {
		loading = true;
		loadError = '';
		const result = await api.get<PrincipalEscalation[]>('/escalations/');
		if (result.error) {
			loadError = result.error;
		} else {
			escalations = result.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<div class="rounded-3xl bg-deep-forest p-6 text-cream shadow-card md:p-8">
		<span class="rounded-full bg-error/30 px-2.5 py-1 text-xs font-semibold uppercase tracking-wider text-sand">Office of the Principal</span>
		<h1 class="mt-2 font-heading text-2xl font-extrabold text-white md:text-3xl">Senior High School Overview</h1>
		<p class="mt-1 text-xs text-cream/70 md:text-sm">Welcome, {$user?.honorific ? `${$user.honorific} ` : ''}{$user?.first_name}. Review verified system-generated attendance escalations.</p>
		<div class="mt-4 flex flex-wrap gap-2">
			<a href="/principal/interventions" class="btn btn-primary text-xs"><AppIcon name="folder" size={18} /> Escalation decisions</a>
			<a href="/principal/reports" class="btn btn-outline text-xs"><AppIcon name="report" size={18} /> Reports</a>
		</div>
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadData}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-2 gap-4 lg:grid-cols-3">
		<StatCard title="Escalation records" value={loading ? '—' : escalations.length} subtitle="Third same-subject absence" variant="primary" />
		<StatCard title="Awaiting decision" value={loading ? '—' : pendingDecisions} subtitle="Principal review required" variant="warning" />
		<StatCard title="Decision recorded" value={loading ? '—' : reviewedDecisions} subtitle="Audited outcomes" variant="success" />
	</div>

	<Card title="Recent escalations" subtitle="An escalation is shown separately from the Adviser → Guidance case-review sequence.">
		{#if loading}
			<p class="text-sm text-body-muted">Loading escalation records…</p>
		{:else if escalations.length === 0}
			<p class="text-sm text-body-muted">No third-absence escalations have been generated.</p>
		{:else}
			<div class="space-y-3">
				{#each escalations.slice(0, 6) as escalation (escalation.id)}
					<div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-border p-3">
						<div>
							<p class="font-semibold">{escalation.student_name} · {escalation.subject}</p>
							<p class="text-xs text-body-muted">{escalation.absence_count} recorded absences · {new Date(escalation.triggered_at).toLocaleString()}</p>
						</div>
						<Badge variant={escalation.status === 'reviewed' ? 'success' : 'warning'} size="sm">{escalation.status}</Badge>
					</div>
				{/each}
			</div>
		{/if}
		{#snippet footer()}
			<a href="/principal/monitoring" class="text-xs font-semibold text-primary hover:underline">View all escalations</a>
		{/snippet}
	</Card>
</div>
