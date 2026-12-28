import type { Metadata, Viewport } from "next";
import { ThemeProvider } from "next-themes";

import "./globals.css";
import { davinci, googleSansFlex } from "@/app/fonts";
import { PixelClouds } from "@/components/atmosphere/pixel-clouds";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AdminAuthProvider } from "@/features/auth/admin-auth-provider";

export const metadata: Metadata = {
  title: {
    default: "Admin Portal · Student Academic Assistant",
    template: "%s · Admin Portal",
  },
  description: "Private academic administration console for the Student Academic Assistant.",
  robots: { index: false, follow: false },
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
            <AdminAuthProvider>
              <PixelClouds />
              <div className="relative z-10 min-h-svh">{children}</div>
              <Toaster position="top-center" />
            </AdminAuthProvider>
          </TooltipProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
