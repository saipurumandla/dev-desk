"use client";

import { useState } from "react";
import { Pause, Play, RefreshCw, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { deleteConnector, patchConnector, triggerSync, type ConnectorConfig } from "@/lib/api";
import { CONNECTOR_TYPES, connectorName, connectorState, lastSync, minutesLabel, nextSync } from "./connectorInfo";

interface Props {
  projectId: string;
  connectors: ConnectorConfig[];
  onChanged: (c: ConnectorConfig) => void;
  onDeleted: (id: string) => void;
  onSync: (c: ConnectorConfig, jobId: string) => void;
}

const STATE_TONE = { active: "text-ok", paused: "text-muted", failed: "text-sev-high" };
const ACTION = "flex h-7 items-center gap-1.5 rounded px-2 text-xs text-muted transition-colors duration-[120ms] hover:bg-panel hover:text-text disabled:opacity-50";

export function ConnectorTable({ projectId, connectors, onChanged, onDeleted, onSync }: Props) {
  const [confirm, setConfirm] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function run(id: string, work: () => Promise<void>) {
    setBusy(id);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "request failed");
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      {error && <p role="alert" className="px-6 pb-2 text-sm text-sev-high">{error}</p>}
      <table className="w-full text-sm">
        <thead>
          <tr className="border-y border-line text-left text-xs text-muted">
            <th className="py-2 pl-6 font-normal">Source</th>
            <th className="py-2 font-normal">State</th>
            <th className="py-2 font-normal">Last sync</th>
            <th className="py-2 font-normal">Next</th>
            <th className="py-2 font-normal">Every</th>
            <th className="py-2 font-normal">Keep</th>
            <th className="py-2 pr-6"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {connectors.map((c) => {
            const t = CONNECTOR_TYPES[c.connector_type];
            const state = connectorState(c);
            return (
              <tr key={c.id} className="border-b border-line hover:bg-panel/60">
                <td className="py-2 pl-6">
                  <div className="font-mono text-[13px]">{connectorName(c)}</div>
                  <div className={cn("mt-0.5 flex items-center gap-1 text-xs", t.tone)}>
                    <t.Icon size={12} strokeWidth={1.75} /> {t.label}
                  </div>
                </td>
                <td className={cn("py-2 text-xs", STATE_TONE[state])} title={c.last_run_error ?? undefined}>
                  {state}
                  {state === "failed" && c.last_run_error && (
                    <div className="max-w-56 truncate text-muted">{c.last_run_error}</div>
                  )}
                </td>
                <td className="py-2 font-mono text-xs text-muted">{lastSync(c)}</td>
                <td className="py-2 font-mono text-xs text-muted">{nextSync(c)}</td>
                <td className="py-2 font-mono text-xs text-muted">{minutesLabel(c.poll_interval)}</td>
                <td className="py-2 font-mono text-xs text-muted">{c.retention_days ? `${c.retention_days} d` : "always"}</td>
                <td className="py-2 pr-6">
                  <div className="flex justify-end gap-1">
                    <button type="button" className={ACTION} disabled={busy === c.id}
                      onClick={() => run(c.id, async () => onSync(c, (await triggerSync(projectId, c.id)).job_id))}>
                      <RefreshCw size={14} strokeWidth={1.75} /> Sync
                    </button>
                    <button type="button" className={ACTION} disabled={busy === c.id}
                      onClick={() => run(c.id, async () => onChanged(await patchConnector(projectId, c.id, { is_active: !c.is_active })))}>
                      {c.is_active ? <><Pause size={14} strokeWidth={1.75} /> Pause</> : <><Play size={14} strokeWidth={1.75} /> Resume</>}
                    </button>
                    <button type="button" disabled={busy === c.id}
                      className={cn(ACTION, confirm === c.id && "text-sev-high hover:text-sev-high")}
                      onBlur={() => setConfirm(null)}
                      onClick={() => confirm === c.id
                        ? run(c.id, async () => { await deleteConnector(projectId, c.id); onDeleted(c.id); })
                        : setConfirm(c.id)}>
                      <Trash2 size={14} strokeWidth={1.75} /> {confirm === c.id ? "Really delete?" : "Delete"}
                    </button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </>
  );
}
