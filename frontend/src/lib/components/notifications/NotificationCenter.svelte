<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '$components/layout/PageHeader.svelte';
	import Card from '$components/ui/Card.svelte';
	import Badge from '$components/ui/Badge.svelte';
	import Button from '$components/ui/Button.svelte';
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { notifications, loadNotifications, markAllAsRead, markAsRead } from '$stores/notifications';
	import { addToast } from '$stores/toast';

	let loading = $state(true);
	let loadError = $state('');

	async function refresh() {
		loading = true;
		loadError = (await loadNotifications()) ?? '';
		loading = false;
	}

	async function markRead(id: string) {
		const error = await markAsRead(id);
		if (error) addToast({ type: 'error', title: 'Unable to update notification', message: error });
	}

	async function markEverythingRead() {
		const error = await markAllAsRead();
		if (error) addToast({ type: 'error', title: 'Unable to update notifications', message: error });
	}

	onMount(() => {
		void refresh();
	});
</script>

<div class="space-y-6">
	<PageHeader title="System Notifications" subtitle="Case updates, document reviews, attendance events, and appointments.">
		{#snippet actions()}
			<Button variant="outline" size="sm" onclick={markEverythingRead}>Mark all as read</Button>
		{/snippet}
	</PageHeader>

	{#if loadError}
		<div role="alert" class="rounded-xl border border-error/30 bg-error/5 p-4 text-sm text-error-dark">
			{loadError}
			<Button variant="outline" size="sm" class="ml-3" onclick={refresh}>Retry</Button>
		</div>
	{/if}

	<Card>
		{#if loading}
			<p class="text-sm text-body-muted">Loading notifications…</p>
		{:else if $notifications.length === 0}
			<div class="py-8 text-center">
				<AppIcon name="bell" size={28} />
				<p class="mt-2 text-sm font-semibold">You’re all caught up</p>
				<p class="mt-1 text-xs text-body-muted">New case, attendance, or appointment updates will appear here.</p>
			</div>
		{:else}
			<div class="divide-y divide-surface-border">
				{#each $notifications as notification (notification.id)}
					<div class={`flex items-start justify-between gap-4 py-4 ${notification.read_at ? 'opacity-75' : ''}`}>
						<div class="flex min-w-0 items-start gap-3">
							<AppIcon name={notification.read_at ? 'check' : 'bell'} size={18} />
							<div class="min-w-0">
								<div class="flex flex-wrap items-center gap-2">
									<h3 class="text-sm font-semibold text-deep-forest">{notification.event_type.replaceAll('_', ' ')}</h3>
									<Badge variant={notification.read_at ? 'neutral' : 'primary'} size="sm">{notification.read_at ? 'Read' : 'New'}</Badge>
								</div>
								<p class="mt-1 text-xs text-body">{notification.message}</p>
								<p class="mt-1 text-[10px] text-body-muted">{new Date(notification.created_at).toLocaleString()}</p>
							</div>
						</div>
						{#if !notification.read_at}
							<Button variant="ghost" size="sm" onclick={() => markRead(notification.id)}>Mark read</Button>
						{/if}
					</div>
				{/each}
			</div>
		{/if}
	</Card>
</div>
