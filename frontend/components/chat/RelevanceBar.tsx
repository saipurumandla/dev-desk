"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface Props {
  score: number; // 0–1
}

function scoreColor(score: number): string {
  if (score >= 0.7) return "bg-emerald-500";
  if (score >= 0.4) return "bg-amber-500";
  return "bg-rose-500";
}

export function RelevanceBar({ score }: Props) {
  const pct = Math.min(Math.max(score, 0), 1) * 100;
  return (
    <div className="flex items-center gap-2">
      <div className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-zinc-800">
        <motion.div
          className={cn("absolute inset-y-0 left-0 rounded-full", scoreColor(score))}
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ type: "spring", stiffness: 120, damping: 20 }}
        />
      </div>
      <span className="w-10 text-right font-mono text-xs text-zinc-500">
        {(score * 100).toFixed(0)}%
      </span>
    </div>
  );
}
