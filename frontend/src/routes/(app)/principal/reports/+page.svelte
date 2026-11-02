<script lang="ts">
	import AppIcon from '$components/ui/AppIcon.svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';

	const reports = [
		{ title: 'SHS Department Attendance Master Report', description: 'Comprehensive monthly breakdown for DepEd Regional Office compliance.', period: 'October 2026' },
		{ title: 'Early Intervention & Drop-Out Prevention Audit', description: 'Institutional case resolution rates across Levels 1 to 4.', period: 'Semester 1' },
		{ title: 'Faculty QR Attendance Session Compliance', description: 'Percentage of scheduled class periods validated through digital QR monitoring.', period: 'Academic Year 2026-2027' }
	];
</script>

<div class="space-y-6">
	<PageHeader
		title="Executive Reports & Governance"
		subtitle="Official administrative reports and DepEd Senior High School telemetry"
	/>

	<div class="grid grid-cols-1 md:grid-cols-3 gap-5">
		{#each reports as r}
			<Card hover>
				<div class="space-y-3">
					<span class="text-[10px] px-2 py-0.5 rounded-full bg-primary-100 text-primary-700 font-bold uppercase">{r.period}</span>
					<h3 class="font-heading font-bold text-sm text-deep-forest">{r.title}</h3>
					<p class="text-xs text-body-muted leading-relaxed">{r.description}</p>
					<div class="pt-2">
						<Button variant="primary" size="sm" class="w-full">
							<AppIcon name="download" size={18} /> Download Executive Summary
						</Button>
					</div>
				</div>
			</Card>
		{/each}
	</div>
</div>

