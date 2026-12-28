import { Suspense } from "react";
import type { Metadata } from "next";

import { Skeleton } from "@/components/ui/skeleton";
import { AssistantWorkspace } from "@/features/assistant/assistant-workspace";

// Auth is resolved client-side (cookie session), so route segments opt out of
// server-render instant-navigation validation.
export const instant = false;

export const metadata: Metadata = {
  title: "AI Assistant",
  description: "Ask about attendance, assignments, syllabus and your academic record.",
};

function AssistantFallback() {
  return (
    <div className="flex h-full min-h-[30rem] gap-3">
      <div className="hidden w-64 shrink-0 rounded-2xl border-[1.5px] border-black bg-white/80 p-4 lg:block">
        <Skeleton className="h-4 w-24 bg-cream-deep/80" />
        <Skeleton className="mt-3 h-10 w-full bg-cream-deep/70" />
        <div className="mt-4 space-y-2">
          <Skeleton className="h-14 w-full bg-cream/80" />
          <Skeleton className="h-14 w-full bg-cream/80" />
          <Skeleton className="h-14 w-full bg-cream/80" />
        </div>
      </div>
      <div className="flex-1 rounded-2xl border-[1.5px] border-black bg-white/80 p-6">
        <Skeleton className="mx-auto h-32 w-48 rounded-2xl bg-cream/80" />
        <Skeleton className="mx-auto mt-5 h-8 w-72 max-w-full bg-cream-deep/70" />
        <Skeleton className="mx-auto mt-3 h-4 w-96 max-w-full bg-cream/80" />
      </div>
    </div>
  );
}

export default function AssistantPage() {
  return (
    <Suspense fallback={<AssistantFallback />}>
      <AssistantWorkspace />
    </Suspense>
  );
}