// See https://svelte.dev/docs/kit/types#app.d.ts

declare global {
	namespace App {
		interface Error {
			message: string;
			code?: string;
		}
		interface Locals {
			user: import('$types/auth').User | null;
			token: string | null;
		}
		interface PageData {
			user?: import('$types/auth').User | null;
		}
		// interface PageState {}
		// interface Platform {}
	}
}

export {};

