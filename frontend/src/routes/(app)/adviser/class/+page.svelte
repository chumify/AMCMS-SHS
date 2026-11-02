<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';

	interface AttendanceRow {
		id: string;
		student_id: string;
		student_name: string;
		class_name: string;
		subject_name: string;
		status: string;
	}

	interface RosterRow {
		id: string;
		name: string;
		className: string;
		absences: number;
		total: number;
		attended: number;
		rate: number;
	}

	let records = $state<AttendanceRow[]>([]);
	let searchQuery = $state('');
	let loading = $state(true);
	let loadError = $state('');

	let students = $derived.by(() => {
		const grouped = new Map<string, RosterRow>();
		for (const record of records) {
			const key = `${record.student_id}:${record.class_name}`;
			const student = grouped.get(key) ?? {
				id: key,
				name: record.student_name,
				className: record.class_name,
				absences: 0,
				total: 0,
				attended: 0,
				rate: 0
			};
			student.total += 1;
			if (record.status === 'present' || record.status === 'late') student.attended += 1;
			if (record.status === 'absent' || record.status === 'excused') student.absences += 1;
			grouped.set(key, student);
		}
		for (const student of grouped.values()) {
			student.rate = student.total ? Math.round((student.attended / student.total) * 100) : 0;
		}
		return [...grouped.values()].sort((a, b) => a.name.localeCompare(b.name));
	});

	let filtered = $derived(
		students.filter((student) =>
			`${student.name} ${student.className}`.toLowerCase().includes(searchQuery.toLowerCase())
		)
	);

	async function loadRecords() {
		loading = true;
		loadError = '';
		const response = await api.get<AttendanceRow[]>('/attendance/records');
		if (response.error) {
			loadError = response.error;
		} else {
			records = response.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadRecords();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Advisory Class Monitoring"
		subtitle="Learners with attendance records in classes assigned to your adviser account."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadRecords}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadRecords}>Retry</Button>
		</div>
	{/if}

	<Card title="Attendance records by learner and class">
		<div class="mb-4">
			<input
				type="search"
				placeholder="Search by learner name or class..."
				bind:value={searchQuery}
				class="w-full rounded-xl border border-surface-border px-4 py-2.5 text-xs focus:border-primary focus:ring-primary sm:max-w-md"
			/>
		</div>
		{#if loading}
			<p class="text-sm text-body-muted">Loading assigned-class attendance…</p>
		{:else if filtered.length === 0}
			<p class="text-sm text-body-muted">
				{records.length ? 'No learners match your search.' : 'No attendance records are available for your assigned classes.'}
			</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Learner</th>
							<th class="px-4 py-3">Class</th>
							<th class="px-4 py-3">Recorded absences</th>
							<th class="px-4 py-3 text-right">Attendance rate</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filtered as student (student.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">{student.name}</td>
								<td class="px-4 py-3 text-body-muted">{student.className}</td>
								<td class="px-4 py-3 font-bold">{student.absences}</td>
								<td class="px-4 py-3 text-right font-semibold">{student.rate}% <span class="font-normal text-body-muted">({student.attended}/{student.total})</span></td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
			<p class="mt-3 text-[11px] text-body-muted">Attendance rates use the latest records returned by the system; absence totals include excused records.</p>
		{/if}
	</Card>
</div>
