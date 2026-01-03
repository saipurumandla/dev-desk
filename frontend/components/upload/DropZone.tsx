"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { cn } from "@/lib/utils";
import { useJobs } from "@/lib/jobs-context";

interface Props {
  projectId: string;
  onUploadComplete?: () => void;
}

export function DropZone({ projectId }: Props) {
  const { addUpload } = useJobs();
  const [busy, setBusy] = useState(false);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (!acceptedFiles.length || busy) return;
      setBusy(true);
      try {
        await addUpload(projectId, acceptedFiles[0]);
      } finally {
        setBusy(false);
      }
    },
    [projectId, busy, addUpload]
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
        {isDragActive
          ? "Drop file here"
          : "Drag & drop a PDF, .txt, .md, .log, or .json file, or click to select"}
      </p>
    </div>
  );
}
