<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';

	interface RosterStudent {
		id: string;
		account_id: string;
		student_number: string;
		name: string;
		email: string;
		grade_level: string;
		strand: string | null;
		section: string;
		class_name: string;
		subjects: string[];
		total_sessions: number;
		present: number;
		late: number;
		absent: number;
		attendance_rate: number;
		active_cases: number;
	}

	interface SectionInfo {
		id: string;
		name: string;
		grade_level: string;
		strand: string | null;
		section: string;
	}

	let searchQuery = $state('');
	let sections = $state<SectionInfo[]>([]);
	let students = $state<RosterStudent[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let filtered = $derived(
		students.filter(
			(s) =>
				s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
				s.student_number.toLowerCase().includes(searchQuery.toLowerCase()) ||
				s.class_name.toLowerCase().includes(searchQuery.toLowerCase())
		)
	);

	async function loadRoster() {
		loading = true;
		loadError = '';
		const res = await api.get<{ sections: SectionInfo[]; students: RosterStudent[] }>('/academics/my-section');
		if (res.error || !res.data) {
			loadError = res.error ?? 'Unable to load your assigned section roster.';
		} else {
			sections = res.data.sections;
			students = res.data.students;
		}
		loading = false;
	}

	onMount(() => {
		void loadRoster();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="My Section"
		subtitle={sections.length ? sections.map((s) => s.name).join(' · ') : 'Assigned advisory class and enrolled students'}
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadRoster}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadRoster}>Retry</Button>
		</div>
	{/if}

	<Card>
		<div class="mb-4">
			<input
				type="text"
				placeholder="Search by student name, LRN, or section..."
				bind:value={searchQuery}
				class="w-full rounded-xl border border-surface-border px-4 py-2.5 text-xs focus:border-primary focus:ring-primary sm:max-w-md"
			/>
		</div>

		{#if loading}
			<p class="text-sm text-body-muted">Loading section roster…</p>
		{:else if filtered.length === 0}
			<p class="text-sm text-body-muted">No enrolled students found in your assigned advisory section.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 font-heading uppercase tracking-wider text-body-muted">
						<tr>
							<th class="px-4 py-3">Learner</th>
							<th class="px-4 py-3">Section & Strand</th>
							<th class="px-4 py-3">Subjects</th>
							<th class="px-4 py-3">Present / Late / Absent</th>
							<th class="px-4 py-3">Attendance %</th>
							<th class="px-4 py-3 text-right">Standing</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filtered as st (st.id)}
							<tr class="transition-colors hover:bg-cream/30">
								<td class="px-4 py-3 font-semibold text-deep-forest">
									<div>{st.name}</div>
									<div class="font-mono text-[10px] text-body-muted">{st.student_number}</div>
								</td>
								<td class="px-4 py-3 text-body-muted">{st.class_name}</td>
								<td class="px-4 py-3 text-body-muted">{st.subjects.length} enrolled</td>
								<td class="px-4 py-3 font-mono">{st.present} / {st.late} / <strong class="text-error-dark">{st.absent}</strong></td>
								<td class="px-4 py-3 font-semibold">{st.attendance_rate}%</td>
								<td class="px-4 py-3 text-right">
									<Badge variant={st.active_cases > 0 ? 'warning' : 'success'} size="sm">
										{st.active_cases > 0 ? `${st.active_cases} Active Case` : 'Good Standing'}
									</Badge>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
