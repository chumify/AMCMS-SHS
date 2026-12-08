<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';

	interface TeachingClass {
		class_name: string;
		subject_name: string;
		academic_year: string;
		grading_period: string;
		total_enrolled: number;
	}

	interface Attendee {
		id: string;
		student_number: string;
		name: string;
		year_level: string | null;
		section: string | null;
		status: string;
	}

	interface AttendanceSession {
		id: string;
		class_name: string;
		subject_name: string;
		status: 'active' | 'closed';
		created_at: string;
		academic_year: string;
		grading_period: string;
		attendees: Attendee[];
	}

	let classes = $state<TeachingClass[]>([]);
	let sessions = $state<AttendanceSession[]>([]);
	let selectedAssignmentKey = $state('');
	let expandedSessionId = $state('');
	let loading = $state(true);
	let loadError = $state('');

	function assignmentKey(item: TeachingClass) {
		return [item.class_name, item.subject_name, item.academic_year, item.grading_period].join('|');
	}

	let selectedAssignment = $derived(
		classes.find((item) => assignmentKey(item) === selectedAssignmentKey) ?? null
	);

	let filteredSessions = $derived(
		sessions
			.filter((session) =>
				session.status === 'closed' &&
				(!selectedAssignment || (
					session.class_name === selectedAssignment.class_name &&
					session.subject_name === selectedAssignment.subject_name &&
					session.academic_year === selectedAssignment.academic_year &&
					session.grading_period === selectedAssignment.grading_period
				))
			)
			.map((session) => {
				const present = session.attendees.filter((attendee) => attendee.status === 'present').length;
				const late = session.attendees.filter((attendee) => attendee.status === 'late').length;
				const absent = session.attendees.filter((attendee) => ['absent', 'excused'].includes(attendee.status)).length;
				const total = present + late + absent;
				return {
					...session,
					present,
					late,
					absent,
					rate: total ? Math.round(((present + late) / total) * 100) : 0
				};
			})
	);

	async function loadRecords() {
		loading = true;
		loadError = '';
		const [classResponse, sessionResponse] = await Promise.all([
			api.get<TeachingClass[]>('/attendance/classes'),
			api.get<AttendanceSession[]>('/attendance/sessions')
		]);
		if (classResponse.error || sessionResponse.error) {
			loadError = classResponse.error ?? sessionResponse.error ?? 'Unable to load attendance session records.';
		} else {
			classes = classResponse.data ?? [];
			sessions = sessionResponse.data ?? [];
			if (classes.length && !classes.some((item) => assignmentKey(item) === selectedAssignmentKey)) {
				selectedAssignmentKey = assignmentKey(classes[0]);
			}
		}
		loading = false;
	}

	onMount(() => {
		void loadRecords();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Subject Attendance Logs"
		subtitle="Completed attendance sessions for your assigned classes and subjects."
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

	<Card>
		<div class="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center">
			<label for="assignment" class="text-xs font-semibold text-body-muted">Assigned class and subject</label>
			<select id="assignment" bind:value={selectedAssignmentKey} class="rounded-xl border border-surface-border bg-white px-3 py-2 text-xs" disabled={classes.length === 0}>
				{#each classes as item (assignmentKey(item))}
					<option value={assignmentKey(item)}>{item.class_name} · {item.subject_name} · {item.academic_year} · {item.grading_period}</option>
				{/each}
			</select>
		</div>

		{#if loading}
			<p class="text-sm text-body-muted">Loading attendance sessions…</p>
		{:else if classes.length === 0}
			<p class="text-sm text-body-muted">No class or subject assignments are configured for this teacher account.</p>
		{:else if filteredSessions.length === 0}
			<p class="text-sm text-body-muted">No completed attendance sessions are available for this assignment.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Session date</th>
							<th class="px-4 py-3">Present</th>
							<th class="px-4 py-3">Late</th>
							<th class="px-4 py-3">Absences</th>
							<th class="px-4 py-3 text-right">Attendance rate</th>
							<th class="px-4 py-3 text-right">Students</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filteredSessions as session (session.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">{new Date(session.created_at).toLocaleString()}</td>
								<td class="px-4 py-3 font-semibold text-success-dark">{session.present}</td>
								<td class="px-4 py-3 font-semibold text-warning-dark">{session.late}</td>
								<td class="px-4 py-3 font-semibold text-error-dark">{session.absent}</td>
								<td class="px-4 py-3 text-right"><Badge variant="primary" size="sm">{session.rate}%</Badge></td>
								<td class="px-4 py-3 text-right">
									<button
										type="button"
										class="rounded-lg px-3 py-1.5 text-xs font-medium text-body-muted transition-colors hover:bg-surface-secondary hover:text-body"
										aria-expanded={expandedSessionId === session.id}
										onclick={() => expandedSessionId = expandedSessionId === session.id ? '' : session.id}
									>
										{expandedSessionId === session.id ? 'Hide students' : `View ${session.attendees.length}`}
									</button>
								</td>
							</tr>
							{#if expandedSessionId === session.id}
								<tr>
									<td colspan="6" class="bg-surface-secondary/30 px-4 py-4">
										<div class="overflow-x-auto rounded-lg border border-surface-border bg-white">
											<table class="w-full text-left text-xs">
												<thead class="border-b border-surface-border text-body-muted">
													<tr>
														<th class="px-3 py-2">Student number</th>
														<th class="px-3 py-2">Student name</th>
														<th class="px-3 py-2">Year &amp; section</th>
														<th class="px-3 py-2">Status</th>
													</tr>
												</thead>
												<tbody class="divide-y divide-surface-border">
													{#each session.attendees as attendee (attendee.id)}
														<tr>
															<td class="px-3 py-2 font-mono">{attendee.student_number}</td>
															<td class="px-3 py-2 font-semibold">{attendee.name}</td>
															<td class="px-3 py-2">
																{#if attendee.year_level || attendee.section}
																	Grade {attendee.year_level ?? '—'} · {attendee.section ?? '—'}
																{:else}
																	—
																{/if}
															</td>
															<td class="px-3 py-2 capitalize">{attendee.status}</td>
														</tr>
													{/each}
												</tbody>
											</table>
										</div>
									</td>
								</tr>
							{/if}
						{/each}
					</tbody>
				</table>
			</div>
			<p class="mt-3 text-[11px] text-body-muted">Absence totals include excused records. Only the latest 50 sessions are returned.</p>
		{/if}
	</Card>
</div>
