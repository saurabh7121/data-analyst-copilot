/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f3f5f0',
          100: '#e4e8de',
          500: '#355718',
          600: '#243d0f',
          700: '#1b2e0b',
        },
        interior: {
          forest: '#243d0f',
          taupe: '#b1af9e',
          silver: '#c2c2c2',
          stone: '#d4d3d1',
        }
      }
    },
  },
  plugins: [],
}
