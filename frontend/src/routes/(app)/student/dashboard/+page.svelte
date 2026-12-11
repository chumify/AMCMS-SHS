<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import Button from '$components/ui/Button.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import { api } from '$services/api';
	import { addToast } from '$stores/toast';
	import { getGreeting } from '$utils/index';
	import type { WorkflowCase } from '$types/workflow';

	interface StudentQrResponse {
		qr_code: string;
		expires_at: string;
		expires_in_seconds: number;
	}

	interface AttendanceRow {
		id: string;
		subject_name: string;
		status: string;
		timestamp: string;
	}

	interface Appointment {
		id: string;
		scheduled_at: string;
		status: string;
	}

	let qrCode = $state('');
	let qrExpiresAt = $state<number | null>(null);
	let secondsRemaining = $state(0);
	let qrLoading = $state(false);
	let qrError = $state('');
	let attendanceRecords = $state<AttendanceRow[]>([]);
	let studentCases = $state<WorkflowCase[]>([]);
	let appointments = $state<Appointment[]>([]);
	let dashboardLoading = $state(true);
	let dashboardError = $state('');

	let attendanceRate = $derived(
		attendanceRecords.length
			? Math.round((attendanceRecords.filter((record) => ['present', 'late'].includes(record.status)).length / attendanceRecords.length) * 100)
			: 0
	);
	let presentCount = $derived(attendanceRecords.filter((record) => record.status === 'present').length);
	let lateCount = $derived(attendanceRecords.filter((record) => record.status === 'late').length);
	let absenceCount = $derived(attendanceRecords.filter((record) => ['absent', 'excused'].includes(record.status)).length);
	let upcomingAppointments = $derived(
		appointments.filter((appointment) => appointment.status === 'scheduled' && new Date(appointment.scheduled_at) >= new Date()).length
	);

	async function loadDashboard() {
		dashboardLoading = true;
		dashboardError = '';
		const [attendanceResponse, caseResponse, appointmentResponse] = await Promise.all([
			api.get<AttendanceRow[]>('/attendance/records'),
			api.get<WorkflowCase[]>('/cases/'),
			api.get<Appointment[]>('/appointments/')
		]);
		if (attendanceResponse.error || caseResponse.error || appointmentResponse.error) {
			dashboardError =
				attendanceResponse.error ??
				caseResponse.error ??
				appointmentResponse.error ??
				'Unable to load student dashboard information.';
		} else {
			attendanceRecords = attendanceResponse.data ?? [];
			studentCases = caseResponse.data ?? [];
			appointments = appointmentResponse.data ?? [];
		}
		dashboardLoading = false;
	}

	async function renewQr() {
		qrLoading = true;
		qrError = '';
		const response = await api.post<StudentQrResponse>('/attendance/student-qr');
		qrLoading = false;
		if (!response.data) {
			qrError = response.error ?? 'Could not generate your attendance QR.';
			addToast({ type: 'error', title: 'QR unavailable', message: qrError });
			return;
		}

		qrCode = response.data.qr_code;
		qrExpiresAt = new Date(response.data.expires_at).getTime();
		secondsRemaining = response.data.expires_in_seconds;
	}

	function formatRemainingTime(seconds: number) {
		const minutes = Math.floor(seconds / 60).toString().padStart(2, '0');
		const remainingSeconds = (seconds % 60).toString().padStart(2, '0');
		return `${minutes}:${remainingSeconds}`;
	}

	onMount(() => {
		void loadDashboard();
		const timer = window.setInterval(() => {
			if (qrExpiresAt !== null) {
				secondsRemaining = Math.max(0, Math.ceil((qrExpiresAt - Date.now()) / 1000));
			}
		}, 1000);
		return () => window.clearInterval(timer);
	});
</script>

