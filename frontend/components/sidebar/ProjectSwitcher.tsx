"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import { PlugIcon } from "lucide-react";
import { fetchConnectors, fetchProjects, type ConnectorConfig, type Project } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Props {
  activeProjectId?: string;
}

export function ProjectSwitcher({ activeProjectId }: Props) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [connectorCounts, setConnectorCounts] = useState<Record<string, number>>({});
  const pathname = usePathname();

  useEffect(() => {
    fetchProjects()
      .then((projs) => {
        setProjects(projs);
        projs.forEach((p) => {
          fetchConnectors(p.id)
            .then((conns) =>
              setConnectorCounts((prev) => ({ ...prev, [p.id]: conns.filter((c) => c.is_active).length }))
            )
            .catch(() => {});
        });
      })
      .catch(console.error);
  }, []);

  return (
    <aside className="w-60 shrink-0 bg-zinc-900 border-r border-zinc-800 flex flex-col h-full">
      <div className="px-4 py-4 border-b border-zinc-800">
        <p className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">Projects</p>
      </div>
      <nav className="flex-1 overflow-y-auto py-2 space-y-0.5 px-2">
        {projects.map((p) => {
          const active = p.id === activeProjectId;
          return (
            <Link key={p.id} href={`/chat/${p.id}`}>
              <motion.div
                whileHover={{ x: 2 }}
                className={cn(
                  "px-3 py-2.5 rounded-lg cursor-pointer transition-colors",
                  active
                    ? "bg-zinc-800 border-l-2 border-indigo-500"
                    : "hover:bg-zinc-800 border-l-2 border-transparent"
                )}
              >
                <p className={cn("text-sm truncate", active ? "text-zinc-50" : "text-zinc-400")}>
                  {p.name}
                </p>
                <div className="flex items-center gap-2 mt-0.5">
                  <span className="text-xs text-zinc-600">{p.document_count} docs</span>
                  {p.last_indexed_at && (
                    <span className="text-xs text-zinc-700">
                      · {new Date(p.last_indexed_at).toLocaleDateString()}
                    </span>
                  )}
                </div>
              </motion.div>
            </Link>
          );
        })}
      </nav>

      {/* Project actions */}
      {activeProjectId && (
        <div className="px-2 py-2 border-t border-zinc-800">
          <Link href={`/connectors/${activeProjectId}`}>
            <motion.div
              whileHover={{ x: 2 }}
              className={cn(
                "flex items-center gap-2 px-3 py-2 rounded-lg text-xs transition-colors",
                pathname?.startsWith(`/connectors/${activeProjectId}`)
                  ? "text-indigo-400 bg-zinc-800"
                  : "text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800"
              )}
            >
              <PlugIcon size={12} />
              <span>Connectors</span>
              {(connectorCounts[activeProjectId] ?? 0) > 0 && (
                <span className="ml-auto bg-zinc-700 text-zinc-400 rounded-full px-1.5 text-[10px]">
                  {connectorCounts[activeProjectId]}
                </span>
              )}
            </motion.div>
          </Link>
        </div>
      )}

      <div className="px-4 py-3 border-t border-zinc-800">
        <Link
          href="/projects"
          className="text-xs text-zinc-500 hover:text-zinc-300 transition-colors"
        >
          + New project
        </Link>
      </div>
    </aside>
  );
}
