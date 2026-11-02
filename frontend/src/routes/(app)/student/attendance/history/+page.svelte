<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';

	let searchQuery = $state('');
	let statusFilter = $state('all');
	interface AttendanceRow {
		id: string;
		subject_name: string;
		timestamp: string;
		status: string;
	}

	let records = $state<AttendanceRow[]>([]);
	let loading = $state(true);
	let loadError = $state('');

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

	let filteredRecords = $derived(
		records.filter((record) => {
			const matchesSearch = record.subject_name.toLowerCase().includes(searchQuery.toLowerCase());
			const matchesStatus = statusFilter === 'all' || record.status === statusFilter;
			return matchesSearch && matchesStatus;
		})
	);
</script>

<div class="space-y-6">
	<PageHeader
		title="Attendance History"
		subtitle="Your recorded attendance history, newest first."
	/>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadRecords}>Retry</Button>
		</div>
	{/if}

	<Card>
		<!-- Filters bar -->
		<div class="flex flex-col sm:flex-row gap-3 mb-5">
			<div class="flex-1">
				<input
					type="text"
					placeholder="Search by subject or teacher..."
					bind:value={searchQuery}
					class="w-full rounded-xl border border-surface-border bg-white px-4 py-2.5 text-xs focus:ring-primary focus:border-primary"
				/>
			</div>
			<div class="flex gap-2">
				<select
					bind:value={statusFilter}
					class="rounded-xl border border-surface-border bg-white px-3 py-2 text-xs focus:ring-primary focus:border-primary"
				>
					<option value="all">All Statuses</option>
					<option value="present">Present Only</option>
					<option value="late">Late Only</option>
					<option value="absent">Absent Only</option>
					<option value="excused">Excused Only</option>
				</select>
			</div>
		</div>

		<!-- Table -->
		<div class="overflow-x-auto rounded-xl border border-surface-border">
			<table class="w-full text-left text-xs">
				<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
					<tr>
						<th class="px-4 py-3">Recorded at</th>
						<th class="px-4 py-3">Subject</th>
						<th class="px-4 py-3 text-right">Status</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-surface-border">
					{#if loading}
						<tr><td colspan="3" class="px-4 py-6 text-center text-body-muted">Loading attendance history…</td></tr>
					{:else if filteredRecords.length === 0}
						<tr><td colspan="3" class="px-4 py-6 text-center text-body-muted">No attendance records match your filters.</td></tr>
					{:else}
					{#each filteredRecords as rec (rec.id)}
						<tr class="hover:bg-cream/30 transition-colors">
							<td class="px-4 py-3 font-medium text-deep-forest">
								<div>{new Date(rec.timestamp).toLocaleDateString()}</div>
								<div class="text-[10px] text-body-muted">{new Date(rec.timestamp).toLocaleTimeString()}</div>
							</td>
							<td class="px-4 py-3 font-semibold text-deep-forest">{rec.subject_name}</td>
							<td class="px-4 py-3 text-right">
								{#if rec.status === 'present'}
									<Badge variant="success" size="sm">Present</Badge>
								{:else if rec.status === 'late'}
									<Badge variant="warning" size="sm">Late</Badge>
								{:else if rec.status === 'excused'}
									<Badge variant="neutral" size="sm">Excused</Badge>
								{:else}
									<Badge variant="error" size="sm">Absent</Badge>
								{/if}
							</td>
						</tr>
					{/each}
					{/if}
				</tbody>
			</table>
		</div>
	</Card>
</div>
