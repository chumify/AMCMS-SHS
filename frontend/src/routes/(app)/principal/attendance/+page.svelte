<script lang="ts">
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';

	const monthlyTrends = [
		{ month: 'August 2026', rate: 95.2, present: 22400, late: 920, absent: 480 },
		{ month: 'September 2026', rate: 94.1, present: 21900, late: 1100, absent: 620 },
		{ month: 'October 2026', rate: 93.4, present: 21850, late: 1250, absent: 710 },
		{ month: 'November 2026 (MTD)', rate: 93.6, present: 2336, late: 94, absent: 66 }
	];
</script>

<div class="space-y-6">
	<PageHeader
		title="Attendance Analytics & Telemetry"
		subtitle="Macro-level attendance figures and compliance monitoring across SHS grade levels"
	/>

	<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
		<StatCard title="Grade 11 Attendance" value="94.1%" subtitle="620 learners" variant="primary" />
		<StatCard title="Grade 12 Attendance" value="93.1%" subtitle="628 learners" variant="sand" />
		<StatCard title="On-Time Adherence" value="94.5%" subtitle="Under 10 min cutoff" variant="success" />
		<StatCard title="Unexcused Absence Total" value="1.9%" subtitle="Well within DepEd threshold" variant="default" />
	</div>

	<Card title="Monthly Attendance Trends (Academic Year 2026–2027)">
		<div class="overflow-x-auto rounded-xl border border-surface-border">
			<table class="w-full text-left text-xs">
				<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
					<tr>
						<th class="px-4 py-3">Academic Month</th>
						<th class="px-4 py-3">Verified Present</th>
						<th class="px-4 py-3">Late (>10 min)</th>
						<th class="px-4 py-3">Absences</th>
						<th class="px-4 py-3 text-right">Attendance Rate</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-surface-border">
					{#each monthlyTrends as m}
						<tr class="hover:bg-cream/30 transition-colors">
							<td class="px-4 py-3 font-semibold text-deep-forest">{m.month}</td>
							<td class="px-4 py-3 text-success-dark font-semibold">{m.present.toLocaleString()}</td>
							<td class="px-4 py-3 text-warning-dark font-semibold">{m.late.toLocaleString()}</td>
							<td class="px-4 py-3 text-error-dark font-semibold">{m.absent.toLocaleString()}</td>
							<td class="px-4 py-3 text-right">
								<Badge variant="primary" size="sm">{m.rate}%</Badge>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</Card>
</div>

