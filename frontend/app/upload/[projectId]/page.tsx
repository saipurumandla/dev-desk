"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { DropZone } from "@/components/upload/DropZone";
import { fetchProject, type Project } from "@/lib/api";

export default function UploadPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = use(params);
  const [project, setProject] = useState<Project | null>(null);
  const [indexed, setIndexed] = useState(0);

  useEffect(() => {
    fetchProject(projectId).then(setProject).catch(console.error);
  }, [projectId]);

  return (
    <div className="min-h-screen bg-[#09090b] p-8">
      <div className="max-w-xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <Link href="/projects" className="text-zinc-500 hover:text-zinc-300 text-xs transition-colors">
              ← Projects
            </Link>
            <h1 className="text-xl font-semibold text-zinc-50 mt-1">
              {project?.name ?? "Loading…"}
            </h1>
          </div>
          <Link
            href={`/chat/${projectId}`}
            className="px-3 py-1.5 rounded-lg text-xs bg-indigo-500/15 hover:bg-indigo-500/25 text-indigo-400 transition-colors"
          >
            Go to Chat →
          </Link>
        </div>
        <DropZone
          projectId={projectId}
          onUploadComplete={() => setIndexed((n) => n + 1)}
        />
        {indexed > 0 && (
          <p className="text-xs text-zinc-500 font-mono text-center">
            {indexed} file{indexed > 1 ? "s" : ""} indexed this session
          </p>
        )}
      </div>
    </div>
  );
}
