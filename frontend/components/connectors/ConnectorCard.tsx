"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Play, Pause, Pencil, Trash2, PlugIcon, Github, Terminal } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { ConnectorConfig } from "@/lib/api";
import { deleteConnector, patchConnector, triggerSync } from "@/lib/api";

interface Props {
  connector: ConnectorConfig;
  projectId: string;
  onEdit: (c: ConnectorConfig) => void;
  onSync: (c: ConnectorConfig, jobId: string) => void;
  onDeleted: (id: string) => void;
}

function connectorLabel(type: string) {
  return type === "github_issues" ? "GitHub Issues" : "HTTP Log";
}

function ConnectorIcon({ type }: { type: string }) {
  return type === "github_issues" ? <Github size={11} /> : <Terminal size={11} />;
}

function typeColor(type: string) {
  return type === "github_issues"
    ? "bg-violet-500/15 text-violet-300 border-violet-500/30"
    : "bg-cyan-500/15 text-cyan-300 border-cyan-500/30";
}

function connectorName(connector: ConnectorConfig): string {
  try {
    const cfg = JSON.parse(connector.config_json);
    if (connector.connector_type === "github_issues") {
      return `${cfg.owner}/${cfg.repo}`;
    }
    const url = new URL(cfg.url ?? "");
    return url.hostname;
  } catch {
    return connector.connector_type;
  }
}

function nextSyncLabel(connector: ConnectorConfig): string {
  if (!connector.last_polled_at) return "Never synced";
  const last = new Date(connector.last_polled_at).getTime();
  const next = last + connector.poll_interval * 60 * 1000;
  const now = Date.now();
  const diffMs = next - now;
  if (diffMs <= 0) return "Due now";
  const min = Math.round(diffMs / 60000);
  return `Next in ${min}m`;
}

function lastSyncLabel(connector: ConnectorConfig): string {
  if (!connector.last_polled_at) return "Never synced";
  const diff = Date.now() - new Date(connector.last_polled_at).getTime();
  const min = Math.round(diff / 60000);
  if (min < 1) return "Just now";
  if (min < 60) return `${min}m ago`;
  const hr = Math.round(min / 60);
  return `${hr}h ago`;
}

export function ConnectorCard({ connector, projectId, onEdit, onSync, onDeleted }: Props) {
  const [hovered, setHovered] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);


  const statusDot = connector.last_run_status === "failed"
    ? "bg-rose-500"
    : connector.is_active
    ? "bg-indigo-500 animate-pulse"
    : "bg-zinc-600";

  async function handleTogglePause() {
    await patchConnector(projectId, connector.id, { is_active: !connector.is_active });
  }

  async function handleSync() {
    const { job_id } = await triggerSync(projectId, connector.id);
    onSync(connector, job_id);
  }

  async function handleDelete() {
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    setDeleting(true);
    await deleteConnector(projectId, connector.id);
    onDeleted(connector.id);
  }

  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ type: "spring", stiffness: 300, damping: 24 }}
      onHoverStart={() => setHovered(true)}
      onHoverEnd={() => { setHovered(false); setConfirmDelete(false); }}
      className="bg-zinc-900 rounded-xl border border-zinc-800 p-5 cursor-default"
    >
      {/* top row */}
      <div className="flex items-center justify-between mb-2">
        <span className={cn(
          "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium border",
          typeColor(connector.connector_type)
        )}>
          <ConnectorIcon type={connector.connector_type} />
          {connectorLabel(connector.connector_type)}
        </span>
        <span className={cn("w-2.5 h-2.5 rounded-full", statusDot)} />
      </div>

      {/* name */}
      <p className="text-zinc-100 font-medium mb-1">{connectorName(connector)}</p>

      {/* meta row */}
      <div className="flex items-center gap-3 mb-3 font-mono text-xs text-zinc-400">
        <span>{lastSyncLabel(connector)}</span>
        <span className="text-zinc-600">·</span>
        <span>{nextSyncLabel(connector)}</span>
      </div>

      {/* action row */}
      <AnimatePresence>
        {hovered && (
          <motion.div
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 4 }}
            transition={{ duration: 0.15 }}
            className="flex items-center gap-1.5 pt-2 border-t border-zinc-800"
          >
            <Button size="sm" variant="ghost"
              className="h-7 px-2 text-indigo-400 hover:text-indigo-300 hover:bg-indigo-500/10"
              onClick={handleSync}
            >
              <Play size={12} className="mr-1" /> Sync
            </Button>
            <Button size="sm" variant="ghost"
              className="h-7 px-2 text-zinc-400 hover:text-zinc-200"
              onClick={handleTogglePause}
            >
              {connector.is_active
                ? <><Pause size={12} className="mr-1" /> Pause</>
                : <><Play size={12} className="mr-1" /> Resume</>
              }
            </Button>
            <Button size="sm" variant="ghost"
              className="h-7 px-2 text-zinc-400 hover:text-zinc-200"
              onClick={() => onEdit(connector)}
            >
              <Pencil size={12} />
            </Button>
            <Button size="sm" variant="ghost"
              className={cn(
                "h-7 px-2 ml-auto",
                confirmDelete
                  ? "text-rose-400 bg-rose-500/10 hover:bg-rose-500/20"
                  : "text-zinc-500 hover:text-rose-400 hover:bg-rose-500/10"
              )}
              onClick={handleDelete}
              disabled={deleting}
            >
              <Trash2 size={12} className="mr-1" />
              {confirmDelete ? "Confirm" : "Delete"}
            </Button>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
