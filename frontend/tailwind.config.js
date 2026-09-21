/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        'graph-product': '#3b82f6',
        'graph-category': '#10b981',
        'graph-brand': '#f59e0b',
        'graph-supplier': '#ef4444',
        'graph-related': '#8b5cf6',
        'graph-out-of-stock': '#6b7280',
      },
    },
  },
  plugins: [],
};
