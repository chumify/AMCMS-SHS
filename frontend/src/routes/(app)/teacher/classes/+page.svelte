<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';

	interface TeachingClass {
		class_name: string;
		subject_name: string;
		academic_year: string;
		grading_period: string;
		total_enrolled: number;
	}

	let classes = $state<TeachingClass[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	async function loadClasses() {
		loading = true;
		loadError = '';
		const result = await api.get<TeachingClass[]>('/attendance/classes');
		if (result.error) {
			loadError = result.error;
		} else {
			classes = result.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadClasses();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Assigned Classes & Subjects"
		subtitle="Teaching assignments configured for your account."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadClasses}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading teaching assignments…</p></Card>
	{:else if classes.length === 0}
		<Card title="No teaching assignments">
			<p class="text-sm text-body-muted">Ask the school administrator to assign your account to classes and subjects.</p>
		</Card>
	{:else}
		<div class="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
			{#each classes as teachingClass (`${teachingClass.class_name}-${teachingClass.subject_name}-${teachingClass.academic_year}-${teachingClass.grading_period}`)}
				<Card hover>
					<div class="space-y-3">
						<div class="flex items-start justify-between gap-2">
							<span class="rounded-md bg-primary-100 px-2 py-0.5 text-xs font-semibold text-primary">Assigned</span>
							<span class="text-xs text-body-muted">{teachingClass.total_enrolled} enrolled</span>
						</div>
						<div>
							<h3 class="font-heading text-base font-bold text-deep-forest">{teachingClass.subject_name}</h3>
							<p class="mt-0.5 text-xs font-semibold text-primary">{teachingClass.class_name}</p>
						</div>
						<p class="border-t border-surface-border pt-2 text-xs text-body-muted">
							{teachingClass.academic_year} · {teachingClass.grading_period}
						</p>
						<div class="flex gap-2 pt-2">
							<a href="/teacher/attendance" class="btn btn-primary btn-sm flex-1 text-center">Start QR Scan</a>
							<a href="/teacher/attendance/records" class="btn btn-outline btn-sm flex-1 text-center">Records</a>
						</div>
					</div>
				</Card>
			{/each}
		</div>
	{/if}
</div>
