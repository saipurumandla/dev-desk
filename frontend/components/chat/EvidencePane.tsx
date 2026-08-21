"use client";

import { useEffect, useRef } from "react";
import type { Chunk } from "@/lib/api";
import { cn } from "@/lib/utils";
import { CodeView } from "./CodeView";
import { RelatedChanges } from "./RelatedChanges";
import { sourceType } from "./sourceTypes";

interface Props {
  projectId?: string;
  sources: Chunk[];
  selected: number | null;
  onSelect: (index: number | null) => void;
  onAskWhole?: (source: string) => void;
}

// "page 3 · Charge errors", "lines 9–16" or "part 2"
export function details(c: Chunk): string {
  const bits: string[] = [];
  if (c.page != null) bits.push(`page ${c.page}${c.page_end && c.page_end !== c.page ? `–${c.page_end}` : ""}`);
  if (c.section) bits.push(c.section.split(" > ").pop() ?? "");
  if (c.start_line != null) bits.push(`lines ${c.start_line}–${c.end_line}`);
  if (!c.section && c.start_line == null && c.kind !== "commit") bits.push(`part ${c.chunk_idx + 1}`);
  return bits.map((b) => `· ${b}`).join(" ");
}

export function EvidencePane({ projectId, sources, selected, onSelect, onAskWhole }: Props) {
  const refs = useRef<(HTMLLIElement | null)[]>([]);

  useEffect(() => {
    if (selected) refs.current[selected - 1]?.scrollIntoView({ block: "nearest" });
  }, [selected]);

  return (
    <section className="flex h-full flex-col">
      <header className="flex h-10 shrink-0 items-center justify-between border-b border-line px-4">
        <h2 className="text-sm font-semibold">Sources</h2>
        {sources.length > 0 && <span className="text-xs text-muted tabular-nums">{sources.length} used</span>}
      </header>
      {sources.length === 0 ? (
        <p className="px-4 py-3 text-sm text-muted">Ask a question. The docs, issues and log lines behind the answer show up here.</p>
      ) : (
        <ol className="overflow-y-auto">
          {sources.map((c, i) => {
            const n = i + 1;
            const t = sourceType(c.source_type);
            const open = selected === n;
            const mono = c.source_type === "log" || c.source_type === "ticket" || c.source_type === "code";
            return (
              <li key={c.id} ref={(el) => { refs.current[i] = el; }} className="border-b border-line">
                <button
                  type="button"
                  onClick={() => onSelect(open ? null : n)}
                  aria-expanded={open}
                  className={cn("flex w-full items-start gap-3 px-4 py-2 text-left transition-colors duration-[120ms] hover:bg-panel", open && "bg-panel")}
                >
                  <span className={cn("mt-px font-mono text-xs tabular-nums", open ? "text-accent" : "text-muted")}>[{n}]</span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-mono text-[13px]">{c.source}</span>
                    <span className="mt-0.5 flex min-w-0 items-center gap-1.5 whitespace-nowrap text-xs text-muted">
                      <span className={cn("flex shrink-0 items-center gap-1", t.tone)}><t.Icon size={12} strokeWidth={1.75} /> {t.label}</span>
                      {c.symbol && <span className="truncate font-mono text-hl-blue">{c.symbol}</span>}
                      {c.kind === "commit" && c.commit && <span className="shrink-0 font-mono text-hl-blue">commit {c.commit.slice(0, 7)}</span>}
                      <span className="min-w-0 truncate" title={c.section ?? undefined}>{details(c)}</span>
                    </span>
                  </span>
                  {c.score > 0 && (
                    <span className="mt-px text-xs tabular-nums text-muted" title="How close this part is to the question">
                      {c.score.toFixed(2)}
                    </span>
                  )}
                </button>
                {open && c.source_type === "code" && projectId ? (
                  <CodeView projectId={projectId} chunk={c} />
                ) : open && (
                  <div className={cn("max-h-80 overflow-y-auto whitespace-pre-wrap px-4 pb-3 pl-11 [overflow-wrap:anywhere]", mono ? "font-mono text-xs leading-[18px]" : "text-[13px] leading-5")}>
                    {c.text}
                  </div>
                )}
                {open && c.source_type === "ticket" && projectId && <RelatedChanges projectId={projectId} issueText={c.text} />}
                {open && onAskWhole && (c.source_type === "document" || c.source_type === "note") && (
                  <div className="px-4 pb-3 pl-11">
                    <button type="button" onClick={() => onAskWhole(c.source)} className="text-xs text-accent hover:underline">
                      Ask the whole document
                    </button>
                  </div>
                )}
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
