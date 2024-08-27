"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import { cn } from "@/lib/utils";

interface Props {
  projectId: string;
  onUploadComplete?: (chunksIndexed: number) => void;
}

type UploadState = "idle" | "uploading" | "done" | "error";

export function DropZone({ projectId, onUploadComplete }: Props) {
  const [state, setState] = useState<UploadState>("idle");
  const [message, setMessage] = useState("");

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (!acceptedFiles.length) return;
      setState("uploading");
      setMessage("");

      for (const file of acceptedFiles) {
        const form = new FormData();
        form.append("file", file);
        try {
          const res = await fetch(`/api/projects/${projectId}/ingest`, {
            method: "POST",
            body: form,
          });
          if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: "upload failed" }));
            throw new Error(err.detail ?? "upload failed");
          }
          const data = await res.json();
          onUploadComplete?.(data.chunks_indexed);
          setMessage(`Indexed ${data.chunks_indexed} chunks from ${file.name}`);
          setState("done");
        } catch (e) {
          setMessage(e instanceof Error ? e.message : "upload failed");
          setState("error");
        }
      }
    },
    [projectId, onUploadComplete]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [], "text/plain": [], "text/markdown": [] },
    multiple: false,
    disabled: state === "uploading",
  });

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={cn(
          "border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors duration-200",
          isDragActive
            ? "border-indigo-500 bg-indigo-500/5"
            : "border-zinc-700 hover:border-zinc-500",
          state === "uploading" && "opacity-60 cursor-not-allowed"
        )}
      >
        <input {...getInputProps()} />
        <p className="text-sm text-zinc-400">
          {state === "uploading"
            ? "Uploading…"
            : isDragActive
            ? "Drop file here"
            : "Drag & drop a PDF, .txt, or .md file, or click to select"}
        </p>
      </div>
      <AnimatePresence>
        {message && (
          <motion.p
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className={cn(
              "text-xs font-mono px-3 py-2 rounded-lg",
              state === "error"
                ? "bg-rose-500/10 text-rose-400"
                : "bg-emerald-500/10 text-emerald-400"
            )}
          >
            {message}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}
