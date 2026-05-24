import type { Analytics } from "@/lib/api";

// last n days up to today (utc), days without questions get 0
export function fillDays(daily: Analytics["daily_volume"], days = 30, today = new Date()): { date: string; count: number }[] {
  const byDate = new Map(daily.map((d) => [d.date, d.count]));
  const out: { date: string; count: number }[] = [];
  for (let i = days - 1; i >= 0; i--) {
    const d = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() - i));
    const key = d.toISOString().slice(0, 10);
    out.push({ date: key, count: byDate.get(key) ?? 0 });
  }
  return out;
}

export function seconds(ms: number): string {
  return ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`;
}

export function percent(x: number | null): string {
  return x == null ? "-" : `${Math.round(x * 100)}%`;
}