<div class="space-y-6">
	<!-- Greeting & Profile Banner -->
	<div class="relative overflow-hidden rounded-3xl bg-gradient-to-r from-deep-forest to-deep-forest-700 text-white p-6 md:p-8 shadow-card">
		<div class="relative z-10 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
			<div>
				<div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-sand text-xs font-semibold uppercase tracking-wider mb-2">
					<AppIcon name="student" size={18} /> Student Portal • Account {$user?.account_id ?? '—'}
				</div>
				<h1 class="font-heading text-2xl md:text-3xl font-extrabold text-white">
					{getGreeting()}, {$user?.first_name || 'Student'}!
				</h1>
				<p class="text-xs md:text-sm text-cream/70 mt-1">
					Use your account ID for sign-in and show your temporary QR code to your teacher.
				</p>
			</div>

			<!-- Students present this QR for their teacher to scan. -->
			<div class="shrink-0 pt-2 md:pt-0">
				<Button
					variant="primary"
					size="lg"
					class="w-full md:w-auto"
					onclick={renewQr}
					loading={qrLoading}
				>
					<AppIcon name="scan" size={18} />
					<span>{qrCode ? 'Renew My Attendance QR' : 'Generate My Attendance QR'}</span>
				</Button>
			</div>
		</div>

		<!-- Decorative Background Element -->
		<div class="absolute -right-8 -bottom-10 w-48 h-48 rounded-full bg-primary/20 blur-2xl pointer-events-none"></div>
	</div>

	<Card title="My Attendance QR" subtitle="Show this code to your teacher when they take attendance.">
		<div class="flex flex-col items-center gap-4 py-2">
			{#if qrCode && secondsRemaining > 0}
				<img src={qrCode} alt="Your temporary student attendance QR code" class="w-56 h-56 rounded-xl border border-surface-border p-2" />
				<div class="text-center space-y-1">
					<Badge variant="warning" size="sm">Expires in {formatRemainingTime(secondsRemaining)}</Badge>
					<p class="text-xs text-body-muted">This QR is single-use. Generate a new one for another class or if a scan fails.</p>
				</div>
			{:else if qrCode}
				<div class="w-56 h-56 rounded-xl border border-dashed border-surface-border bg-surface-secondary flex flex-col items-center justify-center gap-2 text-body-muted">
					<AppIcon name="timer" size={30} />
					<span class="text-sm font-semibold">QR expired</span>
					<span class="text-xs">Renew it manually to continue.</span>
				</div>
			{:else}
				<div class="w-56 h-56 rounded-xl border border-dashed border-surface-border bg-surface-secondary flex flex-col items-center justify-center gap-2 text-body-muted">
					<AppIcon name="scan" size={30} />
					<span class="text-sm font-semibold">No active QR</span>
					<span class="text-xs">Generate one when your teacher is ready.</span>
				</div>
			{/if}
			{#if qrError}
				<p class="text-xs text-error-dark" role="alert">{qrError}</p>
			{/if}
			<p class="text-[11px] text-body-muted text-center max-w-md">
				Your code expires after 10 minutes and is not renewed automatically. Tap
				<strong>Generate</strong> or <strong>Renew</strong> for the next class or after a scanning error.
			</p>
		</div>
	</Card>

	{#if dashboardError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{dashboardError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadDashboard}>Retry</Button>
		</div>
	{/if}

	<!-- Statistics Row -->
	<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
		<StatCard
			title="Attendance Rate"
			value={dashboardLoading ? '—' : `${attendanceRate}%`}
			subtitle="Present or late records"
			variant="primary"
		/>
		<StatCard
			title="Present"
			value={dashboardLoading ? '—' : presentCount}
			subtitle="Recorded sessions"
			variant="success"
		/>
		<StatCard
			title="Late"
			value={dashboardLoading ? '—' : lateCount}
			subtitle="Recorded sessions"
			variant="warning"
		/>
		<StatCard
			title="Absences"
			value={dashboardLoading ? '—' : absenceCount}
			subtitle="Excused absences included"
			variant="default"
		/>
	</div>

	<!-- Two-column content: Today's Schedule & Recent Activity -->
	<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
		<!-- Left 2 cols: Recent Attendance Activity -->
		<div class="lg:col-span-2 space-y-4">
			<Card title="Recent Attendance Records" subtitle="Your most recent check-ins across all enrolled subjects">
				{#snippet headerActions()}
					<a href="/student/attendance/history" class="text-xs font-semibold text-primary hover:text-primary-700">
						View All Records →
					</a>
				{/snippet}

				<div class="divide-y divide-surface-border/60">
					{#if dashboardLoading}
						<p class="py-3 text-xs text-body-muted">Loading attendance records…</p>
					{:else if attendanceRecords.length === 0}
						<p class="py-3 text-xs text-body-muted">No attendance records are available yet.</p>
					{:else}
					{#each attendanceRecords.slice(0, 5) as log (log.id)}
						<div class="py-3.5 flex items-center justify-between gap-4 first:pt-0 last:pb-0">
							<div class="flex items-center gap-3">
								<div class="w-9 h-9 rounded-xl flex items-center justify-center text-sm
									{log.status === 'present' ? 'bg-success-light text-success-dark' : ''}
									{log.status === 'late' ? 'bg-warning-light text-warning-dark' : ''}
									{['absent', 'excused'].includes(log.status) ? 'bg-error-light text-error-dark' : ''}">
									<AppIcon
										name={log.status === 'present' ? 'check' : log.status === 'late' ? 'timer' : 'close'}
										size={18}
									/>
								</div>
								<div>
									<h4 class="font-heading font-semibold text-xs md:text-sm text-deep-forest">{log.subject_name}</h4>
									<p class="text-[11px] text-body-muted">{new Date(log.timestamp).toLocaleString()}</p>
								</div>
							</div>

							<div class="shrink-0">
								{#if log.status === 'present'}
									<Badge variant="success" size="sm">Present</Badge>
								{:else if log.status === 'late'}
									<Badge variant="warning" size="sm">Late</Badge>
								{:else if log.status === 'excused'}
									<Badge variant="neutral" size="sm">Excused</Badge>
								{:else}
									<Badge variant="error" size="sm">Absent</Badge>
								{/if}
							</div>
						</div>
					{/each}
					{/if}
				</div>
			</Card>
		</div>

		<!-- Right 1 col: Guidance & Intervention Status Card -->
		<div class="space-y-4">
			<Card title="Attendance Standing" subtitle="Intervention monitoring status">
				<div class="space-y-4">
					<div class="space-y-2 text-xs">
						<div class="flex justify-between py-1 border-b border-surface-border/60">
							<span class="text-body-muted">Attendance cases:</span>
							<span class="font-semibold text-deep-forest">{dashboardLoading ? '—' : studentCases.length}</span>
						</div>
						<div class="flex justify-between py-1 border-b border-surface-border/60">
							<span class="text-body-muted">Upcoming Appointments:</span>
							<span class="font-semibold text-deep-forest">{dashboardLoading ? '—' : upcomingAppointments}</span>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-2">
						<a
							href="/student/cases"
							class="block text-center w-full py-2 px-3 rounded-xl bg-surface-secondary hover:bg-cream text-xs font-semibold text-body transition-colors"
						>
							View My Cases
						</a>
						<a
							href="/student/documents"
							class="block text-center w-full py-2 px-3 rounded-xl bg-primary-50 hover:bg-primary-100 text-xs font-semibold text-primary-700 transition-colors"
						>
							Submit Documents
						</a>
						<a
							href="/student/admission-slip"
							class="block text-center w-full py-2 px-3 rounded-xl bg-surface-secondary hover:bg-cream text-xs font-semibold text-body transition-colors"
						>
							Admission Slip Status
						</a>
					</div>
				</div>
			</Card>
		</div>
	</div>
</div>
