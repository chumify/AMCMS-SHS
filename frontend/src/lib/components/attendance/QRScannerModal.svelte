<script lang="ts">
	import { tick } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import Modal from '$components/ui/Modal.svelte';
	import Button from '$components/ui/Button.svelte';
	import { api } from '$services/api';
	import { addToast } from '$stores/toast';

	interface AttendanceScanResult {
		id: string;
		student_id: string;
		student_number: string;
		name: string;
		year_level: string | null;
		section: string | null;
		time: string;
		status: string;
	}

	interface Props {
		open?: boolean;
		sessionId: string;
		onclose?: () => void;
		onsuccess?: (result: AttendanceScanResult) => void;
	}

	let { open = $bindable(false), sessionId, onclose, onsuccess }: Props = $props();

	let scanner: import('html5-qrcode').Html5Qrcode | null = null;
	let processing = $state(false);
	let scanSuccess = $state(false);
	let attendanceResult = $state<AttendanceScanResult | null>(null);
	let cameraError = $state('');

	async function stopCamera() {
		const activeScanner = scanner;
		scanner = null;
		if (!activeScanner) return;
		try {
			if (activeScanner.isScanning) await activeScanner.stop();
			activeScanner.clear();
		} catch (error) {
			console.error('Unable to stop the attendance QR scanner cleanly.', error);
		}
	}

	async function startCamera() {
		cameraError = '';
		await stopCamera();
		await tick();
		if (!open || scanSuccess) return;

		let instance: import('html5-qrcode').Html5Qrcode | null = null;
		try {
			const { Html5Qrcode } = await import('html5-qrcode');
			if (!open || scanSuccess) return;
			instance = new Html5Qrcode('teacher-qr-reader');
			scanner = instance;
			await instance.start(
				{ facingMode: 'environment' },
				{ fps: 10, qrbox: { width: 220, height: 220 } },
				handleDecodedQr,
				() => {}
			);
		} catch (error) {
			if (instance) {
				scanner = instance;
				await stopCamera();
			}
			scanner = null;
			cameraError =
				error instanceof Error
					? error.message
					: 'Camera could not be started. Check browser permissions and try again.';
			addToast({ type: 'error', title: 'Camera unavailable', message: cameraError });
		}
	}

	async function handleDecodedQr(decodedText: string) {
		if (processing || scanSuccess) return;
		processing = true;
		await stopCamera();

		const response = await api.post<AttendanceScanResult>('/attendance/scan', {
			body: { session_id: sessionId, qr_token: decodedText }
		});
		processing = false;
		if (!response.data) {
			cameraError = response.error ?? 'This QR could not be verified.';
			addToast({ type: 'error', title: 'Scan not accepted', message: cameraError });
			return;
		}

		attendanceResult = response.data;
		scanSuccess = true;
		if (onsuccess) onsuccess(response.data);
		addToast({
			type: 'success',
			title: 'Attendance recorded',
			message: `${response.data.name} is marked present.`
		});
	}

	function scanNextStudent() {
		scanSuccess = false;
		attendanceResult = null;
		void startCamera();
	}

	function closeModal() {
		open = false;
		if (onclose) onclose();
	}

	$effect(() => {
		if (open) void startCamera();
		else void stopCamera();
	});
</script>

<Modal bind:open title="Scan Student Attendance QR" description="Point the teacher's camera at the student's QR code." size="md" {onclose}>
	{#if scanSuccess && attendanceResult}
		<div class="text-center py-6 space-y-4">
			<div class="w-16 h-16 rounded-full bg-success/20 text-success-dark flex items-center justify-center mx-auto">
				<AppIcon name="check" size={32} />
			</div>
			<div>
				<h3 class="font-heading text-lg font-bold text-deep-forest">Attendance Recorded</h3>
				<p class="text-sm font-semibold text-deep-forest mt-1">{attendanceResult.name}</p>
				<p class="text-xs text-body-muted mt-1">
					{attendanceResult.student_number}
					{#if attendanceResult.year_level || attendanceResult.section}
						· Grade {attendanceResult.year_level ?? '—'} · {attendanceResult.section ?? '—'}
					{/if}
				</p>
			</div>
			<p class="text-xs text-body-muted">Ask the next student to generate or renew their personal QR.</p>
			<div class="pt-2 flex gap-3">
				<Button variant="outline" class="w-full" onclick={scanNextStudent}>Scan Next Student</Button>
				<Button variant="primary" class="w-full" onclick={closeModal}>Done</Button>
			</div>
		</div>
	{:else}
		<div class="space-y-4">
			<div class="relative w-full aspect-square max-w-[320px] mx-auto rounded-3xl overflow-hidden bg-black border-4 border-primary">
				<div id="teacher-qr-reader" class="w-full h-full"></div>
				{#if processing}
					<div class="absolute inset-0 bg-black/70 flex flex-col items-center justify-center text-white z-20">
						<div class="w-10 h-10 border-4 border-white/20 border-t-white rounded-full animate-spin mb-3"></div>
						<p class="text-xs font-semibold">Verifying student QR...</p>
					</div>
				{/if}
				{#if cameraError}
					<div class="absolute inset-0 bg-black/85 flex flex-col items-center justify-center gap-3 p-5 text-center text-white z-20">
						<AppIcon name="camera" size={30} />
						<p class="text-xs">{cameraError}</p>
						<Button variant="outline" size="sm" onclick={() => void startCamera()}>Try Camera Again</Button>
					</div>
				{/if}
			</div>
			<div class="rounded-xl bg-surface-secondary p-3 text-xs text-body-muted">
				<p class="font-semibold text-deep-forest">Students present their code; the teacher scans it.</p>
				<p class="mt-1">Each student QR expires in 10 minutes and can only be used once. If it is expired or unreadable, ask the student to renew it.</p>
			</div>
		</div>
	{/if}
</Modal>
