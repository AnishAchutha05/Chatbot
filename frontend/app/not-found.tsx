import Link from "next/link";
import { ArrowLeftIcon } from "lucide-react";

import { PixelLogo } from "@/components/brand/pixel-logo";
import { buttonVariants } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="flex min-h-svh items-center justify-center px-5 py-12">
      <div className="tactile-card-strong w-full max-w-md p-7 text-center">
        <div className="mx-auto mb-4 flex size-14 items-center justify-center">
          <PixelLogo className="size-14 rounded-2xl" />
        </div>
        <p className="eyebrow">Page not found</p>
        <h1 className="mt-2 font-display text-4xl">This page isn’t on the map.</h1>
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
          The page you’re looking for may have moved. Head back to your AI Assistant or dashboard.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-2.5">
          <Link href="/assistant" className={buttonVariants({ variant: "default" })}>
            <ArrowLeftIcon className="size-4" aria-hidden="true" />
            Back to Assistant
          </Link>
          <Link href="/dashboard" className={buttonVariants({ variant: "outline" })}>
            Open Dashboard
          </Link>
        </div>
      </div>
    </main>
  );
}
