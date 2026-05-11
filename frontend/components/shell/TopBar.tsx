"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogOut } from "lucide-react";
import { cn } from "@/lib/utils";
import { ThemeToggle } from "./ThemeToggle";

export type Section = "chat" | "upload" | "connectors" | "projects";

const TABS: { key: Section; label: string; href: (id: string) => string }[] = [
  { key: "chat", label: "Chat", href: (id) => `/chat/${id}` },
  { key: "upload", label: "Upload", href: (id) => `/upload/${id}` },
  { key: "connectors", label: "Connectors", href: (id) => `/connectors/${id}` },
];

export function TopBar({ projectId, projectName, section }: { projectId?: string; projectName?: string; section: Section }) {
  const router = useRouter();

  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
  }

  return (
    <header className="flex h-10 shrink-0 items-center gap-6 border-b border-line bg-bg px-4">
      <Link href="/projects" className="text-sm font-semibold text-text">dev-desk</Link>
      {projectId && (
        <>
          <span className="truncate text-sm text-muted">{projectName ?? ""}</span>
          <nav className="flex h-full items-stretch gap-4" aria-label="Project">
            {TABS.map((t) => (
              <Link
                key={t.key}
                href={t.href(projectId)}
                aria-current={section === t.key ? "page" : undefined}
                className={cn(
                  "flex items-center border-b-2 text-sm transition-colors duration-[120ms]",
                  section === t.key ? "border-accent text-text" : "border-transparent text-muted hover:text-text"
                )}
              >
                {t.label}
              </Link>
            ))}
          </nav>
        </>
      )}
      <div className="ml-auto flex items-center gap-2">
        <span className="hidden text-xs text-muted md:inline">
          <kbd className="rounded border border-line px-1 font-mono">Ctrl K</kbd> commands
        </span>
        <ThemeToggle />
        <button
          type="button"
          onClick={signOut}
          className="flex h-7 items-center gap-1.5 rounded px-2 text-sm text-muted transition-colors duration-[120ms] hover:bg-panel hover:text-text"
        >
          <LogOut size={16} strokeWidth={1.75} /> Sign out
        </button>
      </div>
    </header>
  );
}
