<script lang="ts">
	import { tick } from 'svelte';
	import { goto } from '$app/navigation';
	import type { UserRole } from '$types/auth';
	import { getDashboardPath } from '$stores/auth';
	import { ROLE_LABELS } from '$constants/index';
	import { portalPageDescriptions, roleNavItems } from '$lib/constants/portalNavigation';

	interface Props {
		open?: boolean;
		role: UserRole;
	}

	interface GuideStep {
		label: string;
		href: string;
		description: string;
	}

	interface Spotlight {
		left: number;
		top: number;
		width: number;
		height: number;
	}

	let { open = $bindable(false), role }: Props = $props();
	let stepIndex = $state(0);
	let spotlight = $state<Spotlight | null>(null);
	let targetFound = $state(false);

	let steps = $derived.by(() => {
		const items = [...roleNavItems[role]];
		if (!items.some((item) => item.href === '/account/settings')) {
			items.push({ label: 'Account Settings', href: '/account/settings', icon: 'settings' });
		}

		return items.map((item) => ({
			label: item.label,
			href: item.href,
			description: portalPageDescriptions[item.href]
		}));
	});

	async function syncStep(index: number) {
		const step = steps[index];
		if (!open || !step || typeof window === 'undefined') return;

		if (window.location.pathname !== step.href) {
			await goto(step.href);
		}
		await tick();
		requestAnimationFrame(() => locateTarget(step.href));
	}

	function locateTarget(href: string) {
		const targets = document.querySelectorAll<HTMLElement>('[data-guide-href]');
		const target = Array.from(targets).find(
			(element) => element.dataset.guideHref === href && element.getClientRects().length > 0
		);

		if (!target) {
			targetFound = false;
			spotlight = null;
			return;
		}

		target.scrollIntoView({ block: 'nearest', inline: 'nearest' });
		const rect = target.getBoundingClientRect();
		spotlight = {
			left: rect.left - 5,
			top: rect.top - 5,
			width: rect.width + 10,
			height: rect.height + 10
		};
		targetFound = true;
	}

	function skipGuide() {
		open = false;
		spotlight = null;
	}

	function goToStep(index: number) {
		stepIndex = index;
	}

	async function finishGuide() {
		open = false;
		spotlight = null;
		await goto(getDashboardPath(role));
	}

	function handleKeydown(event: KeyboardEvent) {
		if (open && event.key === 'Escape') skipGuide();
	}

	$effect(() => {
		if (open) {
			void syncStep(stepIndex);
		} else {
			spotlight = null;
		}
	});

	$effect(() => {
		if (!open || typeof window === 'undefined') return;

		const update = () => {
			const currentStep = steps[stepIndex];
			if (currentStep) locateTarget(currentStep.href);
		};

		window.addEventListener('resize', update);
		window.addEventListener('scroll', update, true);
		return () => {
			window.removeEventListener('resize', update);
			window.removeEventListener('scroll', update, true);
		};
	});
</script>

<svelte:window onkeydown={handleKeydown} />

{#if open && steps[stepIndex]}
	{#if spotlight}
		<div
			class="guide-spotlight"
			style:left="{spotlight.left}px"
			style:top="{spotlight.top}px"
			style:width="{spotlight.width}px"
			style:height="{spotlight.height}px"
			aria-hidden="true"
		></div>
	{/if}

	<div
		class="guide-card"
		role="dialog"
		aria-modal="true"
		aria-labelledby="portal-guide-title"
		aria-describedby="portal-guide-description"
	>
		<div class="mb-4 flex items-start justify-between gap-4">
			<div>
				<p class="text-[11px] font-bold uppercase tracking-[0.16em] text-burnt">
					{ROLE_LABELS[role]} portal guide
				</p>
				<h2 id="portal-guide-title" class="mt-1 font-heading text-xl font-bold text-deep-forest">
					{steps[stepIndex].label}
				</h2>
			</div>
			<button
				type="button"
				class="rounded-lg px-2 py-1 text-xs font-semibold text-body-muted hover:bg-surface-secondary"
				onclick={skipGuide}
			>
				Skip
			</button>
		</div>

		<p id="portal-guide-description" class="text-sm leading-relaxed text-body">
			{steps[stepIndex].description}
		</p>
		<p class="mt-3 text-xs text-body-muted">
			Look for the highlighted <span class="font-semibold text-deep-forest">{steps[stepIndex].label}</span>
			link in your navigation.
		</p>
		{#if !targetFound}
			<p class="mt-2 text-xs font-medium text-burnt">
				The navigation link is not visible right now, but you can continue the guide.
			</p>
		{/if}

		<div class="mt-5">
			<div class="mb-2 flex items-center justify-between text-[11px] font-medium text-body-muted">
				<span>Step {stepIndex + 1} of {steps.length}</span>
				<span>{Math.round(((stepIndex + 1) / steps.length) * 100)}%</span>
			</div>
			<div
				class="h-1.5 overflow-hidden rounded-full bg-surface-secondary"
				role="progressbar"
				aria-valuemin={1}
				aria-valuemax={steps.length}
				aria-valuenow={stepIndex + 1}
				aria-label="Portal guide progress"
			>
				<div
					class="h-full rounded-full bg-gradient-to-r from-primary to-burnt transition-all"
					style:width="{((stepIndex + 1) / steps.length) * 100}%"
				></div>
			</div>
		</div>

		<div class="mt-5 flex items-center justify-between gap-3">
			<button
				type="button"
				class="rounded-xl border border-surface-border px-4 py-2 text-sm font-semibold text-body-muted transition-colors hover:bg-surface-secondary disabled:cursor-not-allowed disabled:opacity-40"
				onclick={() => goToStep(stepIndex - 1)}
				disabled={stepIndex === 0}
			>
				Back
			</button>
			{#if stepIndex === steps.length - 1}
				<button
					type="button"
					class="rounded-xl bg-gradient-to-r from-primary-600 to-burnt px-4 py-2 text-sm font-bold text-white transition-opacity hover:opacity-90"
					onclick={finishGuide}
				>
					Finish
				</button>
			{:else}
				<button
					type="button"
					class="rounded-xl bg-gradient-to-r from-primary-600 to-burnt px-4 py-2 text-sm font-bold text-white transition-opacity hover:opacity-90"
					onclick={() => goToStep(stepIndex + 1)}
				>
					Next
				</button>
			{/if}
		</div>
	</div>
{/if}

<style>
	.guide-spotlight {
		position: fixed;
		z-index: 60;
		border: 3px solid #e6a23c;
		border-radius: 0.9rem;
		box-shadow: 0 0 0 100vmax rgb(8 24 18 / 72%), 0 0 22px rgb(230 162 60 / 45%);
		pointer-events: none;
		transition:
			left 180ms ease,
			top 180ms ease,
			width 180ms ease,
			height 180ms ease;
	}

	.guide-card {
		position: fixed;
		right: max(1rem, env(safe-area-inset-right));
		bottom: max(1rem, env(safe-area-inset-bottom));
		z-index: 70;
		width: min(26rem, calc(100vw - 2rem));
		border: 1px solid rgb(255 255 255 / 70%);
		border-radius: 1.25rem;
		background: white;
		padding: 1.25rem;
		text-align: left;
		box-shadow: 0 24px 70px rgb(8 24 18 / 28%);
		animation: guide-enter 180ms ease-out;
	}

	@keyframes guide-enter {
		from {
			opacity: 0;
			transform: translateY(0.5rem);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}
</style>
