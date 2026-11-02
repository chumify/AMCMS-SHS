<script lang="ts">
	import { Eye, EyeOff } from 'lucide-svelte';
	import type { HTMLInputAttributes } from 'svelte/elements';

	interface Props {
		label?: string;
		type?: string;
		placeholder?: string;
		autocomplete?: HTMLInputAttributes['autocomplete'];
		showPasswordToggle?: boolean;
		value?: string | number;
		error?: string;
		helperText?: string;
		disabled?: boolean;
		required?: boolean;
		id?: string;
		name?: string;
		class?: string;
		oninput?: (event: Event) => void;
		onchange?: (event: Event) => void;
	}

	let {
		label,
		type = 'text',
		placeholder = '',
		autocomplete,
		showPasswordToggle = false,
		value = $bindable(''),
		error,
		helperText,
		disabled = false,
		required = false,
		id = `input-${Math.random().toString(36).slice(2, 9)}`,
		name,
		class: className = '',
		oninput,
		onchange
	}: Props = $props();

	let passwordVisible = $state(false);
	let inputType = $derived(type === 'password' && passwordVisible ? 'text' : type);
</script>

<div class="w-full">
	{#if label}
		<label for={id} class="block text-sm font-medium text-body mb-1.5 font-heading">
			{label}
			{#if required}
				<span class="text-burnt">*</span>
			{/if}
		</label>
	{/if}
	<div class="relative">
		<input
			{id}
			{name}
			type={inputType}
			{placeholder}
			{autocomplete}
			bind:value
			{disabled}
			{required}
			{oninput}
			{onchange}
			class="w-full rounded-xl border bg-white px-4 py-2.5 text-sm text-body font-body placeholder:text-body-muted/50 transition-colors duration-200 disabled:bg-surface-secondary disabled:cursor-not-allowed focus:ring-2 {showPasswordToggle && type === 'password' ? 'pr-12' : ''} {error ? 'border-error focus:border-error focus:ring-error/20' : 'border-surface-border focus:border-primary focus:ring-primary/20'} {className}"
		/>
		{#if showPasswordToggle && type === 'password'}
			<button
				type="button"
				class="absolute inset-y-0 right-3 flex items-center justify-center rounded text-primary hover:text-primary-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
				aria-label={passwordVisible ? 'Hide password' : 'Show password'}
				aria-pressed={passwordVisible}
				onclick={() => (passwordVisible = !passwordVisible)}
			>
				{#if passwordVisible}
					<EyeOff size={18} aria-hidden="true" />
				{:else}
					<Eye size={18} aria-hidden="true" />
				{/if}
			</button>
		{/if}
	</div>
	{#if error}
		<p class="text-xs text-error mt-1">{error}</p>
	{:else if helperText}
		<p class="text-xs text-body-muted mt-1">{helperText}</p>
	{/if}
</div>
