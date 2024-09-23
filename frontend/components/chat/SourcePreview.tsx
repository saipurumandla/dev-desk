"use client";

import { motion, AnimatePresence } from "framer-motion";
import { X } from "lucide-react";
import type { Chunk } from "@/lib/api";

interface Props {
  chunk: Chunk | null;
  onClose: () => void;
}

export function SourcePreview({ chunk, onClose }: Props) {
  return (
    <AnimatePresence>
      {chunk && (
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: 20 }}
          transition={{ type: "spring", stiffness: 300, damping: 30 }}
          className="w-80 shrink-0 border-l border-zinc-800 bg-zinc-900 flex flex-col"
        >
          <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800">
            <p className="text-xs text-zinc-400 truncate">{chunk.source}</p>
            <button onClick={onClose} className="text-zinc-600 hover:text-zinc-400 transition-colors">
              <X size={14} />
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-4">
            <p className="text-xs font-mono text-zinc-300 leading-relaxed whitespace-pre-wrap">
              {chunk.text}
            </p>
          </div>
          <div className="px-4 py-2 border-t border-zinc-800 flex gap-3 text-xs text-zinc-600 font-mono">
            <span>chunk {chunk.chunk_idx}</span>
            {chunk.page != null && <span>page {chunk.page}</span>}
            <span className="ml-auto">{(chunk.score * 100).toFixed(0)}%</span>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
