import { derived, writable } from 'svelte/store';
import api from '$lib/services/api';

export interface Notification {
	id: string;
	event_type: string;
	message: string;
	entity_type: string | null;
	entity_id: string | null;
	read_at: string | null;
	created_at: string;
}

export const notifications = writable<Notification[]>([]);
export const unreadCount = derived(
	notifications,
	($notifications) => $notifications.filter((notification) => !notification.read_at).length
);

export async function loadNotifications(): Promise<string | null> {
	const result = await api.get<Notification[]>('/notifications/');
	if (result.error) return result.error;
	notifications.set(result.data ?? []);
	return null;
}

export async function markAsRead(id: string): Promise<string | null> {
	const result = await api.put<{ id: string; read_at: string }>(`/notifications/${id}/read`);
	if (result.error) return result.error;
	notifications.update((items) =>
		items.map((item) => (item.id === id ? { ...item, read_at: result.data?.read_at ?? new Date().toISOString() } : item))
	);
	return null;
}

export async function markAllAsRead(): Promise<string | null> {
	const result = await api.put<{ updated_count: number }>('/notifications/read-all');
	if (result.error) return result.error;
	const readAt = new Date().toISOString();
	notifications.update((items) => items.map((item) => ({ ...item, read_at: item.read_at ?? readAt })));
	return null;
}

export function addNotification(notification: Notification): void {
	notifications.update((items) => [notification, ...items]);
}
