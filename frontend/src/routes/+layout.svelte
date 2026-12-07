<script lang="ts">
	import '../app.css';
	import { dev } from '$app/environment';
	import { onMount } from 'svelte';
	import { initAuth } from '$stores/auth';
	import ToastContainer from '$components/ui/ToastContainer.svelte';

	let { children } = $props();

	onMount(() => {
		initAuth();

		if ('serviceWorker' in navigator) {
			if (dev) {
				// Prevent stale Vite dev modules from being served by a previously registered SW.
				navigator.serviceWorker.getRegistrations().then((regs) => {
					for (const reg of regs) void reg.unregister();
				});
				if ('caches' in window) {
					caches.keys().then((keys) => {
						for (const key of keys) void caches.delete(key);
					});
				}
			} else {
				navigator.serviceWorker.register('/sw.js').catch((err) => {
					console.warn('Service worker registration failed:', err);
				});
			}
		}
	});
</script>

{@render children()}
<ToastContainer />

