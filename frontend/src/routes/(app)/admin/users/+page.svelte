<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import Input from '$components/ui/Input.svelte';
	import Modal from '$components/ui/Modal.svelte';
	import api from '$lib/services/api';
	import { addToast } from '$stores/toast';
	import { user as currentUser } from '$stores/auth';

	interface UserAccount {
		id: string;
		account_id: string;
		email: string;
		first_name: string;
		last_name: string;
		honorific: string | null;
		role: string;
		is_active: boolean;
		email_verified: boolean;
		grade_level?: string | null;
		section?: string | null;
		strand?: string | null;
		department?: string | null;
	}

	let users = $state<UserAccount[]>([]);
	let searchQuery = $state('');
	let roleFilter = $state('all');
	let loading = $state(true);
	let loadError = $state('');

	let modalOpen = $state(false);
	let editingUser = $state<UserAccount | null>(null);
	let saving = $state(false);

	let formAccountId = $state('');
	let formEmail = $state('');
	let formFirstName = $state('');
	let formLastName = $state('');
	let formHonorific = $state('');
	let formRole = $state('student');
	let formPassword = $state('Password123!');
	let formGrade = $state('12');
	let formSection = $state('STEM Alpha');
	let formStrand = $state('STEM');
	let formDepartment = $state('');

	let filteredUsers = $derived(
		users.filter((u) => {
			const matchesRole = roleFilter === 'all' || u.role === roleFilter;
			const q = searchQuery.trim().toLowerCase();
			const matchesQuery =
				!q ||
				`${u.first_name} ${u.last_name}`.toLowerCase().includes(q) ||
				u.account_id.toLowerCase().includes(q) ||
				u.email.toLowerCase().includes(q);
			return matchesRole && matchesQuery;
		})
	);

	async function loadUsers() {
		loading = true;
		loadError = '';
		const result = await api.get<UserAccount[]>('/users/');
		if (result.error) {
			loadError = result.error;
		} else {
			users = result.data ?? [];
		}
		loading = false;
	}

	function openCreateModal() {
		editingUser = null;
		formAccountId = '';
		formEmail = '';
		formFirstName = '';
		formLastName = '';
		formHonorific = '';
		formRole = 'student';
		formPassword = 'Password123!';
		formGrade = '12';
		formSection = 'STEM Alpha';
		formStrand = 'STEM';
		formDepartment = '';
		modalOpen = true;
	}

	function openEditModal(account: UserAccount) {
		editingUser = account;
		formAccountId = account.account_id;
		formEmail = account.email;
		formFirstName = account.first_name;
		formLastName = account.last_name;
		formHonorific = account.honorific ?? '';
		formRole = account.role;
		formGrade = account.grade_level ?? '12';
		formSection = account.section ?? 'STEM Alpha';
		formStrand = account.strand ?? 'STEM';
		formDepartment = account.department ?? '';
		modalOpen = true;
	}

	async function saveUser(e: Event) {
		e.preventDefault();
		saving = true;
		if (editingUser) {
			const res = await api.put<UserAccount>(`/users/${editingUser.id}`, {
				body: {
					account_id: formAccountId.trim(),
					email: formEmail.trim(),
					first_name: formFirstName.trim(),
					last_name: formLastName.trim(),
					honorific: formHonorific.trim() || null,
					role: formRole,
					grade_level: formRole === 'student' ? formGrade : null,
					section: formRole === 'student' ? formSection : null,
					strand: formRole === 'student' ? formStrand : null,
					department: ['teacher', 'adviser'].includes(formRole) ? formDepartment : null
				}
			});
			saving = false;
			if (res.error) {
				addToast({ type: 'error', title: 'Update failed', message: res.error });
				return;
			}
			addToast({ type: 'success', title: 'Account updated', message: `${formFirstName} ${formLastName} updated.` });
		} else {
			const res = await api.post<UserAccount>('/users/', {
				body: {
					account_id: formAccountId.trim(),
					email: formEmail.trim(),
					first_name: formFirstName.trim(),
					last_name: formLastName.trim(),
					honorific: formHonorific.trim() || null,
					role: formRole,
					password: formPassword,
					grade_level: formRole === 'student' ? formGrade : null,
					section: formRole === 'student' ? formSection : null,
					strand: formRole === 'student' ? formStrand : null,
					department: ['teacher', 'adviser'].includes(formRole) ? formDepartment : null
				}
			});
			saving = false;
			if (res.error) {
				addToast({ type: 'error', title: 'Creation failed', message: res.error });
				return;
			}
			addToast({ type: 'success', title: 'User provisioned', message: `Account ${formAccountId.toUpperCase()} created.` });
		}
		modalOpen = false;
		await loadUsers();
	}

	async function toggleActive(account: UserAccount) {
		const res = await api.put(`/users/${account.id}`, {
			body: { is_active: !account.is_active }
		});
		if (res.error) {
			addToast({ type: 'error', title: 'Status change failed', message: res.error });
			return;
		}
		addToast({
			type: 'success',
			title: account.is_active ? 'Account deactivated' : 'Account activated',
			message: `${account.first_name} ${account.last_name} is now ${account.is_active ? 'inactive' : 'active'}.`
		});
		await loadUsers();
	}

	async function resetPassword(account: UserAccount) {
		const res = await api.post(`/users/${account.id}/reset-password`, {
			body: { new_password: 'Password123!' }
		});
		if (res.error) {
			addToast({ type: 'error', title: 'Reset failed', message: res.error });
			return;
		}
		addToast({
			type: 'info',
			title: 'Password reset',
			message: `${account.account_id} reset to temporary password and flagged for change on next login.`
		});
	}

	onMount(() => {
		void loadUsers();
	});
