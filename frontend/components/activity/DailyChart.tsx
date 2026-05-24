"use client";

import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const TICK = { fill: "var(--muted)", fontSize: 11 };

function Tip({ active, payload, label }: { active?: boolean; payload?: { value: number }[]; label?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded border border-line bg-panel px-2 py-1 font-mono text-xs">
      {label}: {payload[0].value} question{payload[0].value === 1 ? "" : "s"}
    </div>
  );
}

export function DailyChart({ days }: { days: { date: string; count: number }[] }) {
  return (
    <div className="h-40" role="img" aria-label={`Questions per day, ${days.reduce((s, d) => s + d.count, 0)} in the last ${days.length} days`}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={days} margin={{ top: 4, right: 0, bottom: 0, left: -20 }}>
          <XAxis dataKey="date" tick={TICK} tickLine={false} axisLine={{ stroke: "var(--line)" }}
            tickFormatter={(d: string) => d.slice(5)} interval={6} />
          <YAxis tick={TICK} tickLine={false} axisLine={false} allowDecimals={false} />
          <Tooltip content={<Tip />} cursor={{ fill: "var(--panel)" }} />
          <Bar dataKey="count" fill="var(--accent)" radius={[2, 2, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
