"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface Citation {
  id: string;
  source: string;
  text: string;
  score: number;
}

interface Props {
  citations: Citation[];
  onSelect?: (citation: Citation) => void;
}

const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
};

const item = {
  hidden: { opacity: 0, y: 12 },
  show: {
    opacity: 1,
    y: 0,
    transition: { type: "spring", stiffness: 200, damping: 24 },
  },
};

export function CitationList({ citations, onSelect }: Props) {
  if (!citations.length) return null;

  return (
    <motion.ul
      variants={container}
      initial="hidden"
      animate="show"
      className="space-y-2 mt-4"
    >
      {citations.map((c, i) => (
        <motion.li key={c.id} variants={item}>
          <button
            onClick={() => onSelect?.(c)}
            className={cn(
              "w-full text-left px-3 py-2.5 rounded-lg border transition-colors",
              "bg-zinc-900 border-zinc-800 hover:border-zinc-700 hover:bg-zinc-800/60"
            )}
          >
            <div className="flex items-center gap-2">
              <span className="text-indigo-400 font-mono text-xs">[{i + 1}]</span>
              <span className="text-zinc-300 text-xs truncate flex-1">{c.source}</span>
              <span className="text-zinc-500 font-mono text-xs shrink-0">
                {(c.score * 100).toFixed(0)}%
              </span>
            </div>
            <p className="text-zinc-500 text-xs mt-1 line-clamp-2 font-mono">{c.text}</p>
          </button>
        </motion.li>
      ))}
    </motion.ul>
  );
}
