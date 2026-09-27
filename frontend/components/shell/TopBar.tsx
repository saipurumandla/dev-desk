"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Activity, LogOut, MessageSquareText, Plug, Siren, Upload, type LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

export type Section = "chat" | "upload" | "connectors" | "incidents" | "activity" | "projects";

const TABS: { key: Section; label: string; Icon: LucideIcon; href: (id: string) => string }[] = [
  { key: "chat", label: "Chat", Icon: MessageSquareText, href: (id) => `/chat/${id}` },
  { key: "upload", label: "Upload", Icon: Upload, href: (id) => `/upload/${id}` },
  { key: "connectors", label: "Connectors", Icon: Plug, href: (id) => `/connectors/${id}` },
  { key: "incidents", label: "Incidents", Icon: Siren, href: (id) => `/incidents/${id}` },
  { key: "activity", label: "Activity", Icon: Activity, href: (id) => `/activity/${id}` },
];

export function TopBar({ projectId, section }: { projectId?: string; section: Section }) {
  const router = useRouter();

  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
  }

  return (
    <header className="flex h-9 shrink-0 items-stretch border-b border-line bg-chrome">
      <Link href="/projects" className="flex w-60 shrink-0 items-center border-r border-line px-4 text-sm font-semibold">
        dev-desk
      </Link>
      {projectId && (
        <nav className="flex items-stretch" aria-label="Project">
          {TABS.map((t) => {
            const active = section === t.key;
            return (
              <Link
                key={t.key}
                href={t.href(projectId)}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "-mb-px flex items-center gap-2 border-r border-t-2 border-r-line px-4 text-sm transition-colors duration-[120ms]",
                  active ? "border-t-accent bg-bg text-text" : "border-t-transparent text-muted hover:text-text"
                )}
              >
                <t.Icon size={14} strokeWidth={1.75} className={active ? "text-accent" : undefined} />
                {t.label}
              </Link>
            );
          })}
        </nav>
      )}
      <button
        type="button"
        onClick={signOut}
        className="ml-auto flex items-center gap-1.5 px-4 text-sm text-muted transition-colors duration-[120ms] hover:text-text"
      >
        <LogOut size={14} strokeWidth={1.75} /> Sign out
      </button>
    </header>
  );
}
