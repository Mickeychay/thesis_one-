/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Design Sense: Sharp production slate palette
        navy: {
          900: '#0B0E14',
          800: '#0F172A',
          700: '#111827',
          600: '#1E293B',
        },
        slate: {
          50: '#F8FAFC',
          100: '#F1F5F9',
          200: '#E2E8F0',
          300: '#CBD5E1',
          400: '#94A3B8',
          500: '#64748B',
          600: '#475569',
          700: '#334155',
          800: '#1E293B',
        },
        // Cool electric accent
        sky: {
          400: '#38BDF8',
          500: '#0EA5E9',
        },
        cyan: {
          400: '#22D3EE',
          500: '#06B6D4',
        },
        teal: {
          400: '#2DD4BF',
          500: '#14B8A6',
        },
        // Warm action accent
        orange: {
          400: '#FB923C',
          500: '#F97316',
        },
        amber: {
          400: '#FBBF24',
          500: '#F59E0B',
        },
        brass: {
          400: '#D4AF6E',
          500: '#C9A24B',
        },
        // Status colors
        emerald: {
          400: '#34D399',
          500: '#10B981',
        },
        red: {
          400: '#F87171',
          500: '#EF4444',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['IBM Plex Mono', 'Monaco', 'Courier New', 'monospace'],
      },
      fontSize: {
        '2xs': ['0.625rem', { lineHeight: '0.875rem' }],
      },
      borderRadius: {
        'md': '0.5rem',
        'lg': '0.75rem',
      },
      boxShadow: {
        'lift': '0 4px 12px rgba(0, 0, 0, 0.15)',
        'lift-lg': '0 8px 24px rgba(0, 0, 0, 0.2)',
      },
      animation: {
        'pulse-cyan': 'pulse-cyan 0.6s ease-in-out',
        'pulse-orange': 'pulse-orange 0.6s ease-in-out',
      },
      keyframes: {
        'pulse-cyan': {
          '0%, 100%': { boxShadow: '0 0 0 0 rgba(34, 211, 238, 0)' },
          '50%': { boxShadow: '0 0 0 8px rgba(34, 211, 238, 0.4)' },
        },
        'pulse-orange': {
          '0%, 100%': { boxShadow: '0 0 0 0 rgba(249, 115, 22, 0)' },
          '50%': { boxShadow: '0 0 0 8px rgba(249, 115, 22, 0.4)' },
        },
      },
    },
  },
  plugins: [],
}
