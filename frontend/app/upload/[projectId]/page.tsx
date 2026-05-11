"use client";

import { use, useState } from "react";
import Link from "next/link";
import { DropZone } from "@/components/upload/DropZone";
import { AppShell } from "@/components/shell/AppShell";

export default function UploadPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = use(params);
  const [indexed, setIndexed] = useState(0);

  return (
    <AppShell section="upload" projectId={projectId}>
      <div className="max-w-2xl space-y-4 px-6 py-5">
        <h1 className="text-xl font-semibold">Upload files</h1>
        <p className="text-sm text-muted">
          PDF, text, markdown, log and GitHub issues JSON, up to 50 MB each. Files are indexed in the background.
        </p>
        <DropZone projectId={projectId} onUploadComplete={() => setIndexed((n) => n + 1)} />
        {indexed > 0 && (
          <p className="text-sm text-muted">
            {indexed} file{indexed > 1 ? "s" : ""} indexed this session.{" "}
            <Link href={`/chat/${projectId}`} className="text-accent hover:underline">Ask about them</Link>
          </p>
        )}
      </div>
    </AppShell>
  );
}
