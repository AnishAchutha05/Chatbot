/**
 * Original pixel-art cloud atmosphere built from a coarse pixel grid.
 * Decorative only: hidden from assistive tech, low-contrast, reduced-motion safe.
 */

function CloudSvg({
  className,
  fill = "#FFFFFF",
  shade = "#E7DCC9",
  accent = "#DDE5D8",
}: {
  className?: string;
  fill?: string;
  shade?: string;
  accent?: string;
}) {
  return (
    <svg
      viewBox="0 0 56 24"
      className={className}
      aria-hidden="true"
      focusable="false"
      shapeRendering="crispEdges"
    >
      {/* top wisps */}
      <g fill={fill} stroke="#403E3D" strokeOpacity="0.1" strokeWidth="0.35">
        <rect x="16" y="4" width="10" height="4" />
        <rect x="24" y="0" width="10" height="4" />
        <rect x="32" y="4" width="8" height="4" />
        <rect x="10" y="8" width="36" height="4" />
        <rect x="6" y="12" width="44" height="4" />
        <rect x="4" y="16" width="48" height="4" />
      </g>
      {/* inner blocks */}
      <g fill={accent} opacity="0.7">
        <rect x="12" y="12" width="8" height="4" />
        <rect x="20" y="8" width="12" height="4" />
        <rect x="32" y="12" width="8" height="4" />
      </g>
      {/* pixel dither along the bottom */}
      <g fill={shade}>
        <rect x="10" y="20" width="6" height="4" />
        <rect x="16" y="20" width="14" height="4" />
        <rect x="30" y="20" width="10" height="4" />
        <rect x="40" y="20" width="4" height="4" />
        <rect x="2" y="20" width="4" height="4" opacity="0.7" />
      </g>
      {/* tiny floating pixel flecks */}
      <g fill={shade} opacity="0.8">
        <rect x="50" y="8" width="2" height="2" />
        <rect x="46" y="4" width="2" height="2" />
        <rect x="2" y="8" width="2" height="2" />
      </g>
    </svg>
  );
}

export function PixelClouds() {
  return (
    <div className="pixel-clouds pixel-grid" aria-hidden="true">
      <CloudSvg className="pixel-cloud pixel-cloud--one" />
      <CloudSvg
        className="pixel-cloud pixel-cloud--two"
        fill="#FAF6EE"
        shade="#DDE5D8"
        accent="#FFFFFF"
      />
      <CloudSvg
        className="pixel-cloud pixel-cloud--three"
        fill="#FFFFFF"
        shade="#D9E1D5"
        accent="#FAF6EE"
      />
      <CloudSvg
        className="pixel-cloud pixel-cloud--four"
        fill="#F7F2E8"
        shade="#E1E7EA"
        accent="#FFFFFF"
      />
      {/* Sparse pixel stars for quiet texture */}
      <svg
        className="pointer-events-none absolute left-[8%] top-[14%] h-5 w-5 opacity-50"
        viewBox="0 0 5 5"
        shapeRendering="crispEdges"
      >
        <g fill="#FFD700">
          <rect x="2" y="0" width="1" height="1" />
          <rect x="1" y="1" width="3" height="1" />
          <rect x="0" y="2" width="5" height="1" />
          <rect x="1" y="3" width="3" height="1" />
          <rect x="2" y="4" width="1" height="1" />
        </g>
      </svg>
      <svg
        className="pointer-events-none absolute right-[9%] top-[58%] h-4 w-4 opacity-40"
        viewBox="0 0 5 5"
        shapeRendering="crispEdges"
      >
        <g fill="#403E3D">
          <rect x="2" y="0" width="1" height="1" />
          <rect x="1" y="1" width="3" height="1" />
          <rect x="0" y="2" width="5" height="1" />
          <rect x="1" y="3" width="3" height="1" />
          <rect x="2" y="4" width="1" height="1" />
        </g>
      </svg>
    </div>
  );
}
