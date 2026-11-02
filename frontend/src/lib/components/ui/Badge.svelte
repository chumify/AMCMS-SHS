<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		variant?: 'success' | 'warning' | 'error' | 'info' | 'primary' | 'sand' | 'neutral';
		size?: 'sm' | 'md';
		class?: string;
		children?: Snippet;
	}

	let {
		variant = 'neutral',
		size = 'md',
		class: className = '',
		children
	}: Props = $props();

	const variantStyles = {
		success: 'bg-success-light text-success-dark border-success/20',
		warning: 'bg-warning-light text-warning-dark border-warning/20',
		error: 'bg-error-light text-error-dark border-error/20',
		info: 'bg-info-light text-info-dark border-info/20',
		primary: 'bg-primary-100 text-primary-700 border-primary/20',
		sand: 'bg-sand-100 text-sand-800 border-sand/30',
		neutral: 'bg-surface-secondary text-body-muted border-surface-border'
	};

	const sizeStyles = {
		sm: 'px-2 py-0.5 text-[11px]',
		md: 'px-2.5 py-1 text-xs'
	};
</script>

<span class="inline-flex items-center gap-1.5 font-medium rounded-full border {variantStyles[variant]} {sizeStyles[size]} {className}">
	{#if children}
		{@render children()}
	{/if}
</span>

