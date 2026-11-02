<script lang="ts">
	import { onMount } from 'svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { user } from '$stores/auth';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import StatCard from '$components/ui/StatCard.svelte';
	import Button from '$components/ui/Button.svelte';
	import api from '$services/api';
	import type { AuditLogEntry } from '$types/workflow';

	interface UserAccount {
		id: string;
		role: string;
		is_active: boolean;
		email_verified: boolean;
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
		const [usersResponse, auditResponse] = await Promise.all([
			api.get<UserAccount[]>('/users/'),
			api.get<AuditLogEntry[]>('/audit-logs/', { params: { limit: 5 } })
		]);
		if (usersResponse.error || auditResponse.error) {
			loadError = usersResponse.error ?? auditResponse.error ?? 'Unable to load system overview.';
		} else {
			accounts = usersResponse.data ?? [];
			auditEntries = auditResponse.data ?? [];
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
			<span class="text-xs font-semibold px-2.5 py-1 rounded-full bg-primary/40 text-sand uppercase tracking-wider">
				AMCMS Core Infrastructure • Administrator Portal
			</span>
			<h1 class="font-heading text-2xl md:text-3xl font-extrabold text-white mt-2">
				System Health & Administration
			</h1>
			<p class="text-xs md:text-sm text-cream/70 mt-1">
				Welcome, {$user?.first_name}. User accounts, institutional security parameters, and audit controls.
			</p>
		</div>

		<div>
			<a href="/admin/configuration" class="btn btn-primary text-xs">
				<span><AppIcon name="settings" size={18} /></span> System Parameters
			</a>
		</div>
	</div>

	<div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
		<StatCard title="Total Accounts" value={loading ? '—' : accounts.length} subtitle="Returned by the account directory" variant="primary" />
		<StatCard title="Active Accounts" value={loading ? '—' : accounts.filter((account) => account.is_active).length} subtitle="Currently enabled" variant="success" />
		<StatCard title="Unverified Emails" value={loading ? '—' : accounts.filter((account) => !account.email_verified).length} subtitle="Account directory status" variant="default" />
		<StatCard title="Recent Audit Entries" value={loading ? '—' : auditEntries.length} subtitle="Latest entries loaded" variant="sand" />
	</div>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadDashboard}>Retry</Button>
		</div>
	{/if}

	<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
		<div class="lg:col-span-2 space-y-4">
			<Card title="Provisioned User Accounts by Role" subtitle="Institutional Role-Based Access Control (RBAC)">
				{#snippet headerActions()}
					<a href="/admin/users" class="text-xs font-semibold text-primary hover:underline">
						User Manager →
					</a>
				{/snippet}

				<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
					{#each userDistribution as ud}
						<div class="p-3.5 rounded-xl border border-surface-border bg-surface-secondary/50 flex items-center justify-between">
							<div class="flex items-center gap-3">
								<AppIcon name={ud.icon} size={22} />
								<div>
									<h4 class="font-heading font-semibold text-xs text-deep-forest">{ud.role}</h4>
									<p class="text-[10px] text-body-muted">Accounts in directory</p>
								</div>
							</div>
							<span class="font-heading font-bold text-sm text-deep-forest">{ud.count}</span>
						</div>
					{/each}
				</div>
			</Card>
		</div>

		<Card title="Recent Security & Audit Events" subtitle="Latest recorded audit actions">
			{#snippet headerActions()}
				<a href="/admin/audit-logs" class="text-xs font-semibold text-primary hover:underline">
					Full Log →
				</a>
			{/snippet}

			<div class="space-y-3 text-xs">
				{#if loading}
					<p class="text-body-muted">Loading audit events…</p>
				{:else if auditEntries.length === 0}
					<p class="text-body-muted">No audit entries are available.</p>
				{:else}
				{#each auditEntries as aud (aud.id)}
					<div class="p-2.5 rounded-lg border border-surface-border space-y-0.5">
						<div class="flex justify-between font-semibold text-deep-forest">
							<span>{aud.action.replaceAll('_', ' ')}</span>
							<span class="text-[10px] text-body-muted font-normal">{new Date(aud.created_at).toLocaleString()}</span>
						</div>
						<p class="text-[11px] text-body-muted">{aud.actor_name} • {aud.actor_role}</p>
					</div>
				{/each}
				{/if}
			</div>
		</Card>
	</div>
</div>
