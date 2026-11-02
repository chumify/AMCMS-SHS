<script lang="ts">
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import { addToast } from '$stores/toast';

	let accounts = $state([
		{ email: 'maria.santos@student.celtech.edu.ph', role: 'Student', twoFactor: 'Enabled', lastLogin: 'Today, 8:01 AM', status: 'Active' },
		{ email: 'jdelacruz@faculty.celtech.edu.ph', role: 'Teacher', twoFactor: 'Enabled', lastLogin: 'Today, 7:55 AM', status: 'Active' },
		{ email: 'areyes@faculty.celtech.edu.ph', role: 'Adviser', twoFactor: 'Enabled', lastLogin: 'Today, 7:40 AM', status: 'Active' },
		{ email: 'inactive.user@student.celtech.edu.ph', role: 'Student', twoFactor: 'Disabled', lastLogin: '14 days ago', status: 'Suspended' }
	]);

	function resetPassword(email: string) {
		addToast({
			type: 'info',
			title: 'Reset Link Dispatched',
			message: `Secure reset instructions sent to ${email}`
		});
	}
</script>

<div class="space-y-6">
	<PageHeader
		title="Account Security & Access Control"
		subtitle="Manage password resets, active sessions, and multi-factor authentication policies"
	/>

	<Card>
		<div class="overflow-x-auto rounded-xl border border-surface-border">
			<table class="w-full text-left text-xs">
				<thead class="bg-surface-secondary/70 border-b border-surface-border text-body-muted uppercase tracking-wider font-heading">
					<tr>
						<th class="px-4 py-3">Account Email</th>
						<th class="px-4 py-3">Role</th>
						<th class="px-4 py-3">MFA Status</th>
						<th class="px-4 py-3">Last Active</th>
						<th class="px-4 py-3">Status</th>
						<th class="px-4 py-3 text-right">Actions</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-surface-border">
					{#each accounts as acc}
						<tr class="hover:bg-cream/30 transition-colors">
							<td class="px-4 py-3 font-semibold text-deep-forest">{acc.email}</td>
							<td class="px-4 py-3 text-body-muted">{acc.role}</td>
							<td class="px-4 py-3 text-body">{acc.twoFactor}</td>
							<td class="px-4 py-3 text-body-muted">{acc.lastLogin}</td>
							<td class="px-4 py-3">
								<Badge variant={acc.status === 'Active' ? 'success' : 'error'} size="sm">
									{acc.status}
								</Badge>
							</td>
							<td class="px-4 py-3 text-right">
								<Button variant="outline" size="sm" onclick={() => resetPassword(acc.email)}>
									Reset Password
								</Button>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</Card>
</div>

