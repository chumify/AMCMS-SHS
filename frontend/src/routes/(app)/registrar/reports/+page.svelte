<script lang="ts">
	import AppIcon from '$components/ui/AppIcon.svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';

	let month = $state('October 2026');
	let section = $state('Grade 12 - STEM Diamond');

	function generateSF2() {
		addToast({
			type: 'success',
			title: 'School Form 2 Generated',
			message: `DepEd Form SF2 for ${section} (${month}) has been compiled and is ready for export.`
		});
	}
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
						<option>October 2026</option>
						<option>November 2026</option>
						<option>September 2026</option>
					</select>
				</div>

				<div>
					<label for="sf2-section" class="block font-semibold text-body mb-1">Select Grade & Section</label>
					<select id="sf2-section" bind:value={section} class="w-full rounded-xl border border-surface-border p-2.5">
						<option>Grade 12 - STEM Diamond</option>
						<option>Grade 12 - STEM Emerald</option>
						<option>Grade 11 - ABM Topaz</option>
						<option>Grade 11 - HUMSS Pearl</option>
					</select>
				</div>

				<div class="p-3 rounded-xl bg-surface-secondary/70 space-y-1 text-body-muted">
					<p>• Automatically applies 10-minute late thresholds</p>
					<p>• Incorporates certified admission slips and excused absences</p>
					<p>• Compliant with DepEd Order No. 54 s. 2016 standards</p>
				</div>

				<Button variant="primary" class="w-full" onclick={generateSF2}>
					<AppIcon name="download" size={18} /> Compile & Download Official SF2 (Excel / PDF)
				</Button>
			</div>
		</Card>

		<Card title="Quarterly Institutional Summaries" subtitle="Administrative archives">
			<div class="space-y-3 text-xs">
				<div class="p-3.5 rounded-xl border border-surface-border flex justify-between items-center">
					<div>
						<h4 class="font-bold text-deep-forest">Q1 Attendance Master Summary</h4>
						<p class="text-body-muted text-[10px]">All SHS Strands • Finalized Oct 2026</p>
					</div>
					<Button variant="outline" size="sm">Export</Button>
				</div>
				<div class="p-3.5 rounded-xl border border-surface-border flex justify-between items-center">
					<div>
						<h4 class="font-bold text-deep-forest">Chronic Absenteeism Annual Audit</h4>
						<p class="text-body-muted text-[10px]">Intervention and Drop-out Prevention Records</p>
					</div>
					<Button variant="outline" size="sm">Export</Button>
				</div>
			</div>
		</Card>
	</div>
</div>

