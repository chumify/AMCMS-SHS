import { writable } from 'svelte/store';

export interface Toast {
	id: string;
	type: 'success' | 'error' | 'warning' | 'info';
	title: string;
	message?: string;
	duration?: number;
}

export const toasts = writable<Toast[]>([]);

let toastCounter = 0;

export function addToast(toast: Omit<Toast, 'id'>): void {
	const id = `toast-${++toastCounter}`;
	const newToast: Toast = { id, duration: 5000, ...toast };

	toasts.update((t) => [...t, newToast]);

	if (newToast.duration && newToast.duration > 0) {
		setTimeout(() => removeToast(id), newToast.duration);
	}
}

export function removeToast(id: string): void {
	toasts.update((t) => t.filter((toast) => toast.id !== id));
}

export function clearToasts(): void {
	toasts.set([]);
}

