<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';

	interface StudentAccount {
		id: string;
		account_id: string;
		first_name: string;
		last_name: string;
		honorific: string | null;
		is_active: boolean;
		student_id_number: string | null;
		grade_level: string | null;
		section: string | null;
		strand: string | null;
	}

	let searchQuery = $state('');
	let students = $state<StudentAccount[]>([]);
	let loading = $state(true);
	let loadError = $state('');
	let filtered = $derived(
		students.filter((student) => {
			const name = `${student.honorific ? `${student.honorific} ` : ''}${student.first_name} ${student.last_name}`;
			return `${name} ${student.student_id_number ?? ''} ${student.account_id}`
				.toLowerCase()
				.includes(searchQuery.trim().toLowerCase());
		})
	);

	async function loadStudents() {
		loading = true;
		loadError = '';
		const result = await api.get<StudentAccount[]>('/users/');
		if (result.error) {
			loadError = result.error;
		} else {
			students = result.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadStudents();
	});
</script>

<div class="space-y-6">
	<PageHeader title="Student Masterlist" subtitle="Student accounts and enrollment profile data provisioned in AMCMS." />

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadStudents}>Retry</Button>
		</div>
	{/if}

	<Card>
		<div class="mb-4">
			<input
				type="search"
				placeholder="Search by name, student ID, or account ID…"
				bind:value={searchQuery}
				class="w-full rounded-xl border border-surface-border px-4 py-2.5 text-xs sm:max-w-md"
			/>
		</div>

		{#if loading}
			<p class="py-8 text-center text-sm text-body-muted">Loading student accounts…</p>
		{:else if filtered.length === 0}
			<p class="py-8 text-center text-sm text-body-muted">{searchQuery ? 'No students match your search.' : 'No student accounts are provisioned.'}</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Student ID</th>
							<th class="px-4 py-3">Strand</th>
							<th class="px-4 py-3">Grade / Section</th>
							<th class="px-4 py-3 text-right">Account status</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filtered as student (student.id)}
							<tr>
								<td class="px-4 py-3 font-semibold">{student.honorific ? `${student.honorific} ` : ''}{student.first_name} {student.last_name}</td>
								<td class="px-4 py-3 font-mono">{student.student_id_number ?? student.account_id}</td>
								<td class="px-4 py-3">{student.strand ?? '—'}</td>
								<td class="px-4 py-3">{student.grade_level ? `Grade ${student.grade_level}` : '—'}{student.section ? ` · ${student.section}` : ''}</td>
								<td class="px-4 py-3 text-right"><Badge variant={student.is_active ? 'success' : 'error'} size="sm">{student.is_active ? 'Active' : 'Inactive'}</Badge></td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
