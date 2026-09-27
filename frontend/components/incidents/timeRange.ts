// the timeline works in utc minutes: "2026-09-05T10:05"
export function utcMinute(d: Date): string {
  return d.toISOString().slice(0, 16);
}

export const RANGES = [
  { id: "6h", label: "6 hours", hours: 6 },
  { id: "24h", label: "24 hours", hours: 24 },
  { id: "3d", label: "3 days", hours: 72 },
  { id: "7d", label: "7 days", hours: 168 },
] as const;

export function lastHours(hours: number, now = new Date()): { start: string; end: string } {
  return { start: utcMinute(new Date(now.getTime() - hours * 3600_000)), end: utcMinute(new Date(now.getTime() + 60_000)) };
}

// "10:05" for one day, "Sep 5 10:05" when longer
export function shortTime(iso: string, withDay: boolean): string {
  const [day, time] = iso.split("T");
  if (!withDay) return time.slice(0, 5);
  const d = new Date(`${day}T00:00:00Z`);
  return `${d.toLocaleString("en", { month: "short", timeZone: "UTC" })} ${d.getUTCDate()} ${time.slice(0, 5)}`;
}
