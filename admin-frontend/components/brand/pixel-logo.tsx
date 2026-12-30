import { cn } from "@/lib/utils";

/**
 * Pixel-stack mark used for the portal identity.
 * Deliberately abstract (no characters or third-party art).
 */
export function PixelLogo({
  className,
  tone = "gold",
}: {
  className?: string;
  tone?: "gold" | "dark";
}) {
  const isGold = tone === "gold";
  return (
    <span
      className={cn(
        "inline-flex size-10 shrink-0 items-center justify-center rounded-xl border-[1.5px] border-black",
        isGold ? "bg-accent text-charcoal" : "bg-charcoal text-accent",
        className,
      )}
      aria-hidden="true"
    >
      <svg viewBox="0 0 7 7" className="size-5" shapeRendering="crispEdges">
        <g fill="currentColor">
          <rect x="1" y="0" width="5" height="1" />
          <rect x="0" y="1" width="2" height="1" />
          <rect x="2" y="2" width="3" height="1" />
          <rect x="5" y="3" width="2" height="1" />
          <rect x="2" y="4" width="3" height="1" />
          <rect x="0" y="5" width="2" height="1" />
          <rect x="1" y="6" width="5" height="1" />
        </g>
      </svg>
    </span>
  );
}

export function PixelStar({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 9 9"
      className={cn("size-4", className)}
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <g fill="currentColor">
        <rect x="4" y="0" width="1" height="1" />
        <rect x="3" y="1" width="3" height="1" />
        <rect x="2" y="2" width="5" height="1" />
        <rect x="0" y="3" width="2" height="1" />
        <rect x="7" y="3" width="2" height="1" />
        <rect x="0" y="4" width="1" height="1" />
        <rect x="4" y="4" width="1" height="1" />
        <rect x="8" y="4" width="1" height="1" />
        <rect x="0" y="5" width="2" height="1" />
        <rect x="7" y="5" width="2" height="1" />
        <rect x="2" y="6" width="5" height="1" />
        <rect x="3" y="7" width="3" height="1" />
        <rect x="4" y="8" width="1" height="1" />
      </g>
    </svg>
  );
}

/** A pixel-art cloud + gold spark accent used in empty/hero illustrations. */
export function PixelCloudHero({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 64 40"
      className={cn("w-full", className)}
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <g fill="#FFFFFF" stroke="#000000" strokeOpacity="0.14" strokeWidth="0.4">
        <rect x="20" y="4" width="12" height="4" />
        <rect x="30" y="0" width="14" height="4" />
        <rect x="38" y="6" width="8" height="4" />
        <rect x="12" y="8" width="40" height="4" />
        <rect x="8" y="12" width="46" height="4" />
        <rect x="6" y="16" width="50" height="4" />
      </g>
      <g fill="#EAE2D2">
        <rect x="12" y="20" width="8" height="4" />
        <rect x="20" y="20" width="10" height="4" />
        <rect x="30" y="20" width="8" height="4" />
        <rect x="38" y="20" width="8" height="4" />
        <rect x="46" y="20" width="4" height="4" />
      </g>
      <g fill="#DDE5D8">
        <rect x="16" y="12" width="10" height="4" />
        <rect x="28" y="8" width="10" height="4" />
      </g>
      <g fill="#403E3D">
        <rect x="24" y="14" width="2" height="2" />
        <rect x="36" y="14" width="2" height="2" />
        <rect x="30" y="16" width="2" height="2" />
      </g>
      <g fill="#FFD700" stroke="#403E3D" strokeWidth="0.4">
        <rect x="48" y="2" width="2" height="2" />
        <rect x="47" y="3" width="4" height="2" />
        <rect x="46" y="4" width="6" height="2" />
        <rect x="47" y="5" width="4" height="2" />
        <rect x="48" y="6" width="2" height="2" />
      </g>
      <g fill="#8B9AA4">
        <rect x="8" y="26" width="2" height="2" />
        <rect x="54" y="28" width="2" height="2" />
        <rect x="4" y="10" width="2" height="2" fill="#FFD700" />
      </g>
    </svg>
  );
}
