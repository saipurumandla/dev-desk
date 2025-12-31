"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useDropzone } from "react-dropzone";
import { AnimatePresence, motion } from "framer-motion";
import { cn } from "@/lib/utils";
import { uploadFile, fetchJob, type JobStatus, type IngestionJob } from "@/lib/api";
import { IngestionStatusBadge } from "./IngestionStatusBadge";

interface Props {
  projectId: string;
  onUploadComplete?: () => void;
}

interface ActiveJob {
  id: string;
  filename: string;
  status: JobStatus;
  progress: number;
  error: string | null;
}

const POLL_INTERVAL_MS = 1500;
const TERMINAL: JobStatus[] = ["completed", "failed"];

export function DropZone({ projectId, onUploadComplete }: Props) {
  const [jobs, setJobs] = useState<ActiveJob[]>([]);
  const [busy, setBusy] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const updateJob = (id: string, patch: Partial<ActiveJob>) =>
    setJobs((prev) => prev.map((j) => (j.id === id ? { ...j, ...patch } : j)));

  const startPolling = useCallback(
    (jobId: string) => {
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = setInterval(async () => {
        try {
          const job: IngestionJob = await fetchJob(jobId);
          const progress =
            job.total_files > 0 ? job.processed_files / job.total_files : 0;
          updateJob(jobId, { status: job.status, progress, error: job.error ?? null });
          if (TERMINAL.includes(job.status)) {
            clearInterval(pollRef.current!);
            pollRef.current = null;
            setBusy(false);
            if (job.status === "completed") onUploadComplete?.();
          }
        } catch {
          clearInterval(pollRef.current!);
          pollRef.current = null;
          updateJob(jobId, { status: "failed", error: "could not reach server" });
          setBusy(false);
        }
      }, POLL_INTERVAL_MS);
    },
    [onUploadComplete]
  );

  useEffect(() => () => { if (pollRef.current) clearInterval(pollRef.current); }, []);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (!acceptedFiles.length || busy) return;
      const file = acceptedFiles[0];
      setBusy(true);

      const optimisticId = `pending-${Date.now()}`;
      setJobs((prev) => [
        { id: optimisticId, filename: file.name, status: "pending", progress: 0, error: null },
        ...prev,
      ]);

      try {
        const jobId = await uploadFile(projectId, file);
        setJobs((prev) =>
          prev.map((j) => (j.id === optimisticId ? { ...j, id: jobId, status: "running" } : j))
        );
        startPolling(jobId);
      } catch (e) {
        setJobs((prev) =>
          prev.map((j) =>
            j.id === optimisticId
              ? { ...j, status: "failed", error: e instanceof Error ? e.message : "upload failed" }
              : j
          )
        );
        setBusy(false);
      }
    },
    [projectId, busy, startPolling]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "text/plain": [".txt", ".log"],
      "text/markdown": [".md"],
      "application/json": [".json"],
    },
    multiple: false,
    disabled: busy,
  });

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={cn(
          "border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors duration-200",
          isDragActive ? "border-indigo-500 bg-indigo-500/5" : "border-zinc-700 hover:border-zinc-500",
          busy && "opacity-50 cursor-not-allowed"
        )}
      >
        <input {...getInputProps()} />
        <p className="text-sm text-zinc-400">
          {busy
            ? "Processing…"
            : isDragActive
            ? "Drop file here"
            : "Drag & drop a PDF, .txt, .md, .log, or .json file, or click to select"}
        </p>
      </div>

      <AnimatePresence initial={false}>
        {jobs.map((job) => (
          <motion.div
            key={job.id}
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <IngestionStatusBadge
              status={job.status}
              progress={job.progress}
              filename={job.filename}
              error={job.error}
            />
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
