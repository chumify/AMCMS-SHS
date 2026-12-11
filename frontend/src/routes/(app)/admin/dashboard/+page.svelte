<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';
	import type { AuditLogEntry } from '$types/workflow';

	interface UserAccount {
		id: string;
		role: string;
		is_active: boolean;
	}

	const roleDisplay: Record<string, { label: string; icon: string }> = {
		student: { label: 'Students', icon: 'student' },
		teacher: { label: 'Subject Teachers', icon: 'userSettings' },
		adviser: { label: 'Class Advisers', icon: 'users' },
		guidance: { label: 'Guidance Personnel', icon: 'shield' },
		registrar: { label: 'Registrar Staff', icon: 'folder' },
		principal: { label: 'Principals', icon: 'building' },
		admin: { label: 'System Administrators', icon: 'settings' }
	};

	let accounts = $state<UserAccount[]>([]);
	let sectionCount = $state(0);
	let subjectCount = $state(0);
	let scheduleCount = $state(0);
	let auditEntries = $state<AuditLogEntry[]>([]);
	let loading = $state(true);
	let loadError = $state('');

	let userDistribution = $derived.by(() => {
		const counts = new Map<string, number>();
		for (const account of accounts) counts.set(account.role, (counts.get(account.role) ?? 0) + 1);
		return Object.entries(roleDisplay).map(([role, display]) => ({
			role: display.label,
			count: counts.get(role) ?? 0,
			icon: display.icon
		}));
	});

	async function loadDashboard() {
		loading = true;
		loadError = '';
		const [usersRes, secRes, subjRes, schedRes, auditRes] = await Promise.all([
			api.get<UserAccount[]>('/users/'),
			api.get<Array<{ id: string }>>('/academics/sections'),
			api.get<Array<{ id: string }>>('/academics/subjects'),
			api.get<{ schedules: Array<{ id: string }> }>('/academics/schedules'),
			api.get<AuditLogEntry[]>('/audit-logs/', { params: { limit: 6 } })
		]);
		if (usersRes.error || auditRes.error) {
			loadError = usersRes.error ?? auditRes.error ?? 'Unable to load system overview.';
		} else {
			accounts = usersRes.data ?? [];
			sectionCount = secRes.data?.length ?? 0;
			subjectCount = subjRes.data?.length ?? 0;
			scheduleCount = schedRes.data?.schedules.length ?? 0;
			auditEntries = auditRes.data ?? [];
		}
		loading = false;
	}

	onMount(() => {
		void loadDashboard();
	});
</script>

<div class="space-y-6">
	<div class="rounded-3xl bg-deep-forest text-cream p-6 md:p-8 shadow-card flex flex-col md:flex-row md:items-center md:justify-between gap-4">
		<div>
			<span class="text-xs font-semibold px-2.5 py-1 rounded-full bg-white/15 text-sand uppercase tracking-wider">
				Registrar &amp; System Administrator Portal
			</span>
			<h1 class="font-heading text-2xl md:text-3xl font-extrabold text-white mt-2">
				School Data &amp; System Administration
			</h1>
			<p class="text-xs md:text-sm text-cream/75 mt-1">
				Welcome, {$user?.first_name}. Manage provisioned accounts, students, sections, subjects, schedules, and system settings.
			</p>
		</div>

		<div class="flex flex-wrap gap-2">
			<a href="/admin/schedules" class="btn btn-primary text-xs">
				<AppIcon name="calendar" size={16} /> Manage Schedules
			</a>
			<a href="/admin/configuration" class="btn btn-outline text-xs bg-white/10 text-white border-white/20 hover:bg-white/20">
				<AppIcon name="settings" size={16} /> System Settings
			</a>
		</div>
	</div>

	<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
		<StatCard title="Provisioned Accounts" value={loading ? '—' : accounts.length} subtitle={`${accounts.filter((a) => a.is_active).length} active`} variant="primary" />
		<StatCard title="Class Sections" value={loading ? '—' : sectionCount} subtitle="SHS strands & sections" variant="success" />
		<StatCard title="Subjects Catalog" value={loading ? '—' : subjectCount} subtitle="Active curriculum" variant="default" />
		<StatCard title="Teacher Schedules" value={loading ? '—' : scheduleCount} subtitle="Class-subject loads" variant="sand" />
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadDashboard}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
		<div class="lg:col-span-2 space-y-4">
			<Card title="Provisioned Accounts by Role" subtitle="School-provisioned accounts across all six AMCMS portals">
				{#snippet headerActions()}
					<a href="/admin/users" class="text-xs font-semibold text-primary hover:underline">
						User Management →
					</a>
				{/snippet}

				<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
					{#each userDistribution as ud}
						<div class="p-3.5 rounded-xl border border-surface-border bg-surface-secondary/50 flex items-center justify-between">
							<div class="flex items-center gap-3">
								<AppIcon name={ud.icon} size={22} />
								<div>
									<h4 class="font-heading font-semibold text-xs text-deep-forest">{ud.role}</h4>
									<p class="text-[10px] text-body-muted">Provisioned accounts</p>
								</div>
							</div>
							<span class="font-heading font-bold text-sm text-deep-forest">{ud.count}</span>
						</div>
					{/each}
				</div>
			</Card>
		</div>

		<Card title="Recent System Logs" subtitle="Audited administrative and workflow activity">
			{#snippet headerActions()}
				<a href="/admin/audit-logs" class="text-xs font-semibold text-primary hover:underline">
					System Logs →
				</a>
			{/snippet}

			{#if auditEntries.length === 0}
				<p class="text-xs text-body-muted">No system activity recorded yet.</p>
			{:else}
				<div class="space-y-2.5 text-xs">
					{#each auditEntries as entry (entry.id)}
						<div class="rounded-xl border border-surface-border bg-surface-secondary/40 p-2.5">
							<p class="font-semibold text-deep-forest">{entry.action.replaceAll('_', ' ')}</p>
							<p class="text-[11px] text-body-muted">{entry.actor_name} · {new Date(entry.created_at).toLocaleString()}</p>
						</div>
					{/each}
				</div>
			{/if}
		</Card>
	</div>
</div>
