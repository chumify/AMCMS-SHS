<script lang="ts">
	import AppIcon from '$components/ui/AppIcon.svelte';
	import type { Snippet } from 'svelte';

	interface Props {
		open?: boolean;
		title?: string;
		description?: string;
		size?: 'sm' | 'md' | 'lg' | 'xl';
		onclose?: () => void;
		children?: Snippet;
		footer?: Snippet;
	}

	let {
		open = $bindable(false),
		title,
		description,
		size = 'md',
		onclose,
		children,
		footer
	}: Props = $props();

	function close() {
		open = false;
		if (onclose) onclose();
	}

	const sizeMap = {
		sm: 'max-w-md',
		md: 'max-w-lg',
		lg: 'max-w-2xl',
		xl: 'max-w-4xl'
	};
</script>

{#if open}
	<div class="fixed inset-0 z-50 overflow-y-auto">
		<div class="fixed inset-0 bg-deep-forest/40 backdrop-blur-sm transition-opacity" onclick={close} role="presentation"></div>
		
		<div class="flex min-h-full items-center justify-center p-4 text-center sm:p-0">
			<div
				class="relative max-h-[90vh] w-full transform overflow-y-auto rounded-2xl border border-surface-border bg-white text-left shadow-modal transition-all sm:my-8 {sizeMap[size]} animate-scale-in"
				role="dialog"
				aria-modal="true"
				aria-label={title ?? 'Dialog'}
			>
				{#if title}
					<div class="flex items-center justify-between border-b border-surface-border px-6 py-4">
						<div>
							<h3 class="font-heading text-lg font-semibold text-deep-forest">{title}</h3>
							{#if description}
								<p class="text-xs text-body-muted mt-0.5">{description}</p>
							{/if}
						</div>
						<button
							type="button"
							class="rounded-lg p-1 text-body-muted hover:bg-surface-secondary hover:text-body transition-colors"
							aria-label="Close dialog"
							onclick={close}
						>
							<AppIcon name="close" size={18} />
						</button>
					</div>
				{/if}

				<div class="px-6 py-5">
					{#if children}
						{@render children()}
					{/if}
				</div>

				{#if footer}
					<div class="flex items-center justify-end gap-3 border-t border-surface-border bg-surface-secondary/30 px-6 py-4">
						{@render footer()}
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}
