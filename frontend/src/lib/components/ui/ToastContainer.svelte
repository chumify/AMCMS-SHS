<script lang="ts">
	import AppIcon from '$components/ui/AppIcon.svelte';
	import { toasts, removeToast } from '$stores/toast';

	const typeStyles = {
		success: 'border-l-4 border-l-success text-body',
		error: 'border-l-4 border-l-error text-body',
		warning: 'border-l-4 border-l-warning text-body',
		info: 'border-l-4 border-l-info text-body'
	};

	const iconMap = {
		success: 'check',
		error: 'close',
		warning: 'alert',
		info: 'info'
	};
</script>

<div class="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none p-4">
	{#each $toasts as toast (toast.id)}
		<div
			class="pointer-events-auto flex items-start gap-3 p-4 bg-white rounded-xl shadow-dropdown border border-surface-border animate-slide-up {typeStyles[toast.type]}"
			role="alert"
		>
			<span class="inline-flex items-center justify-center w-5 h-5 rounded-full text-xs font-bold
				{toast.type === 'success' ? 'bg-success/20 text-success' : ''}
				{toast.type === 'error' ? 'bg-error/20 text-error' : ''}
				{toast.type === 'warning' ? 'bg-warning/20 text-warning' : ''}
				{toast.type === 'info' ? 'bg-info/20 text-info' : ''}">
				<AppIcon name={iconMap[toast.type]} size={14} />
			</span>
			<div class="flex-1 min-w-0">
				<h4 class="text-sm font-semibold text-deep-forest">{toast.title}</h4>
				{#if toast.message}
					<p class="text-xs text-body-muted mt-0.5 leading-relaxed">{toast.message}</p>
				{/if}
			</div>
			<button
				type="button"
				class="text-body-muted hover:text-body p-1 rounded-md text-xs transition-colors"
				onclick={() => removeToast(toast.id)}
				aria-label="Dismiss notification"
			>
				<AppIcon name="close" size={14} />
			</button>
		</div>
	{/each}
</div>
