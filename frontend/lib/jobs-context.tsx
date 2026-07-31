"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { fetchJob, uploadFile, type IngestionJob, type JobStatus } from "./api";

export type DisplayStatus = JobStatus | "uploading";

export interface TrackedJob {
  id: string;
  filename: string;
  status: DisplayStatus;
  progress: number;
  error: string | null;
  pages?: { done: number; total: number };
  note?: string | null;
  projectId: string;
  /** set once the user has dismissed the completed/failed notification */
  dismissed: boolean;
}

interface JobsContextValue {
  jobs: TrackedJob[];
  addUpload: (projectId: string, file: File) => Promise<void>;
  dismiss: (id: string) => void;
}

const JobsContext = createContext<JobsContextValue | null>(null);

const POLL_MS = 1500;
const TERMINAL: JobStatus[] = ["completed", "failed"];

export function JobsProvider({ children }: { children: React.ReactNode }) {
  const [jobs, setJobs] = useState<TrackedJob[]>([]);
  const polls = useRef<Map<string, ReturnType<typeof setInterval>>>(new Map());

  const update = (id: string, patch: Partial<TrackedJob>) =>
    setJobs((prev) => prev.map((j) => (j.id === id ? { ...j, ...patch } : j)));

  const stopPoll = (id: string) => {
    const t = polls.current.get(id);
    if (t !== undefined) {
      clearInterval(t);
      polls.current.delete(id);
    }
  };

  const startPoll = useCallback((jobId: string) => {
    stopPoll(jobId);
    const timer = setInterval(async () => {
      try {
        const job: IngestionJob = await fetchJob(jobId);
        const progress =
          job.total_files > 0 ? job.processed_files / job.total_files : 0;
        const pages = job.pages_total ? { done: job.pages_done ?? 0, total: job.pages_total } : undefined;
        update(jobId, { status: job.status, progress: pages ? pages.done / pages.total : progress, error: job.error ?? null, pages, note: job.note });
        if (TERMINAL.includes(job.status)) {
          stopPoll(jobId);
        }
      } catch {
        update(jobId, { status: "failed", error: "could not reach server" });
        stopPoll(jobId);
      }
    }, POLL_MS);
    polls.current.set(jobId, timer);
  }, []);

  // clean up on unmount
  useEffect(
    () => () => {
      polls.current.forEach((t) => clearInterval(t));
    },
    []
  );

  const addUpload = useCallback(
    async (projectId: string, file: File) => {
      const tmpId = `upload-${Date.now()}`;
      setJobs((prev) => [
        {
          id: tmpId,
          filename: file.name,
          status: "uploading",
          progress: 0,
          error: null,
          projectId,
          dismissed: false,
        },
        ...prev,
      ]);

      try {
        const jobId = await uploadFile(projectId, file);
        setJobs((prev) =>
          prev.map((j) =>
            j.id === tmpId ? { ...j, id: jobId, status: "running" } : j
          )
        );
        startPoll(jobId);
      } catch (e) {
        setJobs((prev) =>
          prev.map((j) =>
            j.id === tmpId
              ? {
                  ...j,
                  status: "failed",
                  error: e instanceof Error ? e.message : "upload failed",
                }
              : j
          )
        );
      }
    },
    [startPoll]
  );

  const dismiss = useCallback((id: string) => {
    setJobs((prev) => prev.map((j) => (j.id === id ? { ...j, dismissed: true } : j)));
  }, []);

  return (
    <JobsContext.Provider value={{ jobs, addUpload, dismiss }}>
      {children}
    </JobsContext.Provider>
  );
}

export function useJobs() {
  const ctx = useContext(JobsContext);
  if (!ctx) throw new Error("useJobs must be used inside JobsProvider");
  return ctx;
}
