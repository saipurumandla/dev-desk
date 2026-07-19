"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { searchSymbols, type SymbolHit } from "@/lib/api";

export function SymbolSearch({ projectId, onPick }: { projectId: string; onPick: (hit: SymbolHit) => void }) {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<SymbolHit[]>([]);

  useEffect(() => {
    const query = q.trim();
    if (query.length < 2) return;
    // wait for a short pause in typing
    const t = setTimeout(() => searchSymbols(projectId, query).then(setHits).catch(() => setHits([])), 200);
    return () => clearTimeout(t);
  }, [projectId, q]);

  const shown = q.trim().length < 2 ? [] : hits;
  return (
    <section aria-label="Find symbol" className="border-t border-line py-2">
      <label className="mx-4 mt-1 flex h-7 items-center gap-1.5 rounded border border-line bg-bg px-2 text-xs focus-within:border-accent">
        <Search size={12} strokeWidth={1.75} className="text-muted" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Find symbol" aria-label="Find symbol"
          className="min-w-0 flex-1 bg-transparent font-mono placeholder:font-sans placeholder:text-muted focus:outline-none" />
      </label>
      {shown.length > 0 && (
        <ul className="mt-1 max-h-72 overflow-y-auto">
          {shown.map((h) => (
            <li key={`${h.path}:${h.start_line}:${h.symbol}`}>
              <button type="button" onClick={() => onPick(h)} className="w-full px-4 py-1 text-left hover:bg-bg">
                <span className="flex items-baseline justify-between gap-2">
                  <span className="truncate font-mono text-xs text-hl-yellow">{h.symbol}</span>
                  {h.match === "similar" && <span className="shrink-0 text-[11px] text-muted">similar</span>}
                </span>
                <span className="block truncate font-mono text-[11px] text-muted">{h.path}:{h.start_line}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
