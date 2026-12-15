import type { Config } from "tailwindcss";

export default {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#131314",
        sidebar: "#1E1F20",
        surface: "#282A2C",
        "surface-2": "#333537",
        "surface-3": "#1E1F20",
        foreground: "#FFFFFF",
        accent: "#FF0090",
        "accent-soft": "#ff4db2",
        gold: "#D4A853",
        danger: "#FF4D5A",
        success: "#4ADE80",
        muted: "#B8BDBE",
        border: "#3C4043",
      },
      fontFamily: {
        sans: ["var(--font-google-sans-flex)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 24px rgba(255, 0, 144, 0.25)",
        "glow-sm": "0 0 12px rgba(255, 0, 144, 0.2)",
      },
      keyframes: {
        "pulse-soft": {
          "0%, 100%": { opacity: "0.4" },
          "50%": { opacity: "1" },
        },
        shine: {
          "0%": { backgroundPosition: "0% 0%" },
          "50%": { backgroundPosition: "100% 100%" },
          "100%": { backgroundPosition: "0% 0%" },
        },
      },
      animation: {
        "pulse-soft": "pulse-soft 1.4s ease-in-out infinite",
        shine: "shine var(--duration) infinite linear",
      },
    },
  },
  plugins: [],
} satisfies Config;
