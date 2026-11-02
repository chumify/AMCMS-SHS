<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		title?: string;
		subtitle?: string;
		hover?: boolean;
		class?: string;
		headerActions?: Snippet;
		children?: Snippet;
		footer?: Snippet;
	}

	let {
		title,
		subtitle,
		hover = false,
		class: className = '',
		headerActions,
		children,
		footer
	}: Props = $props();
</script>

<div class="bg-white rounded-2xl border border-surface-border shadow-card overflow-hidden {hover ? 'hover:shadow-card-hover transition-shadow duration-200' : ''} {className}">
	{#if title || headerActions}
		<div class="flex items-center justify-between px-5 py-4 border-b border-surface-border/60">
			<div>
				{#if title}
					<h3 class="font-heading font-semibold text-base text-deep-forest">{title}</h3>
				{/if}
				{#if subtitle}
					<p class="text-xs text-body-muted mt-0.5">{subtitle}</p>
				{/if}
			</div>
			{#if headerActions}
				<div class="flex items-center gap-2">
					{@render headerActions()}
				</div>
			{/if}
		</div>
	{/if}
	
	{#if children}
		<div class="p-5">
			{@render children()}
		</div>
	{/if}

	{#if footer}
		<div class="px-5 py-3 bg-surface-secondary/40 border-t border-surface-border/60">
			{@render footer()}
		</div>
	{/if}
</div>

