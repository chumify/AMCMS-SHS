/** @type {import('tailwindcss').Config} */
export default {
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			colors: {
				// Official SHS Maroon & Warm Stone Palette (#52151A, #88524E, #B16831, #D1CBC1)
				primary: {
					DEFAULT: '#88524E',
					50: '#faf4f4',
					100: '#f3e5e4',
					200: '#e7ccc9',
					300: '#d5a8a3',
					400: '#bd7c75',
					500: '#88524E',
					600: '#713c39',
					700: '#52151A',
					800: '#401014',
					900: '#2d0b0e',
				},
				'deep-forest': {
					DEFAULT: '#52151A',
					50: '#fbf3f4',
					100: '#f5e2e4',
					200: '#ebc4c8',
					300: '#da979f',
					400: '#bd5b68',
					500: '#982c3a',
					600: '#721d26',
					700: '#52151A',
					800: '#3c0f13',
					900: '#280a0d',
				},
				cream: {
					DEFAULT: '#FAF7F4',
					50: '#FDFCFB',
					100: '#FAF7F4',
					200: '#F2ECE5',
					300: '#E5DDD3',
					400: '#D1CBC1',
					500: '#B8B0A3',
				},
				sand: {
					DEFAULT: '#D1CBC1',
					50: '#f7f6f4',
					100: '#edeae5',
					200: '#dcd7ce',
					300: '#D1CBC1',
					400: '#b8b0a3',
					500: '#9c9283',
					600: '#807668',
					700: '#675e52',
					800: '#524b42',
					900: '#423c35',
				},
				burnt: {
					DEFAULT: '#B16831',
					50: '#fcf6ef',
					100: '#f7e9d9',
					200: '#eed0b1',
					300: '#e2af7f',
					400: '#d1884b',
					500: '#B16831',
					600: '#945324',
					700: '#78411d',
					800: '#60351a',
					900: '#4f2c18',
				},
				// Neutrals
				surface: {
					DEFAULT: '#FFFFFF',
					secondary: '#F4F1EC',
					border: '#D1CBC1',
				},
				body: {
					DEFAULT: '#2D2424',
					muted: '#6E6361',
				},
				// Semantic
				success: {
					DEFAULT: '#22C55E',
					light: '#DCFCE7',
					dark: '#16A34A',
				},
				warning: {
					DEFAULT: '#F59E0B',
					light: '#FEF3C7',
					dark: '#D97706',
				},
				error: {
					DEFAULT: '#EF4444',
					light: '#FEE2E2',
					dark: '#DC2626',
				},
				info: {
					DEFAULT: '#3B82F6',
					light: '#DBEAFE',
					dark: '#2563EB',
				},
			},
			fontFamily: {
				'heading': ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
				'body': ['"DM Sans"', 'system-ui', 'sans-serif'],
				'accent': ['"Playfair Display"', 'Georgia', 'serif'],
			},
			fontSize: {
				'stat': ['2.25rem', { lineHeight: '1.1', fontWeight: '700' }],
			},
			borderRadius: {
				'xl': '0.75rem',
				'2xl': '1rem',
				'3xl': '1.5rem',
			},
			boxShadow: {
				'card': '0 1px 3px 0 rgba(82, 21, 26, 0.07), 0 1px 2px -1px rgba(82, 21, 26, 0.06)',
				'card-hover': '0 4px 10px -1px rgba(82, 21, 26, 0.10), 0 2px 4px -2px rgba(82, 21, 26, 0.07)',
				'sidebar': '2px 0 8px -2px rgba(82, 21, 26, 0.14)',
				'dropdown': '0 4px 14px rgba(82, 21, 26, 0.14)',
				'modal': '0 24px 70px rgba(82, 21, 26, 0.18)',
			},
			spacing: {
				'sidebar': '16rem',
				'sidebar-collapsed': '4.5rem',
				'topbar': '4rem',
			},
			animation: {
				'fade-in': 'fadeIn 0.2s ease-out',
				'slide-up': 'slideUp 0.3s ease-out',
				'slide-in-right': 'slideInRight 0.3s ease-out',
				'scale-in': 'scaleIn 0.2s ease-out',
			},
			keyframes: {
				fadeIn: {
					'0%': { opacity: '0' },
					'100%': { opacity: '1' },
				},
				slideUp: {
					'0%': { opacity: '0', transform: 'translateY(10px)' },
					'100%': { opacity: '1', transform: 'translateY(0)' },
				},
				slideInRight: {
					'0%': { opacity: '0', transform: 'translateX(20px)' },
					'100%': { opacity: '1', transform: 'translateX(0)' },
				},
				scaleIn: {
					'0%': { opacity: '0', transform: 'scale(0.95)' },
					'100%': { opacity: '1', transform: 'scale(1)' },
				},
			},
		},
	},
	plugins: [
		require('@tailwindcss/forms')({
			strategy: 'class',
		}),
		require('@tailwindcss/typography'),
	],
};
