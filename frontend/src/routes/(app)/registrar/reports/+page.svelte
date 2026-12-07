<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';
	import {
		buildReportQuery,
		downloadReportFile,
		getAttendanceReport,
		type AttendanceReportResponse
	} from '$lib/services/reports';

	let month = $state('');
	let section = $state('');
	let report = $state<AttendanceReportResponse | null>(null);
	let loading = $state(true);
	let exporting = $state(false);

	async function loadOptions() {
		loading = true;
		const res = await getAttendanceReport();
		if (res.data) {
			report = res.data;
			if (!section && res.data.sections.length > 0) {
				section = res.data.sections[0];
			}
			if (!month && res.data.months.length > 0) {
				month = res.data.months[0];
			}
		}
		loading = false;
	}

	async function generateSF2(filterSection?: string, filterMonth?: string) {
		exporting = true;
		const qs = buildReportQuery({ class_name: filterSection, month: filterMonth });
		const slug = (filterSection || 'all-sections').toLowerCase().replace(/[^a-z0-9]+/g, '-');
		const err = await downloadReportFile(`/reports/attendance/export${qs}`, `sf2-${slug}.csv`);
		exporting = false;

		if (err) {
			addToast({ type: 'error', title: 'Export Failed', message: err });
			return;
		}
		addToast({
			type: 'success',
			title: 'School Form 2 Exported',
			message: `Downloaded attendance summary${filterSection ? ` for ${filterSection}` : ''}.`
		});
	}

	onMount(() => {
		void loadOptions();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Official DepEd Reports & SF2"
		subtitle="Automated compilation of Daily Attendance of Learners (School Form 2)"
	/>

	<div class="grid grid-cols-1 md:grid-cols-2 gap-6">
		<Card title="DepEd School Form 2 (SF2) Generator" subtitle="Monthly Learner Attendance Report">
			<div class="space-y-4 text-xs">
				<div>
					<label for="sf2-month" class="block font-semibold text-body mb-1">Select Month</label>
					<select id="sf2-month" bind:value={month} class="w-full rounded-xl border border-surface-border p-2.5">
						<option value="">All Recorded Months</option>
						{#each report?.months ?? [] as m (m)}
							<option value={m}>{m}</option>
						{/each}
					</select>
				</div>

				<div>
					<label for="sf2-section" class="block font-semibold text-body mb-1">Select Grade & Section</label>
					<select id="sf2-section" bind:value={section} class="w-full rounded-xl border border-surface-border p-2.5">
						<option value="">All Sections</option>
						{#each report?.sections ?? [] as s (s)}
							<option value={s}>{s}</option>
						{/each}
					</select>
				</div>

				<div class="p-3 rounded-xl bg-surface-secondary/70 space-y-1 text-body-muted">
					<p>• Automatically applies 10-minute late thresholds</p>
					<p>• Incorporates certified admission slips and excused absences</p>
					<p>• Compiled from {report?.summary.total_sessions ?? 0} live attendance session(s)</p>
				</div>

				<Button
					variant="primary"
					class="w-full"
					disabled={loading || exporting}
					onclick={() => generateSF2(section || undefined, month || undefined)}
				>
					<AppIcon name="download" size={18} /> Compile & Download Official SF2 (CSV)
				</Button>
			</div>
		</Card>

		<Card title="Departmental Attendance Archives" subtitle="Quick exports across all sections">
			<div class="space-y-3 text-xs">
				<div class="p-3.5 rounded-xl border border-surface-border flex justify-between items-center gap-3">
					<div>
						<h4 class="font-bold text-deep-forest">All-Sections Attendance Master Summary</h4>
						<p class="text-body-muted text-[10px]">
							{report?.summary.total_records ?? 0} total records · {report?.summary.attendance_rate ?? 0}% overall rate
						</p>
					</div>
					<Button variant="outline" size="sm" disabled={exporting} onclick={() => generateSF2()}>
						Export
					</Button>
				</div>
				{#if month}
					<div class="p-3.5 rounded-xl border border-surface-border flex justify-between items-center gap-3">
						<div>
							<h4 class="font-bold text-deep-forest">Monthly Attendance Export ({month})</h4>
							<p class="text-body-muted text-[10px]">All SHS sections for {month}</p>
						</div>
						<Button variant="outline" size="sm" disabled={exporting} onclick={() => generateSF2(undefined, month)}>
							Export
						</Button>
					</div>
				{/if}
			</div>
		</Card>
	</div>
</div>
