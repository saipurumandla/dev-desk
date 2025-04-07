"use client";

import { AnimatePresence, motion } from "framer-motion";

interface Props {
  rank: number;
}

export function RankBadge({ rank }: Props) {
  return (
    <div className="relative h-5 w-5">
      <AnimatePresence mode="wait">
        <motion.div
          key={rank}
          initial={{ opacity: 0, scale: 0.6 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.6 }}
          transition={{ type: "spring", stiffness: 300, damping: 22 }}
          className="absolute inset-0 flex items-center justify-center rounded-full bg-indigo-500/15 text-[10px] font-mono font-semibold text-indigo-300 border border-indigo-500/30"
        >
          {rank}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
