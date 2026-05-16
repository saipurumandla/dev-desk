"use client";

import { FolderOpen } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";

export function StatusBar({ projectName, status }: { projectName?: string; status?: string }) {
  return (
    <footer className="flex h-6 shrink-0 items-center gap-4 border-t border-line bg-chrome px-3 text-xs text-muted">
      {projectName && (
        <span className="flex items-center gap-1.5"><FolderOpen size={12} strokeWidth={1.75} /> {projectName}</span>
      )}
      {status && <span>{status}</span>}
      <span className="ml-auto"><kbd className="font-mono">Ctrl K</kbd> commands</span>
      <ThemeToggle />
    </footer>
  );
}
