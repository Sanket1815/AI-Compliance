import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f4ff',
          100: '#dce6ff',
          200: '#bfd0ff',
          300: '#94b0ff',
          400: '#6285ff',
          500: '#3b5bdb',
          600: '#364fc7',
          700: '#2f44af',
          800: '#253588',
          900: '#1e2a6e',
        },
        surface: {
          DEFAULT: '#0f1117',
          raised: '#161b27',
          overlay: '#1e2435',
          border: '#2a3148',
          hover: '#242a3e',
        },
        severity: {
          critical: '#ff4757',
          'critical-bg': '#2d0a0e',
          high: '#ffa502',
          'high-bg': '#2d1a00',
          medium: '#eccc68',
          'medium-bg': '#2d2600',
          low: '#7bed9f',
          'low-bg': '#0a2d15',
          info: '#70a1ff',
          'info-bg': '#0a1530',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      animation: {
        'pulse-slow': 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.2s ease-in-out',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideIn: {
          '0%': { transform: 'translateX(-10px)', opacity: '0' },
          '100%': { transform: 'translateX(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [],
} satisfies Config
