"use client";

export function StreamingIndicator({ label = "Thinking" }: { label?: string }) {
  return (
    <div className="inline-flex items-center gap-2 text-sm text-white/60" aria-live="polite">
      <span className="flex items-center gap-1">
        <span className="h-1.5 w-1.5 rounded-full bg-[#FF0090] animate-[pulse-soft_1.2s_ease-in-out_infinite]" />
        <span className="h-1.5 w-1.5 rounded-full bg-[#FF0090]/80 animate-[pulse-soft_1.2s_ease-in-out_0.2s_infinite]" />
        <span className="h-1.5 w-1.5 rounded-full bg-[#FF0090]/60 animate-[pulse-soft_1.2s_ease-in-out_0.4s_infinite]" />
      </span>
      <span>{label}</span>
    </div>
  );
}
