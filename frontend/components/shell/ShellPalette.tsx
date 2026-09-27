"use client";

import { useRouter } from "next/navigation";
import { CommandPalette } from "@/components/shared/CommandPalette";
import type { Project } from "@/lib/api";

export function ShellPalette({ projects, projectId }: { projects: Project[]; projectId?: string }) {
  const router = useRouter();
  const go = (href: string) => () => router.push(href);
  const here = projectId
    ? [
        { id: "chat", label: "Ask a question", group: "This project", onSelect: go(`/chat/${projectId}`) },
        { id: "upload", label: "Upload files", group: "This project", onSelect: go(`/upload/${projectId}`) },
        { id: "connectors", label: "Manage connectors", group: "This project", onSelect: go(`/connectors/${projectId}`) },
        { id: "incidents", label: "Look at incidents", group: "This project", onSelect: go(`/incidents/${projectId}`) },
        { id: "activity", label: "See activity and history", group: "This project", onSelect: go(`/activity/${projectId}`) },
      ]
    : [];
  const items = [
    ...here,
    ...projects.map((p) => ({ id: `p-${p.id}`, label: p.name, group: "Projects", onSelect: go(`/chat/${p.id}`) })),
    { id: "all", label: "All projects", group: "Go to", onSelect: go("/projects") },
  ];
  return <CommandPalette items={items} />;
}
