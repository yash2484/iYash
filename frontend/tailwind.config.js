/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          dark: '#5a2b29',
          accent: '#9c5924',
          secondary: '#cb9960',
          light: '#e7d7ad',
          sage: '#b0b397',
        },
        surface: {
          dark: '#1a1210',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
