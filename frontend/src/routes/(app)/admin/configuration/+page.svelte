<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import { addToast } from '$stores/toast';
	import api from '$lib/services/api';
	import type { InterventionLevelConfiguration } from '$types/workflow';

	interface AdviserAssignment {
		id: string;
		class_section_id: string;
		class_name: string;
		adviser_id: string;
		adviser_name: string;
	}

	interface AdviserConfiguration {
		classes: Array<{ id: string; name: string }>;
		advisers: Array<{ id: string; name: string; account_id: string }>;
		assignments: AdviserAssignment[];
	}

	const emptyLevel = (level: number): InterventionLevelConfiguration => ({
		level,
		name: '',
		description: '',
		criteria: '',
		responsible_personnel: '',
		required_activities: '',
		required_documents: '',
		follow_up_schedule: '',
		completion_requirements: '',
		escalation_conditions: '',
		is_configured: false
	});

	let levels = $state<InterventionLevelConfiguration[]>([1, 2, 3, 4].map(emptyLevel));
	let classes = $state<AdviserConfiguration['classes']>([]);
	let advisers = $state<AdviserConfiguration['advisers']>([]);
	let assignments = $state<AdviserAssignment[]>([]);
	let selectedClassId = $state('');
	let selectedAdviserId = $state('');
	let loading = $state(true);
	let loadError = $state('');
	let savingLevel = $state<number | null>(null);
	let savingAssignment = $state(false);
	let removingAssignment = $state<string | null>(null);
	let systemSettings = $state({
		late_threshold_minutes: 10,
		qr_code_expiry_minutes: 10,
		academic_year: '2026-2027',
		grading_period: '1st Semester',
		absence_referral_threshold: 2
	});
	let savingSettings = $state(false);

	async function loadLevels() {
		loading = true;
		loadError = '';
		const [levelResult, assignmentResult, settingsResult] = await Promise.all([
			api.get<InterventionLevelConfiguration[]>('/cases/intervention-levels'),
			api.get<AdviserConfiguration>('/cases/adviser-assignments'),
			api.get<typeof systemSettings>('/academics/settings')
		]);
		if (levelResult.error || assignmentResult.error) {
			loadError = levelResult.error ?? assignmentResult.error ?? 'Unable to load administrator configuration.';
		} else {
			if (settingsResult.data) {
				systemSettings = settingsResult.data;
			}
			const configured = new Map<number, InterventionLevelConfiguration>(
				(levelResult.data ?? []).map((item) => [item.level, item])
			);
			levels = [1, 2, 3, 4].map((level) => configured.get(level) ?? emptyLevel(level));
			classes = assignmentResult.data?.classes ?? [];
			advisers = assignmentResult.data?.advisers ?? [];
			assignments = assignmentResult.data?.assignments ?? [];
			selectedClassId ||= classes[0]?.id ?? '';
			selectedAdviserId ||= advisers[0]?.id ?? '';
		}
		loading = false;
	}

	async function saveLevel(level: InterventionLevelConfiguration, event: SubmitEvent) {
		event.preventDefault();
		savingLevel = level.level;
		const levelNumber = level.level;
		const configuration = {
			name: level.name,
			description: level.description,
			criteria: level.criteria,
			responsible_personnel: level.responsible_personnel,
			required_activities: level.required_activities,
			required_documents: level.required_documents,
			follow_up_schedule: level.follow_up_schedule,
			completion_requirements: level.completion_requirements,
			escalation_conditions: level.escalation_conditions
		};
		const result = await api.put(`/cases/intervention-levels/${levelNumber}`, {
			body: configuration
		});
		savingLevel = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Configuration not saved', message: result.error });
			return;
		}
		level.is_configured = true;
		addToast({
			type: 'success',
			title: `Intervention Level ${levelNumber} configured`,
			message: 'The approved school configuration is now available to Guidance.'
		});
	}

	async function addAdviserAssignment(event: SubmitEvent) {
		event.preventDefault();
		if (!selectedClassId || !selectedAdviserId) {
			addToast({ type: 'error', title: 'Select a class and adviser', message: 'Assignments must match the school-approved class roster.' });
			return;
		}
		savingAssignment = true;
		const result = await api.post<AdviserAssignment>('/cases/adviser-assignments', {
			body: { class_section_id: selectedClassId, adviser_id: selectedAdviserId }
		});
		savingAssignment = false;
		if (result.error) {
			addToast({ type: 'error', title: 'Adviser assignment not saved', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Adviser assigned', message: `${result.data?.adviser_name ?? 'The adviser'} is assigned to ${result.data?.class_name ?? 'the class'}.` });
		await loadLevels();
	}

	async function removeAdviserAssignment(assignment: AdviserAssignment) {
		removingAssignment = assignment.id;
		const result = await api.delete(`/cases/adviser-assignments/${assignment.id}`);
		removingAssignment = null;
		if (result.error) {
			addToast({ type: 'error', title: 'Adviser assignment not removed', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'Adviser assignment removed', message: `${assignment.adviser_name} was removed from ${assignment.class_name}.` });
		await loadLevels();
	}

	async function saveSystemSettings(event: SubmitEvent) {
		event.preventDefault();
		savingSettings = true;
		const result = await api.put('/academics/settings', { body: systemSettings });
		savingSettings = false;
		if (result.error) {
			addToast({ type: 'error', title: 'Settings not saved', message: result.error });
			return;
		}
		addToast({ type: 'success', title: 'System settings saved', message: 'Attendance thresholds and active academic period updated.' });
	}

	onMount(() => {
		void loadLevels();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="Intervention Level Configuration"
		subtitle="Enter school-approved criteria and procedures before Guidance can record an intervention."
	/>

	<div class="rounded-xl border border-warning/30 bg-warning/5 p-4 text-sm text-body">
		No absence thresholds or intervention requirements are assumed here. Configure these fields using the school-approved policy; unconfigured levels cannot be used in a case.
	</div>

	<Card title="Attendance &amp; Academic Term Settings" subtitle="Configure the late threshold (default 10 minutes), QR lifetime, and active academic period.">
		<form class="grid gap-4 md:grid-cols-5 text-xs" onsubmit={saveSystemSettings}>
			<Input label="Late Threshold (mins)" type="number" bind:value={systemSettings.late_threshold_minutes} required />
			<Input label="QR Expiry (mins)" type="number" bind:value={systemSettings.qr_code_expiry_minutes} required />
			<Input label="Referral Threshold" type="number" bind:value={systemSettings.absence_referral_threshold} required />
			<Input label="Academic Year" bind:value={systemSettings.academic_year} required />
			<Input label="Grading Period" bind:value={systemSettings.grading_period} required />
			<div class="md:col-span-5 flex justify-end">
				<Button type="submit" loading={savingSettings}>Save System Settings</Button>
			</div>
		</form>
	</Card>

	<Card title="Class Adviser Assignments" subtitle="Configure only assignments confirmed by the school. A class with no adviser cannot route referrals for review.">
		{#if classes.length === 0 || advisers.length === 0}
			<p class="text-sm text-body-muted">Add an active class section and adviser account before assigning a class adviser.</p>
		{:else}
			<form class="grid gap-3 md:grid-cols-[1fr_1fr_auto]" onsubmit={addAdviserAssignment}>
				<label class="text-xs font-medium">
					Class section
					<select bind:value={selectedClassId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each classes as classSection (classSection.id)}
							<option value={classSection.id}>{classSection.name}</option>
						{/each}
					</select>
				</label>
				<label class="text-xs font-medium">
					Adviser account
					<select bind:value={selectedAdviserId} class="mt-1 w-full rounded-xl border border-surface-border p-2.5">
						{#each advisers as adviser (adviser.id)}
							<option value={adviser.id}>{adviser.name} · {adviser.account_id}</option>
						{/each}
					</select>
				</label>
				<div class="flex items-end">
					<Button type="submit" loading={savingAssignment}>Add assignment</Button>
				</div>
			</form>
			{#if assignments.length}
				<div class="mt-4 divide-y divide-surface-border rounded-xl border border-surface-border">
					{#each assignments as assignment (assignment.id)}
						<div class="flex flex-wrap items-center justify-between gap-2 p-3 text-xs">
							<p><strong>{assignment.class_name}</strong> · {assignment.adviser_name}</p>
							<Button variant="outline" size="sm" loading={removingAssignment === assignment.id} onclick={() => removeAdviserAssignment(assignment)}>Remove</Button>
						</div>
					{/each}
				</div>
			{:else}
				<p class="mt-3 text-xs text-body-muted">No class adviser assignments are configured.</p>
			{/if}
		{/if}
	</Card>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadLevels}>Retry</Button>
		</div>
	{/if}

	{#if loading}
		<Card><p class="text-sm text-body-muted">Loading configured intervention levels…</p></Card>
	{:else}
		<div class="space-y-4">
			{#each levels as level (level.level)}
				<Card title={`Intervention Level ${level.level}`}>
					{#snippet headerActions()}
						<span class={`rounded-full px-2.5 py-1 text-xs font-semibold ${level.is_configured ? 'bg-success-light text-success-dark' : 'bg-warning-light text-warning-dark'}`}>
							{level.is_configured ? 'Configured' : 'Requires school configuration'}
						</span>
					{/snippet}

					<form class="grid gap-4 md:grid-cols-2" onsubmit={(event) => saveLevel(level, event)}>
						<Input label="School-approved name" bind:value={level.name} required />
						<Input label="Responsible personnel" bind:value={level.responsible_personnel} required />
						<label class="block text-sm font-medium md:col-span-2">
							Description
							<textarea bind:value={level.description} required rows="2" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<label class="block text-sm font-medium">
							Criteria
							<textarea bind:value={level.criteria} rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<label class="block text-sm font-medium">
							Required activities
							<textarea bind:value={level.required_activities} rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<label class="block text-sm font-medium">
							Required documents
							<textarea bind:value={level.required_documents} rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<label class="block text-sm font-medium">
							Follow-up schedule
							<textarea bind:value={level.follow_up_schedule} rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<label class="block text-sm font-medium">
							Completion requirements
							<textarea bind:value={level.completion_requirements} rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<label class="block text-sm font-medium">
							Escalation conditions
							<textarea bind:value={level.escalation_conditions} rows="3" class="mt-1 w-full rounded-xl border border-surface-border p-3 text-sm"></textarea>
						</label>
						<div class="md:col-span-2 flex justify-end">
							<Button type="submit" loading={savingLevel === level.level}>
								Save approved Level {level.level} configuration
							</Button>
						</div>
					</form>
				</Card>
			{/each}
		</div>
	{/if}
</div>
