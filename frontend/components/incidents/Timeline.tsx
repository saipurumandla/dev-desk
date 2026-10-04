"use client";

import { useEffect, useState } from "react";
import { ChevronRight, GitCommitHorizontal, Ticket, TrendingUp, type LucideIcon } from "lucide-react";
import { fetchSpikeLogs, type TimelineEvent } from "@/lib/api";
import { cn } from "@/lib/utils";
import { shortTime } from "./timeRange";

const KIND: Record<TimelineEvent["kind"], { label: string; Icon: LucideIcon; tone: string }> = {
  spike: { label: "spike", Icon: TrendingUp, tone: "text-sev-high" },
  commit: { label: "commit", Icon: GitCommitHorizontal, tone: "text-hl-blue" },
  issue: { label: "issue", Icon: Ticket, tone: "text-hl-green" },
};

function Details({ projectId, e }: { projectId: string; e: TimelineEvent }) {
  const [lines, setLines] = useState<{ id: string; time: string; text: string }[] | null>(null);
  useEffect(() => {
    if (e.kind === "spike") fetchSpikeLogs(projectId, e).then(setLines).catch(() => setLines([]));
  }, [projectId, e]);
  if (e.kind === "spike") {
    if (!lines) return <p className="text-muted">Loading log lines</p>;
    if (!lines.length) return <p className="text-muted">No log lines stored for this window.</p>;
    return (
      <ol className="max-h-64 overflow-auto bg-code px-3 py-2 font-mono leading-5">
        {lines.map((l) => (
          <li key={l.id} className="whitespace-pre-wrap [overflow-wrap:anywhere]"><span className="mr-3 text-muted">{l.time.slice(11, 19)}</span>{l.text}</li>
        ))}
      </ol>
    );
  }
  if (e.kind === "commit") {
    return (
      <div className="font-mono">
        <p className="text-muted">{e.sha?.slice(0, 12)} · {e.repo}</p>
        {e.files?.map((f) => <p key={f} className="text-hl-yellow">{f}</p>)}
      </div>
    );
  }
  return <p className="text-muted">{e.detail}</p>;
}

export function Timeline({ projectId, events, withDay }: { projectId: string; events: TimelineEvent[]; withDay: boolean }) {
  const [open, setOpen] = useState<number | null>(null);
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-y border-line text-left text-xs text-muted">
          <th className="w-10 py-2 pl-6 font-normal">#</th>
          <th className="w-44 py-2 font-normal">Time (UTC)</th>
          <th className="w-24 py-2 font-normal">Kind</th>
          <th className="py-2 font-normal">What</th>
          <th className="py-2 pr-6 font-normal">Detail</th>
        </tr>
      </thead>
      <tbody>
        {events.map((e, i) => {
          const k = KIND[e.kind];
          const expanded = open === i;
          return [
            <tr key={i} onClick={() => setOpen(expanded ? null : i)}
              className={cn("cursor-pointer border-b border-line hover:bg-panel/60", e.kind === "spike" && "bg-panel/30")}>
              <td className="py-1.5 pl-6 font-mono text-xs text-muted">{i + 1}</td>
              <td className="whitespace-nowrap py-1.5 font-mono text-xs text-muted">
                {shortTime(e.time, withDay)}{e.end && <span>–{shortTime(e.end, false)}</span>}
              </td>
              <td className={cn("py-1.5 text-xs", k.tone)}>
                <span className="flex items-center gap-1.5"><k.Icon size={14} strokeWidth={1.75} /> {k.label}</span>
              </td>
              <td className="py-1.5">
                <button type="button" aria-expanded={expanded} className="flex items-center gap-1.5 text-left">
                  <ChevronRight size={14} strokeWidth={1.75} className={cn("shrink-0 text-muted", expanded && "rotate-90")} />
                  {e.title}
                </button>
              </td>
              <td className="py-1.5 pr-6 text-xs text-muted">
                {e.detail}
                {e.z != null && <span className="ml-2 font-mono text-sev-high">z {e.z}</span>}
              </td>
            </tr>,
            expanded && (
              <tr key={`${i}-d`} className="border-b border-line">
                <td colSpan={2} />
                <td colSpan={3} className="py-2 pr-6 text-xs"><Details projectId={projectId} e={e} /></td>
              </tr>
            ),
          ];
        })}
      </tbody>
    </table>
  );
}

