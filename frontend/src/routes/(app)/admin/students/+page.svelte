<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';

	interface StudentAccount {
		id: string;
		account_id: string;
		email: string;
		first_name: string;
		last_name: string;
		role: string;
		is_active: boolean;
		student_id_number?: string | null;
		grade_level?: string | null;
		section?: string | null;
		strand?: string | null;
	}

	interface EnrollmentItem {
		id: string;
		student_id: string;
		student_name: string;
		account_id: string;
		class_name: string;
		subject_name: string;
		academic_year: string;
		grading_period: string;
	}

	interface SectionOption {
		id: string;
		name: string;
	}

	interface SubjectOption {
		id: string;
		code: string;
		name: string;
	}

	let students = $state<StudentAccount[]>([]);
	let enrollments = $state<EnrollmentItem[]>([]);
	let sections = $state<SectionOption[]>([]);
	let subjects = $state<SubjectOption[]>([]);
	let searchQuery = $state('');
	let selectedStudentId = $state('');
	let selectedSectionId = $state('');
	let selectedSubjectId = $state('');
	let academicYear = $state('2026-2027');
	let gradingPeriod = $state('1st Semester');
	let loading = $state(true);
	let saving = $state(false);

	let filteredStudents = $derived(
		students.filter(
			(s) =>
				`${s.first_name} ${s.last_name}`.toLowerCase().includes(searchQuery.toLowerCase()) ||
				s.account_id.toLowerCase().includes(searchQuery.toLowerCase())
		)
	);

	async function loadData() {
		loading = true;
		const [usersRes, enrollRes, secRes, subjRes] = await Promise.all([
			api.get<StudentAccount[]>('/users/'),
			api.get<EnrollmentItem[]>('/academics/enrollments'),
			api.get<SectionOption[]>('/academics/sections'),
			api.get<SubjectOption[]>('/academics/subjects')
		]);
		students = (usersRes.data ?? []).filter((u) => u.role === 'student');
		enrollments = enrollRes.data ?? [];
		sections = secRes.data ?? [];
		subjects = subjRes.data ?? [];
		selectedStudentId ||= students[0]?.id ?? '';
		selectedSectionId ||= sections[0]?.id ?? '';
		selectedSubjectId ||= subjects[0]?.id ?? '';
		loading = false;
	}

	async function enrollStudent(e: Event) {
		e.preventDefault();
		if (!selectedStudentId || !selectedSectionId || !selectedSubjectId) return;
		saving = true;
		const res = await api.post('/academics/enrollments', {
			body: {
				student_id: selectedStudentId,
				class_section_id: selectedSectionId,
				subject_id: selectedSubjectId,
				academic_year: academicYear,
				grading_period: gradingPeriod
			}
		});
		saving = false;
		if (res.error) {
			addToast({ type: 'error', title: 'Enrollment failed', message: res.error });
			return;
		}
		addToast({ type: 'success', title: 'Student enrolled', message: 'Enrollment added to section subject roster.' });
		await loadData();
	}

	async function removeEnrollment(id: string) {
		const res = await api.delete(`/academics/enrollments/${id}`);
		if (res.error) {
			addToast({ type: 'error', title: 'Removal failed', message: res.error });
			return;
		}
		addToast({ type: 'info', title: 'Enrollment removed', message: 'Student dropped from subject load.' });
		await loadData();
	}

	onMount(() => {
		void loadData();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Student Management"
		subtitle="Manage student directory records, grade levels, strands, and subject enrollments."
	>
		{#snippet actions()}
			<a href="/admin/users" class="btn btn-outline text-xs">Add Student in User Management →</a>
		{/snippet}
	</PageHeader>

	<Card title="Enroll Student in Section &amp; Subject" subtitle="Required so the student appears in Subject Teacher QR scanning sessions.">
		{#if students.length === 0 || sections.length === 0 || subjects.length === 0}
			<p class="text-sm text-body-muted">Ensure at least one student, section, and subject exist first.</p>
		{:else}
			<form class="grid grid-cols-1 gap-3 md:grid-cols-4 text-xs" onsubmit={enrollStudent}>
				<label class="font-medium">
					Student
					<select bind:value={selectedStudentId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each students as st (st.id)}
							<option value={st.id}>{st.first_name} {st.last_name} ({st.account_id})</option>
						{/each}
					</select>
				</label>
				<label class="font-medium">
					Section
					<select bind:value={selectedSectionId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each sections as sec (sec.id)}
							<option value={sec.id}>{sec.name}</option>
						{/each}
					</select>
				</label>
				<label class="font-medium">
					Subject
					<select bind:value={selectedSubjectId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each subjects as sub (sub.id)}
							<option value={sub.id}>{sub.code} · {sub.name}</option>
						{/each}
					</select>
				</label>
				<div class="flex items-end">
					<Button type="submit" class="w-full" loading={saving}>Enroll Student</Button>
				</div>
			</form>
		{/if}
	</Card>

	<Card title={`Enrolled SHS Students (${filteredStudents.length})`}>
		<div class="mb-4">
			<input
				type="text"
				placeholder="Search by student name or LRN / Account ID..."
				bind:value={searchQuery}
				class="w-full rounded-xl border border-surface-border px-4 py-2 text-xs sm:max-w-md"
			/>
		</div>

		{#if loading}
			<p class="text-sm text-body-muted">Loading student records…</p>
		{:else if filteredStudents.length === 0}
			<p class="text-sm text-body-muted">No student records match your search.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student Name</th>
							<th class="px-4 py-3">Student ID / LRN</th>
							<th class="px-4 py-3">Grade &amp; Strand</th>
							<th class="px-4 py-3">Section</th>
							<th class="px-4 py-3 text-right">Status</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filteredStudents as st (st.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">{st.first_name} {st.last_name}</td>
								<td class="px-4 py-3 font-mono">{st.student_id_number ?? st.account_id}</td>
								<td class="px-4 py-3">Grade {st.grade_level ?? '—'} · {st.strand ?? '—'}</td>
								<td class="px-4 py-3">{st.section ?? '—'}</td>
								<td class="px-4 py-3 text-right">
									<Badge variant={st.is_active ? 'success' : 'error'} size="sm">
										{st.is_active ? 'Enrolled' : 'Inactive'}
									</Badge>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>

	<Card title={`Active Subject Enrollments (${enrollments.length})`}>
		{#if enrollments.length === 0}
			<p class="text-sm text-body-muted">No active subject enrollments.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Student</th>
							<th class="px-4 py-3">Section</th>
							<th class="px-4 py-3">Subject</th>
							<th class="px-4 py-3">Period</th>
							<th class="px-4 py-3 text-right">Action</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each enrollments as enr (enr.id)}
							<tr>
								<td class="px-4 py-3 font-semibold">{enr.student_name} <span class="font-mono text-body-muted">({enr.account_id})</span></td>
								<td class="px-4 py-3">{enr.class_name}</td>
								<td class="px-4 py-3">{enr.subject_name}</td>
								<td class="px-4 py-3 text-body-muted">{enr.academic_year} · {enr.grading_period}</td>
								<td class="px-4 py-3 text-right">
									<Button size="sm" variant="outline" onclick={() => removeEnrollment(enr.id)}>Remove</Button>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>
