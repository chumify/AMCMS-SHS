<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { initAuth } from '$stores/auth';
	import ToastContainer from '$components/ui/ToastContainer.svelte';

	let { children } = $props();

	onMount(() => {
		initAuth();

		// Register service worker
		if ('serviceWorker' in navigator) {
			navigator.serviceWorker.register('/sw.js').catch((err) => {
				console.warn('Service worker registration failed:', err);
			});
		}
	});
</script>

{@render children()}
<ToastContainer />

