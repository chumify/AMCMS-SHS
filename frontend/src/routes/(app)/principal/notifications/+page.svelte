<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Button from '$components/ui/Button.svelte';
	import {
		loadNotifications,
		markAllAsRead,
		markAsRead,
		notifications
	} from '$stores/notifications';
	import { addToast } from '$stores/toast';

	let loading = $state(true);

	onMount(async () => {
		const error = await loadNotifications();
		if (error) addToast({ type: 'error', title: 'Could not load notifications', message: error });
		loading = false;
	});

	async function handleMarkAllRead() {
		const error = await markAllAsRead();
		if (error) addToast({ type: 'error', title: 'Update failed', message: error });
	}

	async function handleMarkRead(id: string) {
		const error = await markAsRead(id);
		if (error) addToast({ type: 'error', title: 'Update failed', message: error });
	}
</script>

<div class="space-y-6">
	<PageHeader title="Principal Notifications" subtitle="Escalation alerts and department-level system updates.">
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={handleMarkAllRead}>Mark All as Read</Button>
		{/snippet}
	</PageHeader>

	{#if loading}
		<p class="text-sm text-body-muted">Loading notifications…</p>
	{:else if $notifications.length === 0}
		<p class="text-sm text-body-muted">No escalation or department notifications recorded yet.</p>
	{:else}
		<div class="space-y-3">
			{#each $notifications as notification (notification.id)}
				<div class="flex items-start justify-between gap-4 rounded-2xl border border-surface-border bg-white p-4 shadow-card {notification.read_at ? 'opacity-80' : 'border-l-4 border-l-primary'}">
					<div>
						<h4 class="font-heading text-xs font-semibold text-deep-forest md:text-sm">{notification.event_type}</h4>
						<p class="mt-0.5 text-xs text-body-muted">{notification.message}</p>
						<span class="mt-1 block text-[10px] text-body-muted/70">{new Date(notification.created_at).toLocaleString()}</span>
					</div>
					{#if !notification.read_at}
						<Button size="sm" variant="ghost" onclick={() => handleMarkRead(notification.id)}>Mark Read</Button>
					{/if}
				</div>
			{/each}
		</div>
	{/if}
</div>
