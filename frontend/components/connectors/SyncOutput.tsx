"use client";

import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ConnectorConfig } from "@/lib/api";
import { connectorName } from "./connectorInfo";

interface Line {
  event: string;
  text: string;
}

const TONE: Record<string, string> = { done: "text-ok", error: "text-sev-high", progress: "text-text" };

export function describe(event: string, d: Record<string, unknown>): string {
  switch (event) {
    case "start": return "sync started";
    case "progress": return `fetched ${d.fetched ?? 0}, new ${d.new ?? 0}, same as before ${d.duplicate ?? 0}`;
    case "done": return d.total === undefined ? "finished" : `finished: ${d.total} new items in ${d.ms ?? 0} ms`;
    case "error": return `failed: ${d.message ?? "unknown error"}`;
    default: return JSON.stringify(d);
  }
}

// like the build output panel of an editor
interface Props {
  projectId: string;
  connector: ConnectorConfig;
  jobId: string;
  onClose: () => void;
  onFinished?: () => void;
}

export function SyncOutput({ projectId, connector, jobId, onClose, onFinished }: Props) {
  const [lines, setLines] = useState<Line[]>([]);
  const [finished, setFinished] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const finishedRef = useRef(onFinished);
  useEffect(() => {
    finishedRef.current = onFinished;
  }, [onFinished]);

  useEffect(() => {
    const es = new EventSource(`/api/connectors/${projectId}/${connector.id}/sync/${jobId}/stream`);
    const on = (event: string) => (e: Event) => {
      const raw = (e as MessageEvent).data;
      // "error" with no data is the connection, not the sync
      const data = raw ? JSON.parse(raw) : { message: "lost connection to the server" };
      setLines((prev) => [...prev, { event, text: describe(event, data) }]);
      if (event === "done" || event === "error") {
        setFinished(true);
        es.close();
        finishedRef.current?.();
      }
    };
    for (const name of ["start", "progress", "done", "error"]) es.addEventListener(name, on(name));
    return () => es.close();
  }, [projectId, connector.id, jobId]);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [lines]);

  return (
    <section aria-label="Sync output" className="flex h-56 shrink-0 flex-col border-t border-line bg-panel">
      <header className="flex h-8 shrink-0 items-center gap-3 border-b border-line px-4 text-xs">
        <span className="font-semibold">Output</span>
        <span className="font-mono text-muted">{connectorName(connector)} · job {jobId.slice(0, 8)}</span>
        <span className={finished ? "text-ok" : "text-accent"}>{finished ? "finished" : "running"}</span>
        <button type="button" onClick={onClose} aria-label="Close output" className="ml-auto text-muted hover:text-text">
          <X size={14} strokeWidth={1.75} />
        </button>
      </header>
      <div className="flex-1 overflow-y-auto bg-code px-4 py-2 font-mono text-xs leading-5">
        {lines.length === 0 && <p className="text-muted">waiting for the first event</p>}
        {lines.map((l, i) => (
          <p key={i} className={cn(TONE[l.event] ?? "text-muted")}>
            <span className="mr-2 text-muted">{String(i + 1).padStart(3, " ")}</span>{l.text}
          </p>
        ))}
        <div ref={end} />
      </div>
    </section>
  );
}
