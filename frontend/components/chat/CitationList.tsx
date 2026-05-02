"use client";

import { motion, type Variants } from "framer-motion";
import { CitationBadge } from "./CitationBadge";
import { cn } from "@/lib/utils";

interface Citation {
  id: string;
  source: string;
  text: string;
  score: number;
  source_type?: string;
}

interface Props {
  citations: Citation[];
  onSelect?: (citation: Citation) => void;
}

const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
};

const item: Variants = {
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
    <motion.ul variants={container} initial="hidden" animate="show" className="space-y-2 mt-4">
      {citations.map((c, i) => (
        <motion.li key={c.id} variants={item}>
          <button
            onClick={() => onSelect?.(c)}
            className={cn(
              "w-full text-left px-3 py-2.5 rounded-lg border transition-colors",
              "bg-zinc-900 border-zinc-800 hover:border-zinc-700 hover:bg-zinc-800/60"
            )}
          >
            <CitationBadge
              sourceType={c.source_type ?? "document"}
              source={c.source}
              index={i + 1}
            />
            <p className="text-zinc-500 text-xs mt-1.5 line-clamp-2 font-mono pl-2">{c.text}</p>
            <p className="text-zinc-600 font-mono text-xs mt-1 pl-2">
              {(c.score * 100).toFixed(0)}% match
            </p>
          </button>
        </motion.li>
      ))}
    </motion.ul>
  );
}
