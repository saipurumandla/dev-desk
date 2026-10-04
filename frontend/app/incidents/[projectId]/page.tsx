"use client";

import { use, useEffect, useState } from "react";
import { AppShell } from "@/components/shell/AppShell";
import { Timeline } from "@/components/incidents/Timeline";
import { lastHours, RANGES } from "@/components/incidents/timeRange";
import { draftIncident, fetchReports, fetchTimeline, type IncidentReport, type TimelineEvent } from "@/lib/api";
import { ReportEditor } from "@/components/incidents/ReportEditor";
import { cn } from "@/lib/utils";

export default function IncidentsPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = use(params);
  const [range, setRange] = useState<string>("24h");
  const [win, setWin] = useState(() => lastHours(24));
  const [events, setEvents] = useState<TimelineEvent[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<(Pick<IncidentReport, "title" | "start" | "end" | "body"> & { id?: string }) | null>(null);
  const [writing, setWriting] = useState(false);
  const [reports, setReports] = useState<IncidentReport[]>([]);

  useEffect(() => {
    fetchReports(projectId).then(setReports).catch(() => setReports([]));
  }, [projectId]);

  async function startDraft() {
    const spike = events?.find((e) => e.kind === "spike");
    setDraft({ title: spike ? `${spike.title}, ${spike.time.slice(0, 10)}` : `Incident ${win.start.slice(0, 10)}`, start: win.start, end: win.end, body: "" });
    setWriting(true);
    try {
      for await (const token of draftIncident(projectId, win.start, win.end)) {
        setDraft((d) => d && { ...d, body: d.body + token });
      }
    } catch (e) {
      setDraft((d) => d && { ...d, body: `${d.body}\n\n(draft stopped: ${e instanceof Error ? e.message : "error"})` });
    } finally {
      setWriting(false);
    }
  }

  useEffect(() => {
    fetchTimeline(projectId, win.start, win.end)
      .then((e) => { setEvents(e); setError(null); })
      .catch((e) => setError(e instanceof Error ? e.message : "could not load"));
  }, [projectId, win]);

  const count = (k: TimelineEvent["kind"]) => {
    const n = events?.filter((e) => e.kind === k).length ?? 0;
    return `${n} ${k}${n === 1 ? "" : "s"}`;
  };
  const status = events ? `${count("spike")} · ${count("commit")} · ${count("issue")}` : "Loading";
  const multiDay = win.start.slice(0, 10) !== win.end.slice(0, 10);
  const input = "h-7 rounded border border-line bg-bg px-2 font-mono text-xs text-text";

  return (
    <AppShell section="incidents" projectId={projectId} status={status}>
      <div className="px-6 pb-3 pt-5">
        <h1 className="text-xl font-semibold">Incidents</h1>
        <p className="mt-1 text-sm text-muted">Log spikes next to what shipped and what people reported. Times are UTC.</p>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
          <div role="radiogroup" aria-label="Time range" className="flex">
            {RANGES.map((r, i) => (
              <button key={r.id} type="button" role="radio" aria-checked={range === r.id}
                onClick={() => { setRange(r.id); setWin(lastHours(r.hours)); }}
                className={cn("h-7 border border-line px-2.5", i > 0 && "-ml-px", i === 0 && "rounded-l", i === RANGES.length - 1 && "rounded-r",
                  range === r.id ? "relative z-10 border-accent bg-panel text-text" : "text-muted hover:text-text")}>
                {r.label}
              </button>
            ))}
          </div>
          <span className="ml-3 text-muted">from</span>
          <input aria-label="From" type="datetime-local" className={input} value={win.start}
            onChange={(e) => { setRange("custom"); setWin((w) => ({ ...w, start: e.target.value })); }} />
          <span className="text-muted">to</span>
          <input aria-label="To" type="datetime-local" className={input} value={win.end}
            onChange={(e) => { setRange("custom"); setWin((w) => ({ ...w, end: e.target.value })); }} />
        </div>
      </div>
      {error && <p role="alert" className="px-6 text-sm text-sev-high">{error}</p>}
      {events === null ? (
        !error && <p className="px-6 text-sm text-muted">Loading the timeline</p>
      ) : events.length === 0 ? (
        <div className="mx-6 border-t border-line pt-4 text-sm">
          <p>Nothing happened in this window.</p>
          <p className="mt-1 text-muted">Spikes come from HTTP log connectors, commits from git connectors, issues from GitHub connectors.</p>
        </div>
      ) : (
        <>
          <Timeline projectId={projectId} events={events} withDay={multiDay} />
          {!draft && (
            <div className="px-6 pt-3">
              <button type="button" onClick={startDraft}
                className="h-8 rounded border border-line px-3 text-sm text-muted hover:border-accent hover:text-text">
                Draft a summary of this window
              </button>
            </div>
          )}
        </>
      )}
      {draft && (
        <ReportEditor key={draft.id ?? "new"} projectId={projectId} report={draft} writing={writing}
          onBody={(body) => setDraft((d) => d && { ...d, body })}
          onClose={() => setDraft(null)}
          onSaved={(r) => { setDraft(r); setReports((all) => [r, ...all.filter((x) => x.id !== r.id)]); }} />
      )}
      {reports.length > 0 && (
        <section aria-label="Saved reports" className="px-6 pb-6 pt-4">
          <h2 className="mb-2 text-xs text-muted">Saved reports</h2>
          <ul className="border-t border-line text-sm">
            {reports.map((r) => (
              <li key={r.id} className="border-b border-line">
                <button type="button" onClick={() => setDraft(r)} className="flex w-full justify-between gap-4 py-1.5 text-left hover:text-accent">
                  <span>{r.title}</span>
                  <span className="font-mono text-xs text-muted">
                    {r.start.replace("T", " ")} – {r.end.slice(0, 10) === r.start.slice(0, 10) ? r.end.slice(11) : r.end.replace("T", " ")}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </AppShell>
  );
}
