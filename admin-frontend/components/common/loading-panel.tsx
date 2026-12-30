import { Loader2Icon } from "lucide-react";

import { Skeleton } from "@/components/ui/skeleton";

export function TableLoading({ rows = 5, label = "Loading records…" }: { rows?: number; label?: string }) {
  return (
    <div className="tactile-card overflow-hidden" aria-busy="true" aria-label={label} role="status">
      <div className="flex items-center gap-2 border-b-[1.5px] border-black/10 bg-ivory px-4 py-3 text-xs font-medium text-muted-foreground">
        <Loader2Icon className="size-3.5 animate-spin" aria-hidden="true" />
        {label}
      </div>
      <div className="divide-y divide-black/10">
        {Array.from({ length: rows }).map((_, index) => (
          <div key={index} className="flex items-center gap-4 px-4 py-3.5">
            <Skeleton className="h-4 w-24" />
            <Skeleton className="h-4 flex-1" />
            <Skeleton className="hidden h-4 w-28 sm:block" />
            <Skeleton className="h-6 w-16 rounded-full" />
          </div>
        ))}
      </div>
    </div>
  );
}