</script>

<div class="space-y-6">
	<PageHeader
		title="User Management & RBAC"
		subtitle="Create, update, activate, deactivate, and assign roles to school-provisioned accounts."
	>
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={loadUsers}>Refresh</Button>
			<Button variant="primary" size="sm" onclick={openCreateModal}>+ Provision Account</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={loadUsers}>Retry</Button>
		</div>
	{/if}

	<Card title={`${filteredUsers.length} provisioned accounts`}>
		<div class="mb-4 flex flex-col gap-3 sm:flex-row">
			<input
				type="text"
				placeholder="Search by name, Account ID, or email..."
				bind:value={searchQuery}
				class="flex-1 rounded-xl border border-surface-border px-4 py-2 text-xs"
			/>
			<select bind:value={roleFilter} class="rounded-xl border border-surface-border px-3 py-2 text-xs">
				<option value="all">All Roles</option>
				<option value="student">Student</option>
				<option value="teacher">Subject Teacher</option>
				<option value="adviser">Class Adviser</option>
				<option value="guidance">Guidance Personnel</option>
				<option value="principal">Principal</option>
				<option value="registrar">Registrar</option>
				<option value="admin">System Administrator</option>
			</select>
		</div>

		{#if loading}
			<p class="text-sm text-body-muted">Loading user accounts…</p>
		{:else if filteredUsers.length === 0}
			<p class="text-sm text-body-muted">No matching accounts found.</p>
		{:else}
			<div class="overflow-x-auto rounded-xl border border-surface-border">
				<table class="w-full text-left text-xs">
					<thead class="border-b border-surface-border bg-surface-secondary/70 text-body-muted">
						<tr>
							<th class="px-4 py-3">Full name</th>
							<th class="px-4 py-3">Account ID</th>
							<th class="px-4 py-3">Email</th>
							<th class="px-4 py-3">Role</th>
							<th class="px-4 py-3">Status</th>
							<th class="px-4 py-3 text-right">Actions</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-surface-border">
						{#each filteredUsers as account (account.id)}
							<tr>
								<td class="px-4 py-3 font-semibold text-deep-forest">
									{account.honorific ? `${account.honorific} ` : ''}{account.first_name} {account.last_name}
								</td>
								<td class="px-4 py-3 font-mono">{account.account_id}</td>
								<td class="px-4 py-3">{account.email}</td>
								<td class="px-4 py-3 font-semibold uppercase text-primary">{account.role}</td>
								<td class="px-4 py-3">
									<Badge variant={account.is_active ? 'success' : 'error'} size="sm">
										{account.is_active ? 'Active' : 'Inactive'}
									</Badge>
								</td>
								<td class="px-4 py-3 text-right space-x-1 whitespace-nowrap">
									<Button size="sm" variant="outline" onclick={() => openEditModal(account)}>Edit</Button>
									<Button size="sm" variant="ghost" onclick={() => resetPassword(account)}>Reset PW</Button>
									{#if account.id !== $currentUser?.id}
										<Button size="sm" variant="outline" onclick={() => toggleActive(account)}>
											{account.is_active ? 'Deactivate' : 'Activate'}
										</Button>
									{/if}
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	</Card>
</div>

<Modal
	bind:open={modalOpen}
	title={editingUser ? `Edit Account: ${editingUser.account_id}` : 'Provision School Account'}
	description="All accounts are role-bound and logged in the system audit trail."
>
	<form class="space-y-3 text-xs" onsubmit={saveUser}>
		<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
			<Input label="Account / Student ID" bind:value={formAccountId} placeholder="e.g. 202611002 or TCH-002" required />
			<Input label="Honorific (Optional)" bind:value={formHonorific} placeholder="e.g. Engr., Prof., Dr." />
		</div>
		<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
			<Input label="First Name" bind:value={formFirstName} required />
			<Input label="Last Name" bind:value={formLastName} required />
		</div>
		<Input label="Email Address" type="email" bind:value={formEmail} placeholder="user@celtech.edu.ph" required />

		<div>
			<label for="user-role-select" class="block font-semibold text-body mb-1">Assigned Role</label>
			<select id="user-role-select" bind:value={formRole} class="w-full rounded-xl border border-surface-border p-2.5 text-xs">
				<option value="student">Student</option>
				<option value="teacher">Subject Teacher</option>
				<option value="adviser">Class Adviser</option>
				<option value="guidance">Guidance Personnel</option>
				<option value="principal">Principal</option>
				<option value="registrar">Registrar</option>
				<option value="admin">System Administrator</option>
			</select>
		</div>

		{#if !editingUser}
			<Input
				label="Initial Temporary Password"
				type="text"
				bind:value={formPassword}
				helperText="User will be required to change this on first login."
				required
			/>
		{/if}

		{#if formRole === 'student'}
			<div class="grid grid-cols-3 gap-2">
				<Input label="Grade Level" bind:value={formGrade} placeholder="12" />
				<Input label="Strand" bind:value={formStrand} placeholder="STEM" />
				<Input label="Section" bind:value={formSection} placeholder="STEM Alpha" />
			</div>
		{:else if formRole === 'teacher' || formRole === 'adviser'}
			<Input label="Department" bind:value={formDepartment} placeholder="Science & Mathematics" />
		{/if}

		<div class="flex justify-end gap-2 pt-3">
			<Button variant="outline" size="sm" onclick={() => (modalOpen = false)}>Cancel</Button>
			<Button type="submit" variant="primary" size="sm" loading={saving}>
				{editingUser ? 'Save Changes' : 'Create Account'}
			</Button>
		</div>
	</form>
</Modal>
