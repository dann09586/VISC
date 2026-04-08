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
          50: '#F2F8FD',
          100: '#E3EFFB',
          200: '#C1DEF6',
          300: '#8BC4EF',
          400: '#4DA2E4',
          500: '#2385D5',
          600: '#1565B4',
          700: '#115194',
          800: '#114479',
          900: '#133A65',
          950: '#0E2646',
        },
        accent: {
          50: '#F0FDF6',
          100: '#DCFCE9',
          200: '#BCF6D6',
          300: '#86EAB9',
          400: '#4AD499',
          500: '#22B87F',
          600: '#149463',
          700: '#127651',
          800: '#125E43',
          900: '#104D38',
          950: '#082B1F',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Outfit', 'sans-serif'],
      },
      backdropBlur: {
        xs: '2px',
      },
      animation: {
        'float': 'float 6s ease-in-out infinite',
        'pulse-soft': 'pulseSoft 3s ease-in-out infinite',
        'slide-up': 'slideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1)',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: 1 },
          '50%': { opacity: 0.7 },
        },
        slideUp: {
          '0%': { opacity: 0, transform: 'translateY(20px)' },
          '100%': { opacity: 1, transform: 'translateY(0)' },
        }
      }
    },
  },
  plugins: [],
}
