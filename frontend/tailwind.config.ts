import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#080D1B",
        surface: "#10182B",
        "surface-elevated": "#16213B",
        primary: {
          DEFAULT: "#7C5CFC",
          foreground: "#F8FAFC",
        },
        secondary: {
          DEFAULT: "#21B8FF",
          foreground: "#080D1B",
        },
        success: "#22C55E",
        warning: "#F59E0B",
        danger: "#EF4444",
        foreground: "#F8FAFC",
        muted: {
          DEFAULT: "#1A2540",
          foreground: "#94A3B8",
        },
        border: "rgba(148, 163, 184, 0.14)",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.25rem",
      },
      boxShadow: {
        glass: "0 20px 50px rgba(2, 6, 23, 0.55)",
        glow: "0 0 40px rgba(124, 92, 252, 0.18)",
      },
    },
  },
  plugins: [],
};

export default config;
