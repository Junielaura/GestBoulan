import type { Config } from "tailwindcss";

export default {
  content: [
    "./app/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
    "./components/ui/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-geist-sans)"],
        mono: ["var(--font-geist-mono)"],
        display: ["var(--font-fraunces)"],
      },
      colors: {
        brand: {
          DEFAULT: "#0E8C8C",
          hover: "#0D7A7A",
          deep: "#0A5C5C",
        },
        harvest: {
          DEFAULT: "#D97706",
          soft: "#F5E6C8",
        },
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
      },
    },
  },
  plugins: [],
} satisfies Config;
