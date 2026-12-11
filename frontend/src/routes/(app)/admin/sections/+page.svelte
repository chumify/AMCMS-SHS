<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface SectionRow {
		id: string;
		name: string;
		grade_level: string;
		strand: string | null;
		section: string;
		adviser_name: string | null;
		enrolled_students: number;
	}

	interface AdviserAssignment {
		id: string;
		class_section_id: string;
		class_name: string;
		adviser_id: string;
		adviser_name: string;
	}

	interface AdviserOption {
		id: string;
		name: string;
		account_id: string;
	}

	let sections = $state<SectionRow[]>([]);
	let advisers = $state<AdviserOption[]>([]);
	let assignments = $state<AdviserAssignment[]>([]);
	let gradeLevel = $state('12');
	let strand = $state('STEM');
	let sectionName = $state('');
	let selectedClassId = $state('');
	let selectedAdviserId = $state('');
	let loading = $state(true);
	let savingSection = $state(false);
	let savingAssignment = $state(false);

	async function loadData() {
		loading = true;
		const [secRes, advRes] = await Promise.all([
			api.get<SectionRow[]>('/academics/sections'),
			api.get<{ advisers: AdviserOption[]; assignments: AdviserAssignment[] }>('/cases/adviser-assignments')
		]);
		sections = secRes.data ?? [];
		advisers = advRes.data?.advisers ?? [];
		assignments = advRes.data?.assignments ?? [];
		selectedClassId ||= sections[0]?.id ?? '';
		selectedAdviserId ||= advisers[0]?.id ?? '';
		loading = false;
	}

	async function createSection(e: Event) {
		e.preventDefault();
		if (!sectionName.trim()) return;
		savingSection = true;
		const res = await api.post('/academics/sections', {
			body: {
				grade_level: gradeLevel.trim(),
				strand: strand.trim() || null,
				section: sectionName.trim()
			}
		});
		savingSection = false;
		if (res.error) {
			addToast({ type: 'error', title: 'Section not created', message: res.error });
			return;
		}
		sectionName = '';
		addToast({ type: 'success', title: 'Section created', message: 'New class section added to AMCMS.' });
		await loadData();
	}

	async function assignAdviser(e: Event) {
		e.preventDefault();
		if (!selectedClassId || !selectedAdviserId) return;
		savingAssignment = true;
		const res = await api.post('/cases/adviser-assignments', {
			body: { class_section_id: selectedClassId, adviser_id: selectedAdviserId }
		});
		savingAssignment = false;
		if (res.error) {
			addToast({ type: 'error', title: 'Assignment failed', message: res.error });
			return;
		}
		addToast({ type: 'success', title: 'Adviser assigned', message: 'Class Adviser linked to section.' });
		await loadData();
	}

	async function removeAssignment(id: string) {
		const res = await api.delete(`/cases/adviser-assignments/${id}`);
		if (res.error) {
			addToast({ type: 'error', title: 'Removal failed', message: res.error });
			return;
		}
		addToast({ type: 'info', title: 'Assignment removed', message: 'Adviser removed from section.' });
		await loadData();
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Section Management"
		subtitle="Create and manage grade levels, SHS strands, class sections, and Class Adviser assignments."
	/>

	<div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
		<Card title="Create Class Section">
			<form class="space-y-3 text-xs" onsubmit={createSection}>
				<div class="grid grid-cols-2 gap-3">
					<Input label="Grade Level" bind:value={gradeLevel} placeholder="11 or 12" required />
					<Input label="Strand" bind:value={strand} placeholder="STEM, ABM, HUMSS, TVL" />
				</div>
				<Input label="Section Name" bind:value={sectionName} placeholder="e.g. Beta, Diamond, Emerald" required />
				<Button type="submit" variant="primary" size="sm" loading={savingSection}>Add Class Section</Button>
			</form>
		</Card>

		<Card title="Assign Class Adviser">
			{#if sections.length === 0 || advisers.length === 0}
				<p class="text-sm text-body-muted">Create a section and an active adviser account first.</p>
			{:else}
				<form class="space-y-3 text-xs" onsubmit={assignAdviser}>
					<label class="block font-medium">
						Class Section
						<select bind:value={selectedClassId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
							{#each sections as sec (sec.id)}
								<option value={sec.id}>{sec.name}</option>
							{/each}
						</select>
					</label>
					<label class="block font-medium">
						Class Adviser
						<select bind:value={selectedAdviserId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
							{#each advisers as adv (adv.id)}
								<option value={adv.id}>{adv.name} ({adv.account_id})</option>
							{/each}
						</select>
					</label>
					<Button type="submit" variant="primary" size="sm" loading={savingAssignment}>Assign Adviser</Button>
				</form>
			{/if}
		</Card>
	</div>

	<Card title={`Active Class Sections (${sections.length})`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading sections…</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Class Section</th>
							<th class="px-4 py-3">Grade Level</th>
							<th class="px-4 py-3">Strand</th>
							<th class="px-4 py-3">Assigned Adviser</th>
							<th class="px-4 py-3 text-right">Enrolled Students</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each sections as sec (sec.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">{sec.name}</td>
								<td class="px-4 py-3">Grade {sec.grade_level}</td>
								<td class="px-4 py-3">{sec.strand ?? '—'}</td>
								<td class="px-4 py-3">{sec.adviser_name ?? 'Unassigned'}</td>
								<td class="px-4 py-3 text-right font-semibold">{sec.enrolled_students}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>

	{#if assignments.length > 0}
		<Card title="Current Adviser Assignments">
			<div class="divide-y divide-surface-border">
				{#each assignments as item (item.id)}
					<div class="flex items-center justify-between py-2.5 text-xs">
						<span><strong>{item.class_name}</strong> · {item.adviser_name}</span>
						<Button size="sm" variant="outline" onclick={() => removeAssignment(item.id)}>Remove</Button>
					</div>
				{/each}
			</div>
		</Card>
	{/if}
</div>
