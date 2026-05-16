"use client";

import { useEffect, useState, type ReactNode } from "react";
import { fetchProjects, type Project } from "@/lib/api";
import { ProjectSwitcher } from "@/components/sidebar/ProjectSwitcher";
import { ShellPalette } from "./ShellPalette";
import { StatusBar } from "./StatusBar";
import { TopBar, type Section } from "./TopBar";

interface Props {
  section: Section;
  projectId?: string;
  // extra left pane content, under the project list
  left?: ReactNode;
  evidence?: ReactNode;
  status?: string;
  children: ReactNode;
}

export function AppShell({ section, projectId, left, evidence, status, children }: Props) {
  const [projects, setProjects] = useState<Project[]>([]);

  useEffect(() => {
    fetchProjects().then(setProjects).catch(() => setProjects([]));
  }, []);

  const project = projects.find((p) => p.id === projectId);

  return (
    <div className="flex h-screen flex-col bg-bg text-text">
      <TopBar projectId={projectId} section={section} />
      <div className="flex min-h-0 flex-1">
        <aside className="flex w-60 shrink-0 flex-col overflow-y-auto border-r border-line bg-panel">
          <ProjectSwitcher projects={projects} activeProjectId={projectId} />
          {left}
        </aside>
        <main className="min-w-0 flex-1 overflow-y-auto">{children}</main>
        {evidence && (
          <aside className="hidden w-[360px] shrink-0 overflow-y-auto border-l border-line bg-panel min-[1100px]:block" aria-label="Evidence">
            {evidence}
          </aside>
        )}
      </div>
      <StatusBar projectName={project?.name} status={status} />
      <ShellPalette projects={projects} projectId={projectId} />
    </div>
  );
}
