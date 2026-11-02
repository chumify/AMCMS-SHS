<script lang="ts">
	interface Props {
		name?: string;
		src?: string;
		size?: 'sm' | 'md' | 'lg' | 'xl';
		class?: string;
	}

	let {
		name = '',
		src,
		size = 'md',
		class: className = ''
	}: Props = $props();

	const initials = $derived(
		name
			? name
					.split(' ')
					.map((n) => n[0])
					.slice(0, 2)
					.join('')
					.toUpperCase()
			: 'U'
	);

	const sizeClasses = {
		sm: 'w-7 h-7 text-xs',
		md: 'w-9 h-9 text-xs',
		lg: 'w-11 h-11 text-sm',
		xl: 'w-14 h-14 text-base'
	};
</script>

<div class="relative inline-flex items-center justify-center rounded-full bg-deep-forest text-cream font-heading font-semibold border-2 border-white shadow-sm overflow-hidden select-none {sizeClasses[size]} {className}">
	{#if src}
		<img {src} alt={name} class="w-full h-full object-cover" />
	{:else}
		<span>{initials}</span>
	{/if}
</div>

