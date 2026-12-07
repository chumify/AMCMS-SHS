<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import {
		downloadReportFile,
		getAttendanceReport,
		getInterventionReport,
		type AttendanceReportResponse,
		type InterventionReportResponse
	} from '$lib/services/reports';

	let attendance = $state<AttendanceReportResponse | null>(null);
	let interventions = $state<InterventionReportResponse | null>(null);
	let downloading = $state('');

	onMount(async () => {
		const [attRes, intRes] = await Promise.all([getAttendanceReport(), getInterventionReport()]);
		if (attRes.data) attendance = attRes.data;
		if (intRes.data) interventions = intRes.data;
	});

	async function exportReport(key: string, endpoint: string, filename: string) {
		downloading = key;
		const err = await downloadReportFile(endpoint, filename);
		downloading = '';
		if (err) {
			addToast({ type: 'error', title: 'Download Failed', message: err });
			return;
		}
		addToast({ type: 'success', title: 'Report Downloaded', message: `Saved ${filename}.` });
	}
</script>

<div class="space-y-6">
	<PageHeader
		title="Executive Reports & Governance"
		subtitle="Official administrative reports and DepEd Senior High School telemetry"
	/>

	<div class="grid grid-cols-1 md:grid-cols-3 gap-5">
		<Card hover>
			<div class="space-y-3">
				<span class="text-[10px] px-2 py-0.5 rounded-full bg-primary-100 text-primary-700 font-bold uppercase">
					{attendance?.summary.total_sessions ?? 0} Sessions
				</span>
				<h3 class="font-heading font-bold text-sm text-deep-forest">SHS Department Attendance Master Report</h3>
				<p class="text-xs text-body-muted leading-relaxed">
					Section-by-section attendance breakdown ({attendance?.summary.attendance_rate ?? 0}% overall rate across {attendance?.summary.total_records ?? 0} records).
				</p>
				<div class="pt-2">
					<Button
						variant="primary"
						size="sm"
						class="w-full"
						disabled={downloading === 'att'}
						onclick={() => exportReport('att', '/reports/attendance/export', 'shs-attendance-master.csv')}
					>
						<AppIcon name="download" size={18} /> Download Executive Summary
					</Button>
				</div>
			</div>
		</Card>

		<Card hover>
			<div class="space-y-3">
				<span class="text-[10px] px-2 py-0.5 rounded-full bg-primary-100 text-primary-700 font-bold uppercase">
					{interventions?.summary.total_cases ?? 0} Cases
				</span>
				<h3 class="font-heading font-bold text-sm text-deep-forest">Early Intervention &amp; Drop-Out Prevention Audit</h3>
				<p class="text-xs text-body-muted leading-relaxed">
					Institutional case resolution rates ({interventions?.summary.resolved_rate ?? 0}% resolved, {interventions?.summary.total_interventions ?? 0} interventions recorded).
				</p>
				<div class="pt-2">
					<Button
						variant="primary"
						size="sm"
						class="w-full"
						disabled={downloading === 'int'}
						onclick={() => exportReport('int', '/reports/interventions/export', 'intervention-audit.csv')}
					>
						<AppIcon name="download" size={18} /> Download Executive Summary
					</Button>
				</div>
			</div>
		</Card>

		<Card hover>
			<div class="space-y-3">
				<span class="text-[10px] px-2 py-0.5 rounded-full bg-primary-100 text-primary-700 font-bold uppercase">
					{attendance?.summary.on_time_rate ?? 0}% On-Time
				</span>
				<h3 class="font-heading font-bold text-sm text-deep-forest">Faculty QR Attendance Session Compliance</h3>
				<p class="text-xs text-body-muted leading-relaxed">
					Live QR check-in adherence across {attendance?.by_section.length ?? 0} active section(s) for Academic Year 2026–2027.
				</p>
				<div class="pt-2">
					<Button
						variant="primary"
						size="sm"
						class="w-full"
						disabled={downloading === 'qr'}
						onclick={() => exportReport('qr', '/reports/attendance/export', 'qr-compliance-report.csv')}
					>
						<AppIcon name="download" size={18} /> Download Executive Summary
					</Button>
				</div>
			</div>
		</Card>
	</div>
</div>
