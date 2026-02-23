"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Archive } from "lucide-react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { fetchArchiveStats, restoreChunk, type ArchiveStat } from "@/lib/api";

interface Props {
  projectId: string;
  open: boolean;
  onOpenChange: (v: boolean) => void;
}

export function ArchiveDrawer({ projectId, open, onOpenChange }: Props) {
  const [stats, setStats] = useState<ArchiveStat[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [restoreId, setRestoreId] = useState("");
  const [restoreError, setRestoreError] = useState<string | null>(null);
  const [restoreSuccess, setRestoreSuccess] = useState(false);
  const [restoring, setRestoring] = useState(false);

  async function load() {
    if (loaded) return;
    const s = await fetchArchiveStats(projectId);
    setStats(s);
    setLoaded(true);
  }

  async function handleRestore() {
    if (!restoreId.trim()) return;
    setRestoreError(null);
    setRestoreSuccess(false);
    setRestoring(true);
    try {
      await restoreChunk(projectId, restoreId.trim());
      setRestoreSuccess(true);
      setRestoreId("");
    } catch (err) {
      setRestoreError(err instanceof Error ? err.message : "Restore failed");
    } finally {
      setRestoring(false);
    }
  }

  const totalChunks = stats.reduce((s, r) => s + r.count, 0);

  return (
    <Sheet open={open} onOpenChange={(v) => { onOpenChange(v); if (v) load(); }}>
      <SheetContent
        side="right"
        className="w-[480px] bg-zinc-900 border-zinc-800 p-0 flex flex-col"
      >
        <SheetHeader className="px-5 py-4 border-b border-zinc-800">
          <SheetTitle className="flex items-center gap-2 text-zinc-100">
            <span>Archived Chunks</span>
            {totalChunks > 0 && (
              <span className="bg-zinc-800 text-zinc-400 rounded-full px-2 text-xs">
                {totalChunks}
              </span>
            )}
          </SheetTitle>
        </SheetHeader>

        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {!loaded ? (
            <p className="text-zinc-500 text-sm">Loading…</p>
          ) : stats.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 gap-3">
              <p className="text-zinc-500 text-sm">No archived chunks yet</p>
            </div>
          ) : (
            stats.map(s => (
              <div key={s.connector_id} className="bg-zinc-800/50 rounded-lg p-3">
                <p className="text-zinc-300 text-sm font-medium mb-1 truncate">
                  {s.connector_id.slice(0, 12)}…
                </p>
                <p className="text-zinc-500 text-xs font-mono">
                  {s.count} chunks
                  {s.oldest ? ` · oldest ${new Date(s.oldest).toLocaleDateString()}` : ""}
                  {s.newest ? ` · newest ${new Date(s.newest).toLocaleDateString()}` : ""}
                </p>
              </div>
            ))
          )}
        </div>

        <div className="px-5 pb-5">
          <Separator className="mb-4 bg-zinc-800" />
          <p className="text-xs text-zinc-400 mb-2">Restore chunk by ID</p>
          <div className="flex gap-2">
            <Input
              value={restoreId}
              onChange={e => { setRestoreId(e.target.value); setRestoreError(null); setRestoreSuccess(false); }}
              placeholder="chunk ID"
              className="flex-1 bg-zinc-800 border-zinc-700 text-zinc-100 h-9 text-xs font-mono"
            />
            <Button
              size="sm"
              disabled={!restoreId.trim() || restoring}
              className="bg-indigo-600 hover:bg-indigo-500 text-white"
              onClick={handleRestore}
            >
              {restoring ? "…" : "Restore"}
            </Button>
          </div>
          {restoreError && <p className="text-xs text-rose-400 mt-1">{restoreError}</p>}
          {restoreSuccess && <p className="text-xs text-emerald-400 mt-1">Chunk restored to active index</p>}
        </div>
      </SheetContent>
    </Sheet>
  );
}
