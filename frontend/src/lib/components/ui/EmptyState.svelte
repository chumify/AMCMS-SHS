<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		title: string;
		description?: string;
		icon?: Snippet;
		action?: Snippet;
		class?: string;
	}

	let {
		title,
		description,
		icon,
		action,
		class: className = ''
	}: Props = $props();
</script>

<div class="flex flex-col items-center justify-center p-8 text-center rounded-2xl border border-dashed border-surface-border bg-white/60 {className}">
	{#if icon}
		<div class="w-12 h-12 rounded-2xl bg-surface-secondary flex items-center justify-center text-body-muted mb-3">
			{@render icon()}
		</div>
	{/if}
	<h4 class="font-heading font-semibold text-base text-deep-forest">{title}</h4>
	{#if description}
		<p class="text-xs text-body-muted max-w-sm mt-1 leading-relaxed">{description}</p>
	{/if}
	{#if action}
		<div class="mt-4">
			{@render action()}
		</div>
	{/if}
</div>

