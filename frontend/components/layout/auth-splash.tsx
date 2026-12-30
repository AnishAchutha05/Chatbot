import { Loader2Icon } from "lucide-react";

import { PixelLogo } from "@/components/brand/pixel-logo";

export function AuthSplash({ label = "Preparing your portal…" }: { label?: string }) {
  return (
    <div className="flex min-h-svh items-center justify-center px-6">
      <div className="tactile-card-strong flex items-center gap-4 px-5 py-4">
        <PixelLogo />
        <div>
          <p className="font-display text-lg leading-tight">Student Academic Assistant</p>
          <p className="mt-0.5 flex items-center gap-1.5 text-xs text-muted-foreground">
            <Loader2Icon className="size-3.5 animate-spin" aria-hidden="true" />
            {label}
          </p>
        </div>
      </div>
    </div>
  );
}
