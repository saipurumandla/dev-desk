"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useJobs, type TrackedJob } from "@/lib/jobs-context";
import { IngestionProgressRing } from "@/components/upload/IngestionProgressRing";

function JobRow({ job, onDismiss }: { job: TrackedJob; onDismiss: () => void }) {
  const isTerminal = job.status === "completed" || job.status === "failed";

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 16, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 8, scale: 0.97 }}
      transition={{ type: "spring", stiffness: 260, damping: 24 }}
      className="flex items-center gap-3 bg-zinc-900 border border-zinc-800 rounded-xl px-4 py-3 shadow-xl shadow-black/40 w-72"
    >
      {/* icon */}
      <div className="flex-shrink-0">
        {job.status === "uploading" && (
          <motion.div
            animate={{ y: [0, -3, 0] }}
            transition={{ repeat: Infinity, duration: 1, ease: "easeInOut" }}
            className="w-8 h-8 rounded-full bg-sky-500/20 flex items-center justify-center"
          >
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
              <path d="M8 11V5M5 8l3-3 3 3" stroke="#38bdf8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </motion.div>
        )}
        {job.status === "running" && (
          <IngestionProgressRing progress={job.progress} size={32} strokeWidth={3} />
        )}
        {job.status === "completed" && (
          <motion.div
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ type: "spring", stiffness: 300, damping: 20 }}
            className="w-8 h-8 rounded-full bg-emerald-500/20 flex items-center justify-center"
          >
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
              <path d="M3 8l3.5 3.5L13 5" stroke="#34d399" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </motion.div>
        )}
        {job.status === "failed" && (
          <div className="w-8 h-8 rounded-full bg-rose-500/20 flex items-center justify-center">
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
              <path d="M4 4l8 8M12 4l-8 8" stroke="#fb7185" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </div>
        )}
      </div>

      {/* text */}
      <div className="flex-1 min-w-0">
        <p className="text-xs font-mono text-zinc-300 truncate">{job.filename}</p>
        <p className={`text-xs mt-0.5 font-medium ${
          job.status === "uploading" ? "text-sky-400" :
          job.status === "running"   ? "text-indigo-400" :
          job.status === "completed" ? "text-emerald-400" :
          "text-rose-400"
        }`}>
          {job.status === "uploading" ? "Uploading…" :
           job.status === "running"   ? "Indexing…" :
           job.status === "completed" ? "Indexed" :
           job.error ?? "Failed"}
        </p>
      </div>

      {/* dismiss button — only on terminal states */}
      {isTerminal && (
        <button
          onClick={onDismiss}
          className="flex-shrink-0 text-zinc-600 hover:text-zinc-400 transition-colors"
          aria-label="Dismiss"
        >
          <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
            <path d="M2 2l8 8M10 2l-8 8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
        </button>
      )}
    </motion.div>
  );
}

export function UploadToast() {
  const { jobs, dismiss } = useJobs();
  const visible = jobs.filter((j) => !j.dismissed);

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 items-end pointer-events-none">
      <AnimatePresence mode="popLayout">
        {visible.map((job) => (
          <div key={job.id} className="pointer-events-auto">
            <JobRow job={job} onDismiss={() => dismiss(job.id)} />
          </div>
        ))}
      </AnimatePresence>
    </div>
  );
}
