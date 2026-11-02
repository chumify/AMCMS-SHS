<script lang="ts">
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Badge from '$components/ui/Badge.svelte';

	const subjectAverages = [
		{ subject: 'Practical Research 2', rate: 94.7, present: 36, late: 2, absent: 0 },
		{ subject: 'General Physics 2', rate: 92.1, present: 35, late: 1, absent: 2 },
		{ subject: 'Disaster Readiness', rate: 91.5, present: 34, late: 3, absent: 1 },
		{ subject: 'Contemporary Arts', rate: 97.4, present: 37, late: 1, absent: 0 },
		{ subject: 'PE and Health 4', rate: 98.2, present: 38, late: 0, absent: 0 }
	];
</script>

<div class="space-y-6">
	<PageHeader
		title="Class Attendance Analytics"
		subtitle="Grade 12 - STEM Diamond • Cross-subject attendance trends and statistics"
	/>

	<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
		<StatCard title="Overall Attendance" value="94.2%" subtitle="Target: >90%" variant="primary" />
		<StatCard title="On-Time Rate" value="91.0%" subtitle="Within 10 min window" variant="success" />
		<StatCard title="Average Tardiness" value="4.8%" subtitle="Late arrivals" variant="warning" />
		<StatCard title="Chronic Absenteeism" value="5.2%" subtitle="2 students at risk" variant="default" />
	</div>

	<Card title="Attendance Rates Across Assigned Subjects">
		<div class="space-y-4">
			{#each subjectAverages as sa}
				<div class="space-y-1.5 p-3 rounded-xl hover:bg-cream/30 transition-colors">
					<div class="flex items-center justify-between text-xs">
						<span class="font-bold text-deep-forest">{sa.subject}</span>
						<span class="font-mono font-bold {sa.rate >= 90 ? 'text-success-dark' : 'text-warning-dark'}">{sa.rate}%</span>
					</div>
					<div class="w-full h-2 rounded-full bg-surface-secondary overflow-hidden">
						<div
							class="h-full rounded-full {sa.rate >= 95 ? 'bg-primary' : sa.rate >= 90 ? 'bg-sand' : 'bg-burnt'}"
							style="width: {sa.rate}%"
						></div>
					</div>
					<div class="flex justify-between text-[11px] text-body-muted pt-0.5">
						<span>Present: {sa.present}</span>
						<span>Late: {sa.late}</span>
						<span>Absent: {sa.absent}</span>
					</div>
				</div>
			{/each}
		</div>
	</Card>
</div>

