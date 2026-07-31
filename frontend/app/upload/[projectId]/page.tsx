"use client";

import { use } from "react";
import Link from "next/link";
import { Check, LoaderCircle, TriangleAlert, Upload } from "lucide-react";
import { AppShell } from "@/components/shell/AppShell";
import { DropZone } from "@/components/upload/DropZone";
import { fileKind } from "@/components/upload/fileKind";
import { useJobs, type DisplayStatus } from "@/lib/jobs-context";
import { cn } from "@/lib/utils";

const STATUS: Record<DisplayStatus, { label: string; Icon: typeof Check; tone: string }> = {
  uploading: { label: "uploading", Icon: Upload, tone: "text-muted" },
  pending: { label: "queued", Icon: LoaderCircle, tone: "text-muted" },
  running: { label: "indexing", Icon: LoaderCircle, tone: "text-accent" },
  completed: { label: "indexed", Icon: Check, tone: "text-ok" },
  failed: { label: "failed", Icon: TriangleAlert, tone: "text-sev-high" },
};

export default function UploadPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = use(params);
  const jobs = useJobs().jobs.filter((j) => j.projectId === projectId);
  const done = jobs.filter((j) => j.status === "completed").length;
  const working = jobs.filter((j) => j.status === "uploading" || j.status === "running" || j.status === "pending").length;

  return (
    <AppShell section="upload" projectId={projectId} status={working ? `${working} indexing` : `${done} indexed`}>
      <div className="max-w-3xl px-6 py-5">
        <h1 className="text-xl font-semibold">Upload</h1>
        <p className="mb-4 mt-1 text-sm text-muted">Files are indexed in the background, you can keep working.</p>
        <DropZone projectId={projectId} />

        <h2 className="mb-2 mt-6 text-xs text-muted">This session</h2>
        {jobs.length === 0 ? (
          <p className="border-t border-line pt-3 text-sm text-muted">Nothing uploaded yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-y border-line text-left text-xs text-muted">
                <th className="py-2 font-normal">File</th>
                <th className="py-2 font-normal">Type</th>
                <th className="py-2 font-normal">Status</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((j) => {
                const k = fileKind(j.filename);
                const s = STATUS[j.status];
                return (
                  <tr key={j.id} className="border-b border-line">
                    <td className="max-w-72 truncate py-2 pr-4 font-mono text-[13px]">{j.filename}</td>
                    <td className={cn("py-2 pr-4 text-xs", k.tone)}>
                      <span className="flex items-center gap-1"><k.Icon size={12} strokeWidth={1.75} /> {k.label}</span>
                    </td>
                    <td className={cn("py-2 text-xs", s.tone)}>
                      <span className="flex items-center gap-1.5">
                        <s.Icon size={12} strokeWidth={1.75} className={j.status === "running" ? "motion-safe:animate-spin" : undefined} />
                        {j.status === "failed" && j.error ? `${s.label}: ${j.error}` : s.label}
                        {j.status === "running" && j.pages && <span className="font-mono">page {j.pages.done} of {j.pages.total}</span>}
                      </span>
                      {j.note && <span className="mt-0.5 block text-sev-mid">{j.note}</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
        {done > 0 && (
          <p className="mt-4 text-sm">
            <Link href={`/chat/${projectId}`} className="text-accent hover:underline">Ask about what you uploaded</Link>
          </p>
        )}
      </div>
    </AppShell>
  );
}
