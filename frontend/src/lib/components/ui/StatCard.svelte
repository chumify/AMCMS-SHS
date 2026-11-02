<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		title: string;
		value: string | number;
		subtitle?: string;
		trend?: {
			value: number;
			isPositive: boolean;
			label?: string;
		};
		icon?: Snippet;
		variant?: 'default' | 'primary' | 'sand' | 'warning' | 'success';
		class?: string;
	}

	let {
		title,
		value,
		subtitle,
		trend,
		icon,
		variant = 'default',
		class: className = ''
	}: Props = $props();

	const variantAccents = {
		default: 'bg-white',
		primary: 'bg-primary-50/50 border-primary/20',
		sand: 'bg-sand-50/50 border-sand/20',
		warning: 'bg-amber-50/40 border-warning/20',
		success: 'bg-emerald-50/40 border-success/20'
	};
</script>

<div class="rounded-2xl border border-surface-border p-5 shadow-card {variantAccents[variant]} {className}">
	<div class="flex items-start justify-between gap-4">
		<div class="space-y-1">
			<span class="text-xs font-medium text-body-muted font-heading uppercase tracking-wider">{title}</span>
			<div class="font-heading text-2xl md:text-3xl font-bold text-deep-forest tabular-nums">
				{value}
			</div>
			{#if subtitle}
				<p class="text-xs text-body-muted">{subtitle}</p>
			{/if}
			{#if trend}
				<div class="flex items-center gap-1.5 text-xs font-medium {trend.isPositive ? 'text-success-dark' : 'text-error-dark'} pt-1">
					<span>{trend.isPositive ? '↑' : '↓'}</span>
					<span>{Math.abs(trend.value)}%</span>
					{#if trend.label}
						<span class="text-body-muted font-normal">{trend.label}</span>
					{/if}
				</div>
			{/if}
		</div>
		{#if icon}
			<div class="p-2.5 rounded-xl bg-surface-secondary text-primary shrink-0 border border-surface-border/50">
				{@render icon()}
			</div>
		{/if}
	</div>
</div>

