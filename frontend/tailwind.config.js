/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: '#1B1740', soft: '#2B2660', mute: '#6B6890' },
        stage: { DEFAULT: '#5B3DF5', dark: '#4529D6', tint: '#ECE8FF' },
        spot: { DEFAULT: '#FFB400', tint: '#FFF3D1' },
        paper: '#F4F2FB',
        danger: { DEFAULT: '#C8243B', tint: '#FDE8EB' },
        ok: { DEFAULT: '#12805A', tint: '#DDF4EA' },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        sans: ['Figtree', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
