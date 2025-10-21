"use client";

import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";

interface SourceVolume { source: string; count: number }
interface DailyVolume  { date: string; count: number }

interface AnalyticsData {
  project_id: string;
  total_queries: number;
  avg_latency_ms: number;
  avg_faithfulness: number | null;
  top_sources: SourceVolume[];
  daily_volume: DailyVolume[];
}

interface Props {
  open: boolean;
  onClose: () => void;
  data: AnalyticsData | null;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-zinc-700 bg-zinc-900/90 px-3 py-2 text-xs backdrop-blur">
      <p className="mb-1 text-zinc-500">{label}</p>
      {payload.map((p: any) => (
        <p key={p.name} style={{ color: p.color }}>{p.name}: {p.value}</p>
      ))}
    </div>
  );
};

export function AnalyticsDashboard({ open, onClose, data }: Props) {
  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-3xl border-zinc-800 bg-zinc-950 text-zinc-100">
        <DialogHeader>
          <DialogTitle className="text-zinc-100">Analytics</DialogTitle>
        </DialogHeader>

        {data && (
          <div className="space-y-6">
            <div className="grid grid-cols-3 gap-4">
              {[
                { label: "Total queries", value: data.total_queries },
                { label: "Avg latency", value: `${data.avg_latency_ms}ms` },
                { label: "Avg faithfulness", value: data.avg_faithfulness != null ? `${(data.avg_faithfulness * 100).toFixed(0)}%` : "—" },
              ].map(({ label, value }) => (
                <div key={label} className="rounded-xl border border-zinc-800 bg-zinc-900 p-4">
                  <p className="text-xs text-zinc-500">{label}</p>
                  <p className="mt-1 font-mono text-2xl text-zinc-100">{value}</p>
                </div>
              ))}
            </div>

            {data.daily_volume.length > 0 && (
              <div>
                <p className="mb-3 text-xs font-medium uppercase tracking-wider text-zinc-500">
                  Query volume (30d)
                </p>
                <ResponsiveContainer width="100%" height={160}>
                  <LineChart data={[...data.daily_volume].reverse()}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                    <XAxis dataKey="date" tick={{ fill: "#71717a", fontSize: 10 }} />
                    <YAxis tick={{ fill: "#71717a", fontSize: 10 }} width={28} />
                    <Tooltip content={<CustomTooltip />} />
                    <defs>
                      <linearGradient id="indigo-line" x1="0" y1="0" x2="1" y2="0">
                        <stop offset="0%" stopColor="#4f46e5" />
                        <stop offset="100%" stopColor="#6366f1" />
                      </linearGradient>
                    </defs>
                    <Line
                      type="monotone"
                      dataKey="count"
                      name="queries"
                      stroke="url(#indigo-line)"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}

            {data.top_sources.length > 0 && (
              <div>
                <p className="mb-3 text-xs font-medium uppercase tracking-wider text-zinc-500">
                  Top sources
                </p>
                <ResponsiveContainer width="100%" height={140}>
                  <BarChart data={data.top_sources} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#27272a" horizontal={false} />
                    <XAxis type="number" tick={{ fill: "#71717a", fontSize: 10 }} />
                    <YAxis
                      type="category"
                      dataKey="source"
                      width={120}
                      tick={{ fill: "#a1a1aa", fontSize: 10 }}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey="count" name="hits" fill="#6366f1" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
