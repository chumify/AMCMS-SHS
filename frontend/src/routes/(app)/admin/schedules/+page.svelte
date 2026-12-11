<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface ScheduleRow {
		id: string;
		teacher_id: string;
		teacher_name: string;
		class_section_id: string;
		class_name: string;
		subject_id: string;
		subject_code: string;
		subject_name: string;
		academic_year: string;
		grading_period: string;
	}

	interface ScheduleResponse {
		schedules: ScheduleRow[];
		teachers: Array<{ id: string; name: string; account_id: string }>;
		sections: Array<{ id: string; name: string }>;
		subjects: Array<{ id: string; code: string; name: string }>;
	}

	let data = $state<ScheduleResponse>({ schedules: [], teachers: [], sections: [], subjects: [] });
	let selectedTeacherId = $state('');
	let selectedSectionId = $state('');
	let selectedSubjectId = $state('');
	let academicYear = $state('2026-2027');
	let gradingPeriod = $state('1st Semester');
	let loading = $state(true);
	let saving = $state(false);

	async function loadSchedules() {
		loading = true;
		const res = await api.get<ScheduleResponse>('/academics/schedules');
		if (res.data) {
			data = res.data;
			selectedTeacherId ||= data.teachers[0]?.id ?? '';
			selectedSectionId ||= data.sections[0]?.id ?? '';
			selectedSubjectId ||= data.subjects[0]?.id ?? '';
		}
		loading = false;
	}

	async function assignSchedule(e: Event) {
		e.preventDefault();
		if (!selectedTeacherId || !selectedSectionId || !selectedSubjectId) return;
		saving = true;
		const res = await api.post('/academics/schedules', {
			body: {
				teacher_id: selectedTeacherId,
				class_section_id: selectedSectionId,
				subject_id: selectedSubjectId,
				academic_year: academicYear,
				grading_period: gradingPeriod
			}
		});
		saving = false;
		if (res.error) {
			addToast({ type: 'error', title: 'Schedule not assigned', message: res.error });
			return;
		}
		addToast({ type: 'success', title: 'Schedule assigned', message: 'Subject Teacher can now run QR sessions for this class.' });
		await loadSchedules();
	}

	async function removeSchedule(id: string) {
		const res = await api.delete(`/academics/schedules/${id}`);
		if (res.error) {
			addToast({ type: 'error', title: 'Removal failed', message: res.error });
			return;
		}
		addToast({ type: 'info', title: 'Schedule removed', message: 'Teacher class load removed.' });
		await loadSchedules();
	}

	onMount(() => {
		void loadSchedules();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Schedule Management"
		subtitle="Assign Subject Teachers, sections, and subjects so QR attendance sessions validate against active class loads."
	/>

	<Card title="Assign Subject Teacher Schedule">
		{#if data.teachers.length === 0 || data.sections.length === 0 || data.subjects.length === 0}
			<p class="text-sm text-body-muted">Ensure active Subject Teacher accounts, sections, and subjects are configured first.</p>
		{:else}
			<form class="grid grid-cols-1 gap-3 md:grid-cols-3 text-xs" onsubmit={assignSchedule}>
				<label class="font-medium">
					Subject Teacher
					<select bind:value={selectedTeacherId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each data.teachers as t (t.id)}
							<option value={t.id}>{t.name} ({t.account_id})</option>
						{/each}
					</select>
				</label>
				<label class="font-medium">
					Class Section
					<select bind:value={selectedSectionId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each data.sections as s (s.id)}
							<option value={s.id}>{s.name}</option>
						{/each}
					</select>
				</label>
				<label class="font-medium">
					Subject
					<select bind:value={selectedSubjectId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each data.subjects as sub (sub.id)}
							<option value={sub.id}>{sub.code} · {sub.name}</option>
						{/each}
					</select>
				</label>
				<Input label="Academic Year" bind:value={academicYear} required />
				<Input label="Grading Period" bind:value={gradingPeriod} required />
				<div class="flex items-end">
					<Button type="submit" variant="primary" class="w-full" loading={saving}>Assign Schedule</Button>
				</div>
			</form>
		{/if}
	</Card>

	<Card title={`Active Class Schedules (${data.schedules.length})`}>
		{#if loading}
			<p class="text-sm text-body-muted">Loading class schedules…</p>
		{:else if data.schedules.length === 0}
			<p class="text-sm text-body-muted">No class schedules assigned yet.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Subject</th>
							<th class="px-4 py-3">Section</th>
							<th class="px-4 py-3">Assigned Teacher</th>
							<th class="px-4 py-3">Term</th>
							<th class="px-4 py-3 text-right">Action</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each data.schedules as row (row.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">{row.subject_code} · {row.subject_name}</td>
								<td class="px-4 py-3">{row.class_name}</td>
								<td class="px-4 py-3">{row.teacher_name}</td>
								<td class="px-4 py-3 text-body-muted">{row.academic_year} · {row.grading_period}</td>
								<td class="px-4 py-3 text-right">
									<Button size="sm" variant="outline" onclick={() => removeSchedule(row.id)}>Remove</Button>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
