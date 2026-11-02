<svelte:head>
	<title>Terms and Conditions | AMCMS</title>
</svelte:head>

<script lang="ts">
	import SchoolLogo from '$components/ui/SchoolLogo.svelte';
	import LegalNotice from '$components/legal/LegalNotice.svelte';
</script>

<main class="min-h-screen bg-cream px-4 py-10 sm:px-6">
	<article class="mx-auto max-w-3xl rounded-3xl border border-surface-border bg-white p-6 shadow-modal sm:p-10">
		<div class="flex items-center gap-3">
			<SchoolLogo size="md" />
			<a href="/login" class="text-sm font-semibold text-primary hover:underline">← Back to sign in</a>
		</div>
		<h1 class="mt-6 font-heading text-3xl font-bold text-deep-forest">Terms and Conditions</h1>
		<p class="mt-2 text-sm text-body-muted">AMCMS • Central Luzon College of Science and Technology</p>
		<div class="mt-8">
			<LegalNotice type="terms" />
		</div>
		<a href="/privacy" class="mt-8 inline-block text-sm font-semibold text-primary hover:underline">Read the Privacy Policy →</a>
	</article>
</main>
