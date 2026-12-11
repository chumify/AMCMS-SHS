<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface SubjectRow {
		id: string;
		code: string;
		name: string;
	}

	let subjects = $state<SubjectRow[]>([]);
	let code = $state('');
	let name = $state('');
	let loading = $state(true);
	let saving = $state(false);

	async function loadSubjects() {
		loading = true;
		const res = await api.get<SubjectRow[]>('/academics/subjects');
		subjects = res.data ?? [];
		loading = false;
	}

	async function createSubject(e: Event) {
		e.preventDefault();
		if (!code.trim() || !name.trim()) return;
		saving = true;
		const res = await api.post('/academics/subjects', {
			body: { code: code.trim(), name: name.trim() }
		});
		saving = false;
		if (res.error) {
			addToast({ type: 'error', title: 'Subject not added', message: res.error });
			return;
		}
		code = '';
		name = '';
		addToast({ type: 'success', title: 'Subject added', message: 'Subject is now available for schedule assignment.' });
		await loadSubjects();
	}

	onMount(() => {
		void loadSubjects();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Subject Management"
		subtitle="Maintain the Senior High School curriculum subjects used across QR attendance and referral workflows."
	/>

	<Card title="Add Curriculum Subject">
		<form class="grid grid-cols-1 gap-3 sm:grid-cols-[180px_1fr_auto] text-xs" onsubmit={createSubject}>
			<Input label="Subject Code" bind:value={code} placeholder="e.g. PR2, GP2" required />
			<Input label="Subject Name" bind:value={name} placeholder="e.g. Practical Research 2" required />
			<div class="flex items-end">
				<Button type="submit" variant="primary" loading={saving}>Add Subject</Button>
			</div>
		</form>
	</Card>

	<Card title={`Configured Subjects (${subjects.length})`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading subject catalog…</p>
		{:else if subjects.length === 0}
			<p class="text-sm text-body-muted">No subjects configured yet.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Subject Code</th>
							<th class="px-4 py-3">Subject Title</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each subjects as sub (sub.id)}
							<tr>
								<td class="px-4 py-3 font-mono font-bold text-primary">{sub.code}</td>
								<td class="px-4 py-3 font-semibold text-deep-forest">{sub.name}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
