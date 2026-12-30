import localFont from "next/font/local";

/** Local variable face used for all interface and display text. */
export const googleSansFlex = localFont({
  src: [
    {
      path: "../public/fonts/Google_Sans_Flex/GoogleSansFlex-VariableFont_ROND,opsz,slnt,wdth,wght.ttf",
      weight: "100 900",
      style: "normal",
    },
  ],
  variable: "--font-google-sans-flex",
  display: "swap",
  fallback: ["system-ui", "sans-serif"],
  adjustFontFallback: false,
});
