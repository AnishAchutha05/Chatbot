"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { AttendanceItem } from "@/types/api";

function barFill(percentage: number): string {
  if (percentage >= 85) return "#7F907C";
  if (percentage >= 75) return "#FFD700";
  return "#B4553F";
}

export function AttendanceBarChart({ subjects }: { subjects: AttendanceItem[] }) {
  const data = subjects.map((subject) => ({
    code: subject.subject_code,
    name: subject.subject_name,
    percentage: Math.round(subject.attendance_percentage * 10) / 10,
  }));

  return (
    <div className="h-72 w-full" role="img" aria-label="Subject-wise attendance bar chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 4, left: -16, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke="rgba(0,0,0,0.08)" strokeDasharray="3 3" />
          <XAxis
            dataKey="code"
            tickLine={false}
            axisLine={{ stroke: "rgba(0,0,0,0.18)" }}
            tick={{ fontSize: 11, fill: "#403E3D", fontWeight: 600 }}
            interval={0}
            angle={data.length > 5 ? -25 : 0}
            textAnchor={data.length > 5 ? "end" : "middle"}
            height={data.length > 5 ? 54 : 30}
          />
          <YAxis
            domain={[0, 100]}
            ticks={[0, 25, 50, 75, 100]}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 11, fill: "#706B67" }}
            tickFormatter={(value: number) => `${value}%`}
            width={44}
          />
          <Tooltip
            cursor={{ fill: "rgba(234,226,210,0.55)" }}
            formatter={(value) => [`${Number(value).toFixed(1)}%`, "Attendance"]}
            labelFormatter={(label) => {
              const match = data.find((item) => item.code === label);
              return match ? `${match.code} · ${match.name}` : String(label);
            }}
            contentStyle={{
              borderRadius: 12,
              border: "1.5px solid #000000",
              background: "#FFFFFF",
              boxShadow: "2px 2px 0 0 rgba(64,62,61,0.85)",
              fontSize: 12,
              color: "#403E3D",
            }}
          />
          <Bar dataKey="percentage" name="Attendance" maxBarSize={46} radius={[6, 6, 2, 2]} isAnimationActive={false}>
            {data.map((entry) => (
              <Cell key={entry.code} fill={barFill(entry.percentage)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
