<script lang="ts">
	interface Option {
		value: string | number;
		label: string;
	}

	interface Props {
		label?: string;
		options: Option[];
		value?: string | number;
		placeholder?: string;
		error?: string;
		disabled?: boolean;
		required?: boolean;
		id?: string;
		class?: string;
		onchange?: (event: Event) => void;
	}

	let {
		label,
		options = [],
		value = $bindable(''),
		placeholder = 'Select option...',
		error,
		disabled = false,
		required = false,
		id = `select-${Math.random().toString(36).slice(2, 9)}`,
		class: className = '',
		onchange
	}: Props = $props();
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
	<select
		{id}
		bind:value
		{disabled}
		{required}
		{onchange}
		class="w-full rounded-xl border bg-white px-4 py-2.5 text-sm text-body font-body transition-colors duration-200 disabled:bg-surface-secondary disabled:cursor-not-allowed focus:ring-2 {error ? 'border-error focus:border-error focus:ring-error/20' : 'border-surface-border focus:border-primary focus:ring-primary/20'} {className}"
	>
		{#if placeholder}
			<option value="" disabled selected={!value}>{placeholder}</option>
		{/if}
		{#each options as opt}
			<option value={opt.value}>{opt.label}</option>
		{/each}
	</select>
	{#if error}
		<p class="text-xs text-error mt-1">{error}</p>
	{/if}
</div>

