/**
 * Central design tokens for the Student Portal.
 *
 * Visual direction: Editorial Minimalism × Pixel-Art Atmosphere × Tactile UI.
 * Keep raw values centralized here; globals.css mirrors these as CSS variables.
 */
export const themeTokens = {
  colors: {
    // Approved core palette
    primaryText: "#403E3D",
    accent: "#FFD700",
    surface: "#FFFFFF",
    border: "#000000",

    // Warm editorial support palette
    cream: "#F4EEE2",
    creamDeep: "#EAE2D2",
    ivory: "#FAF6EE",
    beige: "#E7DCC9",
    charcoal: "#1E1C1B",
    charcoalSoft: "#2B2826",

    // Muted supporting tones
    sage: "#7F907C",
    sageSoft: "#DDE5D8",
    blueGrey: "#8B9AA4",
    blueGreySoft: "#E1E7EA",
    terracotta: "#B4553F",
    terracottaSoft: "#F6E2DC",
  },
  fonts: {
    display: "Google Sans Flex",
    body: "Google Sans Flex",
  },
  radii: {
    card: "1rem",
    control: "0.75rem",
    pill: "999px",
  },
  shadows: {
    tactile: "3px 3px 0 0 rgba(64, 62, 61, 0.9)",
    tactileSoft: "2px 2px 0 0 rgba(64, 62, 61, 0.14)",
    rail: "5px 5px 0 0 rgba(30, 28, 27, 0.16)",
  },
} as const;
