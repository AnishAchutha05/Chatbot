import localFont from "next/font/local";

/** Local display face — titles, headings, subheadings and highlighted words. */
export const davinci = localFont({
  src: [
    {
      path: "../public/fonts/Davinci/Davinci.ttf",
      weight: "400",
      style: "normal",
    },
  ],
  variable: "--font-davinci",
  display: "swap",
  fallback: ["Georgia", "serif"],
});

/** Local variable body face — all remaining interface and data text. */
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
