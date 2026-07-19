"use client";

import { ArrowLeft } from "lucide-react";
import type { Chunk, SymbolHit } from "@/lib/api";
import { CodeView } from "./CodeView";

export function SymbolPane({ projectId, hit, onBack }: { projectId: string; hit: SymbolHit; onBack: () => void }) {
  const chunk: Chunk = {
    id: `${hit.path}:${hit.start_line}`, text: "", source: hit.path, chunk_idx: 0, score: 0, page: null, source_type: "code",
    path: hit.path, symbol: hit.symbol, start_line: hit.start_line, end_line: hit.end_line, language: hit.language, connector_id: hit.connector_id,
  };
  return (
    <section className="flex h-full flex-col">
      <header className="flex h-10 shrink-0 items-center gap-2 border-b border-line px-4">
        <button type="button" onClick={onBack} className="flex items-center gap-1 text-xs text-muted hover:text-text">
          <ArrowLeft size={14} strokeWidth={1.75} /> Sources
        </button>
        <h2 className="truncate font-mono text-sm text-hl-yellow">{hit.symbol}</h2>
        <span className="ml-auto text-xs text-muted">{hit.kind}</span>
      </header>
      <div className="min-h-0 flex-1 overflow-auto">
        <CodeView key={chunk.id} projectId={projectId} chunk={chunk} tall />
      </div>
    </section>
  );
}
