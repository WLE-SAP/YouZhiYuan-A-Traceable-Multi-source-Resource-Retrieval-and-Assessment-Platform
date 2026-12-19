import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: "#f5f1e8",
        "paper-deep": "#ebe4d6",
        ink: "#1c2b27",
        moss: "#1f6b58",
        "moss-dark": "#154c3f",
        mosslight: "#dcebe3",
        rust: "#b4532f",
        amber: "#b47a25",
        line: "#d9d1c1",
        muted: "#68736d",
      },
      fontFamily: {
        sans: [
          "Inter",
          "Noto Sans SC",
          "PingFang SC",
          "Microsoft YaHei",
          "system-ui",
          "sans-serif",
        ],
        serif: [
          "Noto Serif SC",
          "Source Han Serif SC",
          "Songti SC",
          "SimSun",
          "Georgia",
          "serif",
        ],
      },
      boxShadow: {
        paper: "0 1px 0 rgba(28,43,39,0.04), 0 18px 50px -30px rgba(28,43,39,0.35)",
        lift: "0 22px 50px -26px rgba(21,76,63,0.35)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-800px 0" },
          "100%": { backgroundPosition: "800px 0" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.45s ease-out both",
        shimmer: "shimmer 1.6s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;

