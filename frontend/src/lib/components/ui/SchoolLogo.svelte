<script lang="ts">
	interface Props {
		size?: 'sm' | 'md' | 'lg' | 'xl';
		class?: string;
		showFallbackText?: boolean;
	}

	let { size = 'md', class: className = '', showFallbackText = true }: Props = $props();

	let imageFailed = $state(false);

	const sizeMap = {
		sm: 'w-8 h-8 text-xs',
		md: 'w-10 h-10 text-sm',
		lg: 'w-14 h-14 text-lg',
		xl: 'w-20 h-20 text-2xl'
	};
</script>

<div class="relative inline-flex items-center justify-center shrink-0 rounded-2xl overflow-hidden {sizeMap[size]} {className}">
	{#if !imageFailed}
		<img
			src="/celtechlogo.png"
			alt="Central Luzon College of Science and Technology"
			class="w-full h-full object-contain"
			onerror={() => (imageFailed = true)}
		/>
	{:else}
		<div class="w-full h-full bg-deep-forest text-cream font-heading font-black flex items-center justify-center shadow-inner border border-white/20 rounded-2xl">
			AM
		</div>
	{/if}
</div>
