export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'] },
      colors: {
        night: { 950: '#070b1f', 900: '#0b1230', 800: '#121a43', 700: '#1b2658', 600: '#2a3677' },
        aurora: { violet: '#8b6cff', cyan: '#22d3ee', ice: '#e8f1ff' },
      },
    },
  },
  plugins: [],
}
