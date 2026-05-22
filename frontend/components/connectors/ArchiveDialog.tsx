"use client";

import { useEffect, useState } from "react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { fetchArchiveStats, restoreChunk, type ArchiveStat, type ConnectorConfig } from "@/lib/api";
import { connectorName, serverTime } from "./connectorInfo";

interface Props {
  projectId: string;
  connectors: ConnectorConfig[];
  open: boolean;
  onOpenChange: (v: boolean) => void;
}

const day = (iso: string | null) => (iso ? new Date(serverTime(iso)).toLocaleDateString() : "-");

export function ArchiveDialog({ projectId, connectors, open, onOpenChange }: Props) {
  const [stats, setStats] = useState<ArchiveStat[] | null>(null);
  const [chunkId, setChunkId] = useState("");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [restoring, setRestoring] = useState(false);

  useEffect(() => {
    if (!open) return;
    fetchArchiveStats(projectId).then(setStats).catch(() => setStats([]));
  }, [open, projectId]);

  async function restore(e: React.FormEvent) {
    e.preventDefault();
    if (!chunkId.trim()) return;
    setRestoring(true);
    try {
      const r = await restoreChunk(projectId, chunkId.trim());
      setNote({ ok: true, text: `Restored ${r.chunks} chunk${r.chunks === 1 ? "" : "s"}, search finds it again.` });
      setChunkId("");
    } catch (err) {
      setNote({ ok: false, text: err instanceof Error ? err.message : "restore failed" });
    } finally {
      setRestoring(false);
    }
  }

  const name = (id: string) => {
    const c = connectors.find((x) => x.id === id);
    return c ? connectorName(c) : `${id.slice(0, 8)} (deleted)`;
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="w-[560px]">
        <div className="border-b border-line px-5 py-3">
          <DialogTitle>Archive</DialogTitle>
          <DialogDescription className="text-xs">Items older than the keep time leave search but stay here.</DialogDescription>
        </div>
        <div className="max-h-72 overflow-y-auto">
          {stats === null ? (
            <p className="px-5 py-4 text-sm text-muted">Loading</p>
          ) : stats.length === 0 ? (
            <p className="px-5 py-4 text-sm text-muted">Nothing archived yet.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-xs text-muted">
                  <th className="py-2 pl-5 font-normal">Connector</th>
                  <th className="py-2 text-right font-normal">Chunks</th>
                  <th className="py-2 pl-4 font-normal">Oldest</th>
                  <th className="py-2 pr-5 font-normal">Newest</th>
                </tr>
              </thead>
              <tbody>
                {stats.map((s) => (
                  <tr key={s.connector_id} className="border-b border-line">
                    <td className="py-2 pl-5 font-mono text-[13px]">{name(s.connector_id)}</td>
                    <td className="py-2 text-right font-mono text-xs">{s.count}</td>
                    <td className="py-2 pl-4 font-mono text-xs text-muted">{day(s.oldest)}</td>
                    <td className="py-2 pr-5 font-mono text-xs text-muted">{day(s.newest)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        <form onSubmit={restore} className="border-t border-line px-5 py-3">
          <label htmlFor="restore-id" className="mb-1 block text-xs text-muted">Restore a chunk by id</label>
          <div className="flex gap-2">
            <Input id="restore-id" value={chunkId} className="font-mono"
              onChange={(e) => { setChunkId(e.target.value); setNote(null); }} placeholder="chunk id" />
            <button type="submit" disabled={!chunkId.trim() || restoring}
              className="h-8 shrink-0 rounded bg-accent px-3 text-sm font-medium text-accent-text disabled:opacity-60">
              Restore
            </button>
          </div>
          {note && <p role="status" className={`mt-2 text-xs ${note.ok ? "text-ok" : "text-sev-high"}`}>{note.text}</p>}
        </form>
      </DialogContent>
    </Dialog>
  );
}
