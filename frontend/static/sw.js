/// <reference lib="webworker" />

const CACHE_NAME = 'amcms-v2';
const STATIC_ASSETS = [
	'/',
	'/manifest.json',
	'/favicon.svg',
	'/celtechlogo.png'
];

// Install event - cache static assets
self.addEventListener('install', (event) => {
	event.waitUntil(
		caches.open(CACHE_NAME).then((cache) => {
			return cache.addAll(STATIC_ASSETS);
		})
	);
	self.skipWaiting();
});

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
	event.waitUntil(
		caches.keys().then((cacheNames) => {
			return Promise.all(
				cacheNames
					.filter((cacheName) => cacheName !== CACHE_NAME)
					.map((cacheName) => caches.delete(cacheName))
			);
		})
	);
	self.clients.claim();
});

// Fetch event - network first, falling back to cache
self.addEventListener('fetch', (event) => {
	const { request } = event;
	const url = new URL(request.url);

	// Skip API requests - never serve from cache
	if (url.pathname.startsWith('/api')) {
		return;
	}

	// For navigation requests, use network-first strategy
	if (request.mode === 'navigate') {
		event.respondWith(
			fetch(request)
				.then((response) => {
					// Cache successful navigation responses
					const responseClone = response.clone();
					caches.open(CACHE_NAME).then((cache) => {
						cache.put(request, responseClone);
					});
					return response;
				})
				.catch(() => {
					return caches.match(request).then((response) => {
						return response || caches.match('/');
					});
				})
		);
		return;
	}

	// For static assets, use cache-first strategy
	event.respondWith(
		caches.match(request).then((cached) => {
			if (cached) {
				// Refresh cache in background
				fetch(request).then((response) => {
					caches.open(CACHE_NAME).then((cache) => {
						cache.put(request, response);
					});
				});
				return cached;
			}
			return fetch(request).then((response) => {
				const responseClone = response.clone();
				caches.open(CACHE_NAME).then((cache) => {
					cache.put(request, responseClone);
				});
				return response;
			});
		})
	);
});
