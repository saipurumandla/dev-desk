"use client";

import { motion, AnimatePresence } from "framer-motion";
import { IngestionProgressRing } from "./IngestionProgressRing";
import type { JobStatus } from "@/lib/api";

export type DisplayStatus = JobStatus | "uploading";

interface Props {
  status: DisplayStatus;
  progress: number; // 0–1
  filename: string;
  error?: string | null;
}

const STATES: Record<DisplayStatus, { label: string; color: string; bg: string }> = {
  uploading: { label: "Uploading…", color: "text-sky-400",     bg: "bg-sky-500/10" },
  pending:   { label: "Queued",     color: "text-zinc-400",   bg: "bg-zinc-800" },
  running:   { label: "Indexing…",  color: "text-indigo-400", bg: "bg-indigo-500/10" },
  completed: { label: "Indexed",    color: "text-emerald-400", bg: "bg-emerald-500/10" },
  failed:    { label: "Failed",     color: "text-rose-400",   bg: "bg-rose-500/10" },
};

export function IngestionStatusBadge({ status, progress, filename, error }: Props) {
  const state = STATES[status];

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={status}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -6 }}
        transition={{ duration: 0.18 }}
        className={`flex items-center gap-3 px-4 py-3 rounded-xl border border-zinc-800 ${state.bg}`}
      >
        {status === "uploading" ? (
          <motion.div
            animate={{ y: [0, -3, 0] }}
            transition={{ repeat: Infinity, duration: 1, ease: "easeInOut" }}
            className="w-9 h-9 rounded-full bg-sky-500/20 flex items-center justify-center flex-shrink-0"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M8 11V5M5 8l3-3 3 3" stroke="#38bdf8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </motion.div>
        ) : status === "running" ? (
          <IngestionProgressRing progress={progress} />
        ) : status === "completed" ? (
          <motion.div
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ type: "spring", stiffness: 300, damping: 20 }}
            className="w-9 h-9 rounded-full bg-emerald-500/20 flex items-center justify-center flex-shrink-0"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M3 8l3.5 3.5L13 5" stroke="#34d399" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </motion.div>
        ) : status === "failed" ? (
          <div className="w-9 h-9 rounded-full bg-rose-500/20 flex items-center justify-center flex-shrink-0">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M4 4l8 8M12 4l-8 8" stroke="#fb7185" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </div>
        ) : (
          <div className="w-9 h-9 rounded-full bg-zinc-700 flex items-center justify-center flex-shrink-0">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <circle cx="7" cy="7" r="5" stroke="#71717a" strokeWidth="2" />
            </svg>
          </div>
        )}

        <div className="min-w-0 flex-1">
          <p className="text-xs text-zinc-300 truncate font-mono">{filename}</p>
          <p className={`text-xs font-medium mt-0.5 ${state.color}`}>
            {status === "failed" && error ? error : state.label}
          </p>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}
