"use client";

import { motion, AnimatePresence } from "framer-motion";

interface Props {
  answer: string;
  loading?: boolean;
  streaming?: boolean;
}

export function AnswerPanel({ answer, loading, streaming }: Props) {
  return (
    <div className="rounded-xl bg-zinc-900 border border-zinc-800 p-5 min-h-[80px]">
      <AnimatePresence mode="wait">
        {loading ? (
          <motion.div
            key="skeleton"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="space-y-2"
          >
            {[80, 60, 40].map((w) => (
              <div
                key={w}
                className="h-3 rounded bg-zinc-800 animate-pulse"
                style={{ width: `${w}%` }}
              />
            ))}
          </motion.div>
        ) : answer ? (
          <motion.p
            key="answer"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-zinc-100 text-sm font-mono leading-relaxed whitespace-pre-wrap"
          >
            {answer}
            <AnimatePresence>
              {streaming && (
                <motion.span
                  key="cursor"
                  animate={{ opacity: [1, 0] }}
                  transition={{ repeat: Infinity, duration: 0.8, ease: [0, 0, 1, 1], times: [0, 0.5] }}
                  exit={{ opacity: 0 }}
                  className="inline-block w-[2px] h-[1em] bg-indigo-400 ml-0.5 align-text-bottom"
                />
              )}
            </AnimatePresence>
          </motion.p>
        ) : (
          <motion.p
            key="empty"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-zinc-600 text-sm"
          >
            Ask a question to get started.
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}
