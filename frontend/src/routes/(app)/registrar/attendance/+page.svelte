<script lang="ts">
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';

	const attendanceLogs = [
		{ date: 'Nov 02, 2026', grade: 'Grade 12', strand: 'STEM', enrolled: 184, present: 176, late: 5, absent: 3, rate: '98.3%' },
		{ date: 'Nov 02, 2026', grade: 'Grade 12', strand: 'ABM', enrolled: 142, present: 133, late: 6, absent: 3, rate: '97.8%' },
		{ date: 'Nov 02, 2026', grade: 'Grade 12', strand: 'HUMSS', enrolled: 160, present: 152, late: 4, absent: 4, rate: '97.5%' },
		{ date: 'Nov 02, 2026', grade: 'Grade 11', strand: 'STEM', enrolled: 195, present: 184, late: 8, absent: 3, rate: '98.4%' }
	];
</script>

<div class="space-y-6">
	<PageHeader
		title="School-Wide Attendance Logs"
		subtitle="Comprehensive daily records submitted from all Senior High School QR check-in sessions"
	/>

	<Card title="Department Attendance Summary">
		<div class="overflow-x-auto rounded-xl border border-surface-border">
			<table class="w-full text-left text-xs">
				<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
					<tr>
						<th class="px-4 py-3">Date</th>
						<th class="px-4 py-3">Grade Level & Strand</th>
						<th class="px-4 py-3">Enrolled</th>
						<th class="px-4 py-3">Present</th>
						<th class="px-4 py-3">Late (10+ min)</th>
						<th class="px-4 py-3">Absences</th>
						<th class="px-4 py-3 text-right">Attendance Rate</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-surface-border">
					{#each attendanceLogs as log}
						<tr class="hover:bg-cream/30 transition-colors">
							<td class="px-4 py-3 font-semibold text-deep-forest">{log.date}</td>
							<td class="px-4 py-3 font-bold text-primary">{log.grade} - {log.strand}</td>
							<td class="px-4 py-3 text-body-muted">{log.enrolled}</td>
							<td class="px-4 py-3 text-success-dark font-semibold">{log.present}</td>
							<td class="px-4 py-3 text-warning-dark font-semibold">{log.late}</td>
							<td class="px-4 py-3 text-error-dark font-semibold">{log.absent}</td>
							<td class="px-4 py-3 text-right">
								<Badge variant="primary" size="sm">{log.rate}</Badge>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</Card>
</div>

