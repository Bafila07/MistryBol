/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        garage: { 950: '#0F172A', 900: '#111C31', 800: '#1E293B', 700: '#334155' },
        amber: { garage: '#F59E0B' },
      },
      boxShadow: {
        glow: '0 0 35px rgba(245, 158, 11, 0.18)',
        card: '0 16px 40px rgba(2, 6, 23, 0.24)',
      },
      animation: {
        'mic-pulse': 'micPulse 1.5s ease-out infinite',
        'soft-in': 'softIn 240ms ease-out both',
      },
      keyframes: {
        micPulse: {
          '0%': { boxShadow: '0 0 0 0 rgba(248, 113, 113, 0.55)' },
          '70%': { boxShadow: '0 0 0 18px rgba(248, 113, 113, 0)' },
          '100%': { boxShadow: '0 0 0 0 rgba(248, 113, 113, 0)' },
        },
        softIn: { from: { opacity: '0', transform: 'translateY(8px)' }, to: { opacity: '1', transform: 'translateY(0)' } },
      },
    },
  },
  plugins: [],
};
