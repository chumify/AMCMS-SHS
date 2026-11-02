<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		title: string;
		subtitle?: string;
		actions?: Snippet;
	}

	let { title, subtitle, actions }: Props = $props();
</script>

<div class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between mb-6">
	<div>
		<h1 class="font-heading text-xl md:text-2xl font-bold text-deep-forest tracking-tight">{title}</h1>
		{#if subtitle}
			<p class="text-xs md:text-sm text-body-muted mt-0.5">{subtitle}</p>
		{/if}
	</div>
	{#if actions}
		<div class="flex items-center gap-2.5 pt-2 sm:pt-0">
			{@render actions()}
		</div>
	{/if}
</div>

