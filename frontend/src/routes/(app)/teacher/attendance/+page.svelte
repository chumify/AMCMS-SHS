<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import QRScannerModal from '$components/attendance/QRScannerModal.svelte';
	import { api } from '$services/api';
	import { addToast } from '$stores/toast';

	interface Attendee {
		id: string;
		student_id: string;
		student_number: string;
		name: string;
		year_level: string | null;
		section: string | null;
		time: string;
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

	interface TeachingClass {
		class_name: string;
		subject_name: string;
		academic_year: string;
		grading_period: string;
		total_enrolled: number;
	}

	let classes = $state<TeachingClass[]>([]);
	let session = $state<AttendanceSession | null>(null);
	let selectedAssignmentKey = $state('');
	let scannerOpen = $state(false);
	let loading = $state(true);
	let submitting = $state(false);
	let pageError = $state('');

	let selectedClassInfo = $derived(
		classes.find((item) => assignmentKey(item) === selectedAssignmentKey) ?? null
	);

	function assignmentKey(item: TeachingClass) {
		return [item.class_name, item.subject_name, item.academic_year, item.grading_period].join('|');
	}

	async function loadSession() {
		const [classResponse, sessionResponse] = await Promise.all([
			api.get<TeachingClass[]>('/attendance/classes'),
			api.get<AttendanceSession[]>('/attendance/sessions')
		]);
		if (classResponse.error || sessionResponse.error) {
			pageError = classResponse.error ?? sessionResponse.error ?? 'Could not load attendance assignments.';
			return;
		}
		classes = classResponse.data ?? [];
		session = (sessionResponse.data ?? []).find((item) => item.status === 'active') ?? null;
		if (session) {
			const matchingAssignment = classes.find(
				(item) => item.class_name === session?.class_name
					&& item.subject_name === session?.subject_name
					&& item.academic_year === session?.academic_year
					&& item.grading_period === session?.grading_period
			);
			selectedAssignmentKey = matchingAssignment ? assignmentKey(matchingAssignment) : '';
		} else if (classes.length) {
			selectedAssignmentKey = assignmentKey(classes[0]);
		}
	}

	async function startSession() {
		if (!selectedClassInfo) {
			pageError = 'Your account has no assigned classes for attendance.';
			return;
		}
		submitting = true;
		pageError = '';
		const response = await api.post<AttendanceSession>('/attendance/sessions', {
			body: {
				class_name: selectedClassInfo.class_name,
				subject_name: selectedClassInfo.subject_name,
				academic_year: selectedClassInfo.academic_year,
				grading_period: selectedClassInfo.grading_period
			}
		});
		submitting = false;
		if (!response.data) {
			pageError = response.error ?? 'Could not start the attendance session.';
			addToast({ type: 'error', title: 'Session not started', message: pageError });
			return;
		}
		session = response.data;
		addToast({
			type: 'success',
			title: 'Attendance session started',
			message: 'Students can now show their personal QR codes for scanning.'
		});
	}

	async function endSession() {
		if (!session) return;
		submitting = true;
		const response = await api.post<AttendanceSession>(`/attendance/sessions/${session.id}/close`);
		submitting = false;
		if (!response.data) {
			pageError = response.error ?? 'Could not end the attendance session.';
			addToast({ type: 'error', title: 'Session still active', message: pageError });
			return;
		}
		session = null;
		addToast({ type: 'info', title: 'Session ended', message: 'Attendance scans are now closed.' });
	}

	function handleScanSuccess(attendee: Attendee) {
		if (!session) return;
		session = { ...session, attendees: [attendee, ...session.attendees] };
	}

	function formatTime(value: string) {
		return new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
	}

	onMount(async () => {
		await loadSession();
		loading = false;
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Teacher QR Attendance"
		subtitle="Start a class session, then scan each student's personal attendance QR."
	>
		{#snippet actions()}
			{#if session}
				<Button variant="danger" size="sm" onclick={endSession} loading={submitting}>End Class Session</Button>
			{/if}
		{/snippet}
	</PageHeader>

	{#if pageError}
		<div class="rounded-xl border border-error/30 bg-error-light/40 px-4 py-3 text-sm text-error-dark" role="alert">
			{pageError}
		</div>
	{/if}

	{#if loading}
		<Card>
			<p class="text-sm text-body-muted text-center py-8">Loading attendance sessions...</p>
		</Card>
	{:else if session}
		<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
			<Card title="Active class session" subtitle="Teacher scans students' QR codes; each code can be used once.">
				<div class="space-y-4">
					<div class="rounded-xl bg-surface-secondary p-4 space-y-1">
						<p class="font-heading font-bold text-deep-forest">{session.subject_name}</p>
						<p class="text-xs text-body-muted">{session.class_name}</p>
						<Badge variant="success" size="sm">Session open</Badge>
					</div>
					<p class="text-xs text-body-muted">
						Ask each student to open their dashboard and present a QR code. Student codes expire after 10 minutes.
					</p>
					<Button class="w-full" onclick={() => scannerOpen = true}>
						<AppIcon name="camera" size={18} />
						Scan Student QR
					</Button>
				</div>
			</Card>

			<div class="lg:col-span-2">
				<Card title="Class check-ins" subtitle="Students successfully scanned for this session.">
					{#snippet headerActions()}
						<Badge variant="primary" size="sm">{session?.attendees.length ?? 0} / {selectedClassInfo?.total_enrolled ?? '—'} Present</Badge>
					{/snippet}

					{#if session.attendees.length}
						<div class="overflow-x-auto rounded-xl border border-surface-border">
							<table class="w-full text-left text-xs">
								<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
									<tr>
										<th class="px-4 py-3">Student number</th>
										<th class="px-4 py-3">Student name</th>
										<th class="px-4 py-3">Year &amp; section</th>
										<th class="px-4 py-3">Time</th>
										<th class="px-4 py-3 text-right">Status</th>
									</tr>
								</thead>
								<tbody class="divide-y divide-surface-border">
									{#each session.attendees as attendee (attendee.id)}
										<tr>
											<td class="px-4 py-3 font-mono text-body-muted">{attendee.student_number}</td>
											<td class="px-4 py-3 font-semibold text-deep-forest">{attendee.name}</td>
											<td class="px-4 py-3 text-body-muted">
												{#if attendee.year_level || attendee.section}
													Grade {attendee.year_level ?? '—'} · {attendee.section ?? '—'}
												{:else}
													—
												{/if}
											</td>
											<td class="px-4 py-3 text-body-muted font-mono">{formatTime(attendee.time)}</td>
											<td class="px-4 py-3 text-right">
												<Badge variant={attendee.status === 'late' ? 'warning' : 'success'} size="sm">
													{attendee.status === 'late' ? 'Late' : 'Present'}
												</Badge>
											</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					{:else}
						<div class="py-10 text-center text-body-muted">
							<AppIcon name="users" size={30} />
							<p class="mt-2 text-sm font-semibold">Waiting for student scans</p>
						</div>
					{/if}
				</Card>
			</div>
		</div>
	{:else}
		{#if classes.length === 0}
			<Card title="No teaching assignments configured">
				<p class="text-sm text-body-muted">Ask the school administrator to assign your account to a class, subject, academic year, and grading period before taking attendance.</p>
			</Card>
		{:else}
			<Card title="Start an attendance session" subtitle="Choose one of your assigned classes. Students will present their own QR codes.">
			<div class="max-w-xl space-y-4">
				<label class="block space-y-1.5">
					<span class="text-xs font-semibold text-deep-forest">Class</span>
					<select
						bind:value={selectedAssignmentKey}
						class="w-full rounded-xl border border-surface-border bg-white px-3 py-2.5 text-sm focus:border-primary focus:ring-primary"
					>
						{#each classes as item (assignmentKey(item))}
							<option value={assignmentKey(item)}>{item.class_name} · {item.subject_name} · {item.academic_year} {item.grading_period}</option>
						{/each}
					</select>
				</label>
				<label class="block space-y-1.5">
					<span class="text-xs font-semibold text-deep-forest">Subject</span>
					<input value={selectedClassInfo?.subject_name ?? ''} readonly class="w-full rounded-xl border border-surface-border bg-surface-secondary px-3 py-2.5 text-sm" />
				</label>
				<Button onclick={startSession} loading={submitting} disabled={!selectedClassInfo}>Start Attendance Session</Button>
			</div>
		</Card>
		{/if}
	{/if}
</div>

{#if session}
	<QRScannerModal bind:open={scannerOpen} sessionId={session.id} onsuccess={handleScanSuccess} />
{/if}
