<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger';
		size?: 'sm' | 'md' | 'lg' | 'icon';
		type?: 'button' | 'submit' | 'reset';
		disabled?: boolean;
		loading?: boolean;
		class?: string;
		onclick?: (event: MouseEvent) => void;
		children?: Snippet;
	}

	let {
		variant = 'primary',
		size = 'md',
		type = 'button',
		disabled = false,
		loading = false,
		class: className = '',
		onclick,
		children
	}: Props = $props();

	const variantClasses = {
		primary:
			'bg-gradient-to-r from-primary-600 to-burnt text-white hover:from-primary-700 hover:to-burnt-700 active:from-primary-800 active:to-burnt-800 shadow-sm hover:shadow-md',
		secondary: 'bg-sand/15 text-burnt hover:bg-sand/25 active:bg-sand/30',
		outline: 'border border-surface-border bg-white text-body hover:bg-surface-secondary active:bg-surface-border',
		ghost: 'text-body-muted hover:bg-surface-secondary hover:text-body active:bg-surface-border',
		danger: 'bg-error text-white hover:bg-error-dark active:bg-red-800'
	};

	const sizeClasses = {
		sm: 'text-xs px-3 py-1.5 rounded-lg gap-1.5',
		md: 'text-sm px-4 py-2.5 rounded-xl gap-2',
		lg: 'text-base px-6 py-3 rounded-xl gap-2.5',
		icon: 'p-2.5 rounded-xl'
	};
</script>

<button
	{type}
	disabled={disabled || loading}
	{onclick}
	class="inline-flex items-center justify-center font-body font-medium transition-all duration-200 ease-out focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer select-none {variantClasses[variant]} {sizeClasses[size]} {className}"
>
	{#if loading}
		<svg class="animate-spin -ml-1 mr-2 h-4 w-4 {variant === 'outline' || variant === 'ghost' ? 'text-primary' : 'text-current'}" fill="none" viewBox="0 0 24 24">
			<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
			<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
		</svg>
	{/if}
	{#if children}
		{@render children()}
	{/if}
</button>

