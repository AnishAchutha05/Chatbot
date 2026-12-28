"use client";

import { RefreshCwIcon, TriangleAlertIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/format";
import { cn } from "@/lib/utils";

export function ErrorPanel({
  title = "We couldn’t load this section",
  error,
  onRetry,
  compact = false,
  className,
}: {
  title?: string;
  error: unknown;
  onRetry?: () => void;
  compact?: boolean;
  className?: string;
}) {
  return (
    <div
      role="alert"
      className={cn(
        "tactile-card flex flex-col items-start gap-3 border-terracotta/35 bg-terracotta-soft/70",
        compact ? "p-4" : "p-6 sm:flex-row sm:items-center sm:justify-between",
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black bg-white text-terracotta">
          <TriangleAlertIcon className="size-4" aria-hidden="true" />
        </span>
        <div>
          <p className="font-display text-lg leading-tight text-foreground">{title}</p>
          <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
            {errorMessage(error)}
          </p>
        </div>
      </div>
      {onRetry && (
        <Button type="button" variant="outline" size="sm" onClick={onRetry} className="shrink-0">
          <RefreshCwIcon className="size-3.5" aria-hidden="true" />
          Try again
        </Button>
      )}
    </div>
  );
}
