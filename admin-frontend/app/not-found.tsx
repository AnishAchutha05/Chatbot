import Link from "next/link";
import { ArrowLeftIcon } from "lucide-react";

import { PixelLogo } from "@/components/brand/pixel-logo";
import { buttonVariants } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="flex min-h-svh items-center justify-center px-6 py-12">
      <div className="tactile-card-strong w-full max-w-md px-6 py-8 text-center">
        <PixelLogo tone="dark" className="mx-auto size-12" />
        <p className="eyebrow mt-4">Page not found</p>
        <h1 className="mt-1 font-display text-3xl">This page isn’t in the console.</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Use the admin navigation to return to an active section.
        </p>
        <Link href="/dashboard" className={buttonVariants({ className: "mt-5" })}>
          <ArrowLeftIcon className="size-4" aria-hidden="true" />
          Back to dashboard
        </Link>
      </div>
    </main>
  );
}
