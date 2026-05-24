"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/shell/AppShell";
import { DailyChart } from "@/components/activity/DailyChart";
import { HistoryTable } from "@/components/activity/HistoryTable";
import { fillDays, percent, seconds } from "@/components/activity/activityData";
import { fileKind } from "@/components/upload/fileKind";
import { fetchAnalytics, fetchHistory, type Analytics, type HistoryEntry } from "@/lib/api";
import { cn } from "@/lib/utils";

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div title={hint}>
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-0.5 font-mono text-xl">{value}</p>
    </div>
  );
}

export default function ActivityPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = use(params);
  const [stats, setStats] = useState<Analytics | null>(null);
  const [history, setHistory] = useState<HistoryEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetchAnalytics(projectId), fetchHistory(projectId)])
      .then(([a, h]) => { setStats(a); setHistory(h); })
      .catch((e) => setError(e instanceof Error ? e.message : "could not load"));
  }, [projectId]);

  const top = stats?.top_sources ?? [];
  const most = Math.max(1, ...top.map((s) => s.count));

  return (
    <AppShell section="activity" projectId={projectId} status={stats ? `${stats.total_queries} questions` : "Loading"}>
      <div className="px-6 pb-4 pt-5">
        <h1 className="text-xl font-semibold">Activity</h1>
        <p className="mt-1 text-sm text-muted">What people asked in this project and where the answers came from.</p>
      </div>
      {error && <p role="alert" className="px-6 text-sm text-sev-high">{error}</p>}
      {stats === null || history === null ? (
        !error && <p className="px-6 text-sm text-muted">Loading activity</p>
      ) : stats.total_queries === 0 ? (
        <div className="mx-6 border-t border-line pt-4 text-sm">
          <p>No questions yet.</p>
          <p className="mt-1 text-muted">
            <Link href={`/chat/${projectId}`} className="text-accent hover:underline">Ask one in Chat</Link>, it shows up here.
          </p>
        </div>
      ) : (
        <>
          <div className="flex gap-10 border-t border-line px-6 py-4">
            <Stat label="Questions" value={String(stats.total_queries)} />
            <Stat label="Average answer time" value={seconds(stats.avg_latency_ms)} />
            <Stat label="Grounded" value={percent(stats.avg_faithfulness)} hint="Share of answer words that also appear in the sources it used" />
          </div>
          <div className="grid gap-8 border-t border-line px-6 py-4 min-[1100px]:grid-cols-[1fr_320px]">
            <section aria-labelledby="per-day">
              <h2 id="per-day" className="mb-2 text-xs text-muted">Questions per day, last 30 days</h2>
              <DailyChart days={fillDays(stats.daily_volume)} />
            </section>
            <section aria-labelledby="top-sources">
              <h2 id="top-sources" className="mb-2 text-xs text-muted">Most used sources</h2>
              <ul className="space-y-1.5">
                {top.map((s) => {
                  const k = fileKind(s.source);
                  return (
                    <li key={s.source} className="text-xs">
                      <div className="flex justify-between gap-2">
                        <span className="flex min-w-0 items-center gap-1.5">
                          <k.Icon size={12} strokeWidth={1.75} className={cn("shrink-0", k.tone)} />
                          <span className="truncate font-mono">{s.source}</span>
                        </span>
                        <span className="font-mono text-muted">{s.count}</span>
                      </div>
                      <div className="mt-1 h-1 bg-panel">
                        <div className="h-1 bg-accent" style={{ width: `${(s.count / most) * 100}%` }} />
                      </div>
                    </li>
                  );
                })}
              </ul>
            </section>
          </div>
          <h2 className="px-6 pb-2 pt-4 text-xs text-muted">Recent questions</h2>
          <HistoryTable entries={history} />
        </>
      )}
    </AppShell>
  );
}
