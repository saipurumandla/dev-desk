"use client";

import Link from "next/link";
import { Folder, FolderOpen, Plus } from "lucide-react";
import type { Project } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Props {
  projects: Project[];
  activeProjectId?: string;
}

export function ProjectSwitcher({ projects, activeProjectId }: Props) {
  return (
    <nav aria-label="Projects" className="py-2">
      <p className="px-4 pb-1 text-xs text-muted">Projects</p>
      <ul>
        {projects.map((p) => {
          const active = p.id === activeProjectId;
          return (
            <li key={p.id}>
              <Link
                href={`/chat/${p.id}`}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex h-8 items-center gap-2 border-l-2 px-4 text-sm transition-colors duration-[120ms]",
                  active ? "border-accent bg-bg text-text" : "border-transparent text-muted hover:text-text"
                )}
              >
                {active ? <FolderOpen size={14} strokeWidth={1.75} className="shrink-0 text-accent" /> : <Folder size={14} strokeWidth={1.75} className="shrink-0" />}
                <span className="truncate">{p.name}</span>
                <span className="ml-auto text-xs tabular-nums text-muted">{p.document_count}</span>
              </Link>
            </li>
          );
        })}
      </ul>
      <Link
        href="/projects"
        className="mt-1 flex h-8 items-center gap-2 px-4 text-sm text-muted transition-colors duration-[120ms] hover:text-text"
      >
        <Plus size={14} strokeWidth={1.75} /> New project
      </Link>
    </nav>
  );
}
