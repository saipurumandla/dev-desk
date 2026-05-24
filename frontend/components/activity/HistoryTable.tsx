"use client";

import { useState } from "react";
import { ChevronRight } from "lucide-react";
import { Answer } from "@/components/chat/Answer";
import { serverTime } from "@/components/connectors/connectorInfo";
import type { HistoryEntry } from "@/lib/api";
import { cn } from "@/lib/utils";
import { percent, seconds } from "./activityData";

const when = (iso: string) => new Date(serverTime(iso)).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

export function HistoryTable({ entries }: { entries: HistoryEntry[] }) {
  const [open, setOpen] = useState<string | null>(null);
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-y border-line text-left text-xs text-muted">
          <th className="py-2 pl-6 font-normal">Question</th>
          <th className="py-2 font-normal">Asked</th>
          <th className="py-2 text-right font-normal">Sources</th>
          <th className="py-2 text-right font-normal">Took</th>
          <th className="py-2 pr-6 text-right font-normal">Grounded</th>
        </tr>
      </thead>
      <tbody>
        {entries.map((e) => {
          const expanded = open === e.id;
          return [
            <tr key={e.id} className="cursor-pointer border-b border-line hover:bg-panel/60" onClick={() => setOpen(expanded ? null : e.id)}>
              <td className="py-2 pl-6">
                <button type="button" aria-expanded={expanded} className="flex items-center gap-1.5 text-left">
                  <ChevronRight size={14} strokeWidth={1.75} className={cn("shrink-0 text-muted", expanded && "rotate-90")} />
                  {e.query}
                </button>
              </td>
              <td className="py-2 font-mono text-xs text-muted">{when(e.created_at)}</td>
              <td className="py-2 text-right font-mono text-xs text-muted">{e.source_ids.length}</td>
              <td className="py-2 text-right font-mono text-xs text-muted">{seconds(e.latency_ms)}</td>
              <td className="py-2 pr-6 text-right font-mono text-xs text-muted">{percent(e.faithfulness_score)}</td>
            </tr>,
            expanded && (
              <tr key={`${e.id}-answer`} className="border-b border-line bg-panel/40">
                <td colSpan={5} className="py-3 pl-11 pr-6">
                  <Answer text={e.answer} sources={[]} onCite={() => {}} />
                  {e.source_ids.length > 0 && (
                    <p className="mt-2 font-mono text-xs text-muted">from {e.source_ids.join(", ")}</p>
                  )}
                </td>
              </tr>
            ),
          ];
        })}
      </tbody>
    </table>
  );
}
