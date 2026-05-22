"use client";

import { Check, LoaderCircle, Upload, X, TriangleAlert } from "lucide-react";
import { useJobs, type TrackedJob } from "@/lib/jobs-context";

const STATUS = {
  pending: { label: "Queued", Icon: LoaderCircle, tone: "text-muted" },
  uploading: { label: "Uploading", Icon: Upload, tone: "text-muted" },
  running: { label: "Indexing", Icon: LoaderCircle, tone: "text-accent" },
  completed: { label: "Indexed", Icon: Check, tone: "text-ok" },
  failed: { label: "Failed", Icon: TriangleAlert, tone: "text-sev-high" },
} as const;

function JobRow({ job, onDismiss }: { job: TrackedJob; onDismiss: () => void }) {
  const s = STATUS[job.status as keyof typeof STATUS] ?? STATUS.running;
  const done = job.status === "completed" || job.status === "failed";

  return (
    <div role="status" className="flex w-80 items-center gap-3 rounded-md border border-line bg-panel px-3 py-2 shadow-md">
      <s.Icon size={16} strokeWidth={1.75} className={`shrink-0 ${s.tone} ${job.status === "running" ? "motion-safe:animate-spin" : ""}`} />
      <div className="min-w-0 flex-1">
        <p className="truncate font-mono text-xs">{job.filename}</p>
        <p className={`text-xs ${s.tone}`}>
          {job.status === "failed" ? job.error ?? s.label : s.label}
          {job.status === "running" && job.progress > 0 ? ` ${Math.round(job.progress * 100)}%` : ""}
        </p>
      </div>
      {done && (
        <button onClick={onDismiss} aria-label={`Dismiss ${job.filename}`} className="shrink-0 text-muted hover:text-text">
          <X size={16} strokeWidth={1.75} />
        </button>
      )}
    </div>
  );
}

export function UploadToast() {
  const { jobs, dismiss } = useJobs();
  const visible = jobs.filter((j) => !j.dismissed);

  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-50 flex flex-col items-end gap-2" aria-live="polite">
      {visible.map((job) => (
        <div key={job.id} className="pointer-events-auto">
          <JobRow job={job} onDismiss={() => dismiss(job.id)} />
        </div>
      ))}
    </div>
  );
}
