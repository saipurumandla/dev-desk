"use client";

import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Github, Terminal } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ConnectorConfig } from "@/lib/api";

interface SyncEvent {
  event: string;
  data: Record<string, unknown>;
}

interface Props {
  projectId: string;
  connector: ConnectorConfig;
  jobId: string;
  open: boolean;
  onOpenChange: (v: boolean) => void;
}

function connectorName(c: ConnectorConfig): string {
  try {
    const cfg = JSON.parse(c.config_json);
    if (c.connector_type === "github_issues") return `${cfg.owner}/${cfg.repo}`;
    const url = new URL(cfg.url ?? "");
    return url.hostname;
  } catch {
    return c.connector_type;
  }
}

function eventStyle(event: string): string {
  switch (event) {
    case "start": return "text-zinc-400";
    case "progress": return "text-zinc-300";
    case "chunk": return "text-indigo-400";
    case "done": return "text-emerald-400";
    case "error": return "text-rose-400";
    default: return "text-zinc-500";
  }
}

function eventPrefix(event: string): string {
  switch (event) {
    case "start": return "▶";
    case "progress": return "→";
    case "chunk": return "·";
    case "done": return "✓";
    case "error": return "✗";
    default: return " ";
  }
}

function formatEventLine(ev: SyncEvent): string {
  const d = ev.data;
  switch (ev.event) {
    case "start": return `Starting sync…`;
    case "progress": return `Fetched ${d.fetched ?? 0} · ${d.new ?? 0} new · ${d.duplicate ?? 0} duplicate`;
    case "chunk": return `chunk ${String(d.id ?? "").slice(0, 8)} indexed`;
    case "done": return `Done — ${d.total ?? 0} chunks in ${d.ms ?? 0}ms`;
    case "error": return `${d.message ?? "Unknown error"}`;
    default: return JSON.stringify(d);
  }
}

export function SyncProgressPanel({ projectId, connector, jobId, open, onOpenChange }: Props) {
  const [events, setEvents] = useState<SyncEvent[]>([]);
  const [done, setDone] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open || !jobId) return;
    setEvents([]);
    setDone(false);

    const url = `/api/connectors/${projectId}/${connector.id}/sync/${jobId}/stream`;
    const es = new EventSource(url);

    const handle = (event: string) => (e: MessageEvent) => {
      const data = JSON.parse(e.data);
      setEvents(prev => [...prev, { event, data }]);
      if (event === "done" || event === "error") {
        setDone(true);
        es.close();
      }
    };

    es.addEventListener("start", handle("start"));
    es.addEventListener("progress", handle("progress"));
    es.addEventListener("chunk", handle("chunk"));
    es.addEventListener("done", handle("done"));
    es.addEventListener("error", handle("error"));

    return () => es.close();
  }, [open, jobId, projectId, connector.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events]);

  const Icon = connector.connector_type === "github_issues" ? Github : Terminal;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        className="w-[480px] bg-zinc-900 border-zinc-800 p-0 flex flex-col"
      >
        <SheetHeader className="px-5 py-4 border-b border-zinc-800">
          <SheetTitle className="flex items-center gap-2 text-zinc-100">
            <Icon size={14} className="text-zinc-400" />
            {connectorName(connector)}
          </SheetTitle>
          <p className="text-zinc-400 text-xs font-mono">
            {done ? "Sync complete" : "Syncing now"} · job {jobId.slice(0, 8)}…
          </p>
        </SheetHeader>

        <div className="flex-1 overflow-hidden p-4">
          <div className="bg-zinc-950 rounded-lg p-4 font-mono text-xs h-full max-h-[60vh] overflow-y-auto">
            <AnimatePresence initial={false}>
              {events.map((ev, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ type: "spring", stiffness: 280, damping: 24 }}
                  className={cn("flex gap-2 mb-1", eventStyle(ev.event))}
                >
                  <span className="w-3 shrink-0">{eventPrefix(ev.event)}</span>
                  <span>{formatEventLine(ev)}</span>
                </motion.div>
              ))}
            </AnimatePresence>
            {!done && events.length === 0 && (
              <span className="text-zinc-600">Waiting for events…</span>
            )}
            <div ref={bottomRef} />
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}
