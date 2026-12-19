"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Activity, LogOut, MessageSquareText, PanelLeft, Plug, Siren, Upload, type LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

export type Section = "chat" | "upload" | "connectors" | "incidents" | "activity" | "projects";

const TABS: { key: Section; label: string; Icon: LucideIcon; href: (id: string) => string }[] = [
  { key: "chat", label: "Chat", Icon: MessageSquareText, href: (id) => `/chat/${id}` },
  { key: "upload", label: "Upload", Icon: Upload, href: (id) => `/upload/${id}` },
  { key: "connectors", label: "Connectors", Icon: Plug, href: (id) => `/connectors/${id}` },
  { key: "incidents", label: "Incidents", Icon: Siren, href: (id) => `/incidents/${id}` },
  { key: "activity", label: "Activity", Icon: Activity, href: (id) => `/activity/${id}` },
];

interface Props {
  projectId?: string;
  section: Section;
  menuOpen?: boolean;
  onMenu?: () => void;
}

export function TopBar({ projectId, section, menuOpen = false, onMenu }: Props) {
  const router = useRouter();

  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
  }

  return (
    <header className="flex h-9 shrink-0 items-stretch border-b border-line bg-chrome">
      {onMenu && (
        <button
          type="button"
          onClick={onMenu}
          aria-label="Projects and filters"
          aria-expanded={menuOpen}
          aria-controls="side-pane"
          className={cn(
            "flex shrink-0 items-center border-r border-line px-3 transition-colors duration-[120ms] hover:text-text md:hidden",
            menuOpen ? "text-accent" : "text-muted"
          )}
        >
          <PanelLeft size={16} strokeWidth={1.75} />
        </button>
      )}
      <Link href="/projects" className="hidden w-60 shrink-0 items-center border-r border-line px-4 text-sm font-semibold md:flex">
        dev-desk
      </Link>
      {projectId && (
        <nav className="flex min-w-0 items-stretch overflow-x-auto" aria-label="Project">
          {TABS.map((t) => {
            const active = section === t.key;
            return (
              <Link
                key={t.key}
                href={t.href(projectId)}
                aria-current={active ? "page" : undefined}
                aria-label={t.label}
                className={cn(
                  "-mb-px flex shrink-0 items-center gap-2 border-r border-t-2 border-r-line px-3 text-sm transition-colors duration-[120ms] sm:px-4",
                  active ? "border-t-accent bg-bg text-text" : "border-t-transparent text-muted hover:text-text"
                )}
              >
                <t.Icon size={14} strokeWidth={1.75} className={active ? "text-accent" : undefined} />
                <span className="hidden sm:inline">{t.label}</span>
              </Link>
            );
          })}
        </nav>
      )}
      <button
        type="button"
        onClick={signOut}
        aria-label="Sign out"
        className="ml-auto flex shrink-0 items-center gap-1.5 px-3 text-sm text-muted transition-colors duration-[120ms] hover:text-text sm:px-4"
      >
        <LogOut size={14} strokeWidth={1.75} /> <span className="hidden sm:inline">Sign out</span>
      </button>
    </header>
  );
}
