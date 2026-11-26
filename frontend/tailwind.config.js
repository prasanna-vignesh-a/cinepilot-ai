/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        cinema: {
          950: "#070a0f",
          900: "#0d121c",
          850: "#121927",
          800: "#182235",
          700: "#22314a",
          600: "#324669",
          gold: "#f59e0b",
          amber: "#d97706",
          glow: "#38bdf8"
        }
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        screenGlow: "0 -15px 40px -5px rgba(56, 189, 248, 0.25)",
        goldGlow: "0 0 25px rgba(245, 158, 11, 0.3)",
      }
    },
  },
  plugins: [],
};
