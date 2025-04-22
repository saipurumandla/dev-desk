"use client";

import { motion } from "framer-motion";

interface ChunkDebug {
  id: string;
  source: string;
  vector_score?: number | null;
  bm25_score?: number | null;
  rerank_score?: number | null;
  score: number;
}

interface Props {
  chunks: ChunkDebug[];
}

function fmt(v: number | null | undefined): string {
  return v != null ? v.toFixed(4) : "—";
}

export function DebugView({ chunks }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: "spring", stiffness: 180, damping: 24 }}
      className="mt-3 rounded-xl border border-zinc-800 bg-zinc-950 p-4"
    >
      <p className="mb-3 font-mono text-xs text-zinc-500 uppercase tracking-widest">
        Retrieval Debug
      </p>
      <table className="w-full font-mono text-xs">
        <thead>
          <tr className="text-zinc-600 text-left">
            <th className="pb-1.5 pr-3 font-normal">source</th>
            <th className="pb-1.5 pr-3 font-normal">vec</th>
            <th className="pb-1.5 pr-3 font-normal">bm25</th>
            <th className="pb-1.5 pr-3 font-normal">rerank</th>
            <th className="pb-1.5 font-normal">fused</th>
          </tr>
        </thead>
        <tbody>
          {chunks.map((c, i) => (
            <tr key={c.id} className={i % 2 === 0 ? "text-zinc-300" : "text-zinc-400"}>
              <td className="py-0.5 pr-3 max-w-[160px] truncate text-zinc-500">{c.source}</td>
              <td className="py-0.5 pr-3">{fmt(c.vector_score)}</td>
              <td className="py-0.5 pr-3">{fmt(c.bm25_score)}</td>
              <td className="py-0.5 pr-3">{fmt(c.rerank_score)}</td>
              <td className="py-0.5 text-indigo-400">{fmt(c.score)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </motion.div>
  );
}
