/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F8FAF9",
        obsidian: "#0B0F0D",
        "obsidian-card": "#121916",
        "obsidian-line": "#223029",
        steel: {
          100: "#F1F5F4",
          200: "#E2E8F0",
          300: "#CBD5E1",
          500: "#64748B",
          600: "#475569",
          700: "#334155",
          900: "#0F172A",
        },
        emerald: {
          600: "#15803D",
          500: "#22C55E",
          700: "#166534",
          50: "#ECFDF5",
          950: "#052E16",
        },
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"IBM Plex Mono"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
