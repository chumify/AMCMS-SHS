/** @type {import('tailwindcss').Config} */
export default {
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			colors: {
				// Primary Palette
				primary: {
					DEFAULT: '#606C38',
					50: '#f4f6ee',
					100: '#e6ebd8',
					200: '#cfd9b5',
					300: '#b1c188',
					400: '#93a862',
					500: '#606C38',
					600: '#4d5a2d',
					700: '#3c4624',
					800: '#283618',
					900: '#1a2410',
				},
				'deep-forest': {
					DEFAULT: '#283618',
					50: '#f2f4ee',
					100: '#dce2d2',
					200: '#b8c4a6',
					300: '#8da073',
					400: '#5e7a42',
					500: '#3c5224',
					600: '#32441f',
					700: '#283618',
					800: '#1e2812',
					900: '#141a0c',
				},
				cream: {
					DEFAULT: '#FEFAE0',
					50: '#FFFDF5',
					100: '#FEFAE0',
					200: '#FDF5C7',
					300: '#FCEEA8',
					400: '#FBE789',
					500: '#F8DD5F',
				},
				sand: {
					DEFAULT: '#DDA15E',
					50: '#fdf6ed',
					100: '#faebd4',
					200: '#f5d5a8',
					300: '#eebb76',
					400: '#DDA15E',
					500: '#d48b3e',
					600: '#c07230',
					700: '#a05a28',
					800: '#834827',
					900: '#6c3b23',
				},
				burnt: {
					DEFAULT: '#BC6C25',
					50: '#fdf4ec',
					100: '#fae4cf',
					200: '#f4c79e',
					300: '#eda463',
					400: '#d68538',
					500: '#BC6C25',
					600: '#a35a1e',
					700: '#87471a',
					800: '#6f3a1a',
					900: '#5c3019',
				},
				// Neutrals
				surface: {
					DEFAULT: '#FFFFFF',
					secondary: '#F5F5F0',
					border: '#E5E5DC',
				},
				body: {
					DEFAULT: '#343A30',
					muted: '#77786F',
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
				'card': '0 1px 3px 0 rgba(40, 54, 24, 0.06), 0 1px 2px -1px rgba(40, 54, 24, 0.06)',
				'card-hover': '0 4px 6px -1px rgba(40, 54, 24, 0.08), 0 2px 4px -2px rgba(40, 54, 24, 0.06)',
				'sidebar': '2px 0 8px -2px rgba(40, 54, 24, 0.1)',
				'dropdown': '0 4px 12px rgba(40, 54, 24, 0.12)',
				'modal': '0 20px 60px rgba(40, 54, 24, 0.15)',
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

