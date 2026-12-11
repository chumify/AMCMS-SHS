<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import Modal from '$components/ui/Modal.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface AttendanceRow {
		id: string;
		student_name: string;
		student_number: string;
		class_name: string;
		subject_name: string;
		timestamp: string;
		status: 'present' | 'late' | 'absent' | 'excused';
		recording_method: string;
	}

	let records = $state<AttendanceRow[]>([]);
	let searchQuery = $state('');
	let statusFilter = $state('all');
	let loading = $state(true);
	let loadError = $state('');

	let correctionOpen = $state(false);
	let targetRecord = $state<AttendanceRow | null>(null);
	let newStatus = $state<'present' | 'late' | 'absent' | 'excused'>('excused');
	let reason = $state('');
	let saving = $state(false);

	let filtered = $derived(
		records.filter((r) => {
			const matchesStatus = statusFilter === 'all' || r.status === statusFilter;
			const q = searchQuery.toLowerCase();
			const matchesQuery =
				!q ||
				r.student_name.toLowerCase().includes(q) ||
				r.student_number.toLowerCase().includes(q) ||
				r.subject_name.toLowerCase().includes(q) ||
				r.class_name.toLowerCase().includes(q);
			return matchesStatus && matchesQuery;
		})
	);

	async function loadRecords() {
		loading = true;
		loadError = '';
		const res = await api.get<AttendanceRow[]>('/attendance/records');
		if (res.error) {
			loadError = res.error;
		} else {
			records = res.data ?? [];
		}
		loading = false;
	}

	function openCorrection(row: AttendanceRow) {
		targetRecord = row;
		newStatus = row.status;
		reason = '';
		correctionOpen = true;
	}

	async function submitCorrection(e: Event) {
		e.preventDefault();
		if (!targetRecord) return;
		if (reason.trim().length < 8) {
			addToast({ type: 'error', title: 'Justification required', message: 'Enter at least 8 characters explaining this correction.' });
			return;
		}
		saving = true;
		const res = await api.post(`/attendance/records/${targetRecord.id}/corrections`, {
			body: { status: newStatus, reason: reason.trim() }
		});
		saving = false;
		if (res.error) {
			addToast({ type: 'error', title: 'Correction failed', message: res.error });
			return;
		}
		correctionOpen = false;
		addToast({ type: 'success', title: 'Correction logged', message: 'Attendance status updated and recorded in System Logs.' });
		await loadRecords();
	}

	onMount(() => {
		void loadRecords();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Attendance Records &amp; Administrative Audit"
		subtitle="Inspect recorded class attendance. Authorized corrections require justification and are permanently audited."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadRecords}>Refresh</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
		</div>
	{/if}

	<Card>
		<div class="mb-4 flex flex-col gap-3 sm:flex-row">
			<input
				type="text"
				placeholder="Search student, LRN, subject, or section..."
				bind:value={searchQuery}
				class="flex-1 rounded-xl border border-surface-border px-4 py-2 text-xs"
			/>
			<select bind:value={statusFilter} class="rounded-xl border border-surface-border px-3 py-2 text-xs">
				<option value="all">All Statuses</option>
				<option value="present">Present</option>
				<option value="late">Late</option>
				<option value="absent">Absent</option>
				<option value="excused">Excused</option>
			</select>
		</div>

		{#if loading}
			<p class="text-sm text-body-muted">Loading attendance logs…</p>
		{:else if filtered.length === 0}
			<p class="text-sm text-body-muted">No attendance records found.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Class &amp; Subject</th>
							<th class="px-4 py-3">Timestamp</th>
							<th class="px-4 py-3">Method</th>
							<th class="px-4 py-3">Status</th>
							<th class="px-4 py-3 text-right">Authorized Action</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filtered as row (row.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">
									<div>{row.student_name}</div>
									<div class="font-mono text-[10px] text-body-muted">{row.student_number}</div>
								</td>
								<td class="px-4 py-3">{row.subject_name} · <span class="text-body-muted">{row.class_name}</span></td>
								<td class="px-4 py-3 font-mono text-body-muted">{new Date(row.timestamp).toLocaleString()}</td>
								<td class="px-4 py-3 text-body-muted">{row.recording_method.replaceAll('_', ' ')}</td>
								<td class="px-4 py-3">
									<Badge variant={row.status === 'present' ? 'success' : row.status === 'late' ? 'warning' : row.status === 'excused' ? 'info' : 'error'} size="sm">
										{row.status}
									</Badge>
								</td>
								<td class="px-4 py-3 text-right">
									<Button size="sm" variant="outline" onclick={() => openCorrection(row)}>Correct Status</Button>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>

<Modal
	bind:open={correctionOpen}
	title="Authorized Attendance Correction"
	description="All attendance modifications are logged with actor ID, timestamp, and reason."
>
	{#if targetRecord}
		<form class="space-y-4 text-xs" onsubmit={submitCorrection}>
			<div class="rounded-xl bg-surface-secondary p-3 space-y-1">
				<p class="font-semibold text-deep-forest">{targetRecord.student_name} ({targetRecord.student_number})</p>
				<p class="text-body-muted">{targetRecord.subject_name} · Current Status: <strong class="uppercase">{targetRecord.status}</strong></p>
			</div>

			<label class="block font-medium">
				Updated Attendance Status
				<select bind:value={newStatus} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
					<option value="present">Present</option>
					<option value="late">Late</option>
					<option value="absent">Absent</option>
					<option value="excused">Excused</option>
				</select>
			</label>

			<label class="block font-medium">
				Documented Justification (min 8 characters)
				<textarea
					bind:value={reason}
					required
					minlength="8"
					rows="3"
					placeholder="State verified justification for modifying this official attendance record..."
					class="mt-1 w-full rounded-xl border border-surface-border p-3"
				></textarea>
			</label>

			<div class="flex justify-end gap-2 pt-2">
				<Button variant="outline" size="sm" onclick={() => (correctionOpen = false)}>Cancel</Button>
				<Button type="submit" variant="primary" size="sm" loading={saving}>Record Audited Correction</Button>
			</div>
		</form>
	{/if}
</Modal>
