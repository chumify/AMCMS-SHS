<script lang="ts">
	import '../app.css';
	import { dev } from '$app/environment';
	import { onMount } from 'svelte';
	import { initAuth } from '$stores/auth';
	import { supabaseAuthLoading, supabaseAuthUser } from '$stores/auth';
	import { getSupabaseClient } from '$lib/supabaseClient';
	import ToastContainer from '$components/ui/ToastContainer.svelte';

	let { children } = $props();

	onMount(() => {
		initAuth();
		let unsubscribe = () => {};
		let active = true;
		const supabase = getSupabaseClient();

		if (supabase) {
			const { data } = supabase.auth.onAuthStateChange((_event, session) => {
				supabaseAuthUser.set(session?.user ?? null);
				supabaseAuthLoading.set(false);
			});
			unsubscribe = () => data.subscription.unsubscribe();
			void supabase.auth.getSession().then(({ data: sessionData, error }) => {
				if (!active) return;
				if (error) console.warn('Could not restore Supabase session:', error.message);
				supabaseAuthUser.set(sessionData.session?.user ?? null);
				supabaseAuthLoading.set(false);
			}).catch(() => {
				if (!active) return;
				supabaseAuthUser.set(null);
				supabaseAuthLoading.set(false);
			});
		} else {
			supabaseAuthUser.set(null);
			supabaseAuthLoading.set(false);
		}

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

		return () => {
			active = false;
			unsubscribe();
		};
	});
</script>

{@render children()}
<ToastContainer />

