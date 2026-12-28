import type { Metadata, Viewport } from "next";
import { ThemeProvider } from "next-themes";

import "./globals.css";
import { davinci, googleSansFlex } from "@/app/fonts";
import { PixelClouds } from "@/components/atmosphere/pixel-clouds";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AuthProvider } from "@/features/auth/auth-provider";

export const metadata: Metadata = {
  title: {
    default: "Student Academic Assistant",
    template: "%s · Student Academic Assistant",
  },
  description:
    "Ask about attendance, assignments and syllabus, and keep track of your academic record in one calm student portal.",
};

export const viewport: Viewport = {
  themeColor: "#F4EEE2",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${davinci.variable} ${googleSansFlex.variable}`}
    >
      <body>
        <ThemeProvider
          attribute="class"
          defaultTheme="light"
          forcedTheme="light"
          enableSystem={false}
          disableTransitionOnChange
        >
          <TooltipProvider>
            <AuthProvider>
              <PixelClouds />
              <div className="relative z-10 min-h-svh">{children}</div>
              <Toaster position="top-center" />
            </AuthProvider>
          </TooltipProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
