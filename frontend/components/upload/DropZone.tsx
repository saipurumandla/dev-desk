"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload } from "lucide-react";
import { cn } from "@/lib/utils";
import { useJobs } from "@/lib/jobs-context";

export const ACCEPT = {
  "application/pdf": [".pdf"],
  "text/plain": [".txt", ".log"],
  "text/markdown": [".md"],
  "application/json": [".json"],
};

export function DropZone({ projectId }: { projectId: string }) {
  const { addUpload } = useJobs();
  const [busy, setBusy] = useState(false);
  const [rejected, setRejected] = useState<string[]>([]);

  const onDrop = useCallback(
    async (files: File[], refused: { file: File }[]) => {
      setRejected(refused.map((r) => r.file.name));
      if (!files.length) return;
      setBusy(true);
      try {
        // one by one, the server indexes in a queue anyway
        for (const file of files) await addUpload(projectId, file);
      } finally {
        setBusy(false);
      }
    },
    [projectId, addUpload]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: ACCEPT, maxSize: 50 * 1024 * 1024, disabled: busy,
  });

  return (
    <div>
      <div
        {...getRootProps()}
        className={cn(
          "flex cursor-pointer items-center gap-4 rounded border border-dashed px-5 py-6 transition-colors duration-[120ms]",
          isDragActive ? "border-accent bg-panel" : "border-line hover:border-muted",
          busy && "cursor-wait opacity-60"
        )}
      >
        <input {...getInputProps()} />
        <Upload size={20} strokeWidth={1.75} className="shrink-0 text-accent" />
        <div className="text-sm">
          <p>{isDragActive ? "Drop to upload" : busy ? "Uploading" : "Drop files here, or click to pick them"}</p>
          <p className="mt-0.5 text-xs text-muted">
            <span className="text-hl-blue">.pdf .txt</span> docs · <span className="text-hl-orange">.log</span> logs ·{" "}
            <span className="text-hl-green">.json</span> GitHub issues · <span className="text-hl-purple">.md</span> notes · up to 50 MB
          </p>
        </div>
      </div>
      {rejected.length > 0 && (
        <p role="alert" className="mt-2 text-xs text-sev-high">Skipped, wrong type or too big: {rejected.join(", ")}</p>
      )}
    </div>
  );
}
