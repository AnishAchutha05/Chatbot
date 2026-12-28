"use client";

import { Cell, Pie, PieChart } from "recharts";

import { formatPercent } from "@/lib/format";

export function AttendanceDonut({
  percentage,
  size = 168,
  thickness = 22,
}: {
  percentage: number;
  size?: number;
  thickness?: number;
}) {
  const safe = Math.max(0, Math.min(100, Number.isFinite(percentage) ? percentage : 0));
  const data = [
    { name: "Attended", value: safe, fill: "#FFD700" },
    { name: "Remaining", value: 100 - safe, fill: "#EAE2D2" },
  ];

  return (
    <div
      className="relative mx-auto shrink-0"
      style={{ width: size, height: size }}
      role="img"
      aria-label={`Overall attendance ${formatPercent(safe)}`}
    >
      <PieChart width={size} height={size}>
        <Pie
          data={data}
          dataKey="value"
          cx="50%"
          cy="50%"
          innerRadius={size / 2 - thickness}
          outerRadius={size / 2 - 4}
          startAngle={90}
          endAngle={-270}
          stroke="#000000"
          strokeWidth={1.5}
          isAnimationActive={false}
        >
          {data.map((entry) => (
            <Cell key={entry.name} fill={entry.fill} />
          ))}
        </Pie>
      </PieChart>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-3xl leading-none text-foreground">
          {formatPercent(safe)}
        </span>
        <span className="mt-1 text-[0.62rem] font-semibold tracking-[0.14em] text-muted-foreground uppercase">
          Overall
        </span>
      </div>
    </div>
  );
}
