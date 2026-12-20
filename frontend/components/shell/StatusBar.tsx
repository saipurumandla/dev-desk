"use client";

import { FolderOpen } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";

export function StatusBar({ projectName, status }: { projectName?: string; status?: string }) {
  return (
    <footer className="flex h-6 shrink-0 items-center gap-4 whitespace-nowrap border-t border-line bg-chrome px-3 text-xs text-muted">
      {projectName && (
        <span className="flex min-w-0 shrink items-center gap-1.5"><FolderOpen size={12} strokeWidth={1.75} className="shrink-0" /> <span className="truncate">{projectName}</span></span>
      )}
      {status && <span className="min-w-0 truncate">{status}</span>}
      {/* phones have no ctrl key */}
      <span className="ml-auto hidden md:inline"><kbd className="font-mono">Ctrl K</kbd> commands</span>
      <span className="ml-auto shrink-0 md:ml-0"><ThemeToggle /></span>
    </footer>
  );
}
