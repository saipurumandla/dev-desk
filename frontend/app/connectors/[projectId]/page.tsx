"use client";

import { use, useCallback, useEffect, useState } from "react";
import { Archive, Plus } from "lucide-react";
import { AppShell } from "@/components/shell/AppShell";
import { ArchiveDialog } from "@/components/connectors/ArchiveDialog";
import { ConnectorForm } from "@/components/connectors/ConnectorForm";
import { ConnectorTable } from "@/components/connectors/ConnectorTable";
import { SyncOutput } from "@/components/connectors/SyncOutput";
import { fetchConnectors, type ConnectorConfig } from "@/lib/api";

export default function ConnectorsPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = use(params);
  const [connectors, setConnectors] = useState<ConnectorConfig[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [archive, setArchive] = useState(false);
  const [sync, setSync] = useState<{ connector: ConnectorConfig; jobId: string } | null>(null);

  const load = useCallback(() => {
    fetchConnectors(projectId)
      .then((list) => { setConnectors(list); setLoadError(null); })
      .catch((e) => { setConnectors((prev) => prev ?? []); setLoadError(e instanceof Error ? e.message : "could not load"); });
  }, [projectId]);

  useEffect(load, [load]);

  const list = connectors ?? [];
  const failed = list.filter((c) => c.last_run_status === "failed").length;
  const status = connectors === null ? "Loading" : `${list.length} connectors${failed ? ` · ${failed} failed` : ""}`;

  return (
    <AppShell section="connectors" projectId={projectId} status={status}>
      <div className="flex h-full flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto">
          <div className="flex items-end justify-between gap-4 px-6 pb-4 pt-5">
            <div>
              <h1 className="text-xl font-semibold">Connectors</h1>
              <p className="mt-1 text-sm text-muted">Sources that sync into this project on a timer.</p>
            </div>
            <div className="flex gap-2">
              <button type="button" onClick={() => setArchive(true)}
                className="flex h-8 items-center gap-1.5 rounded border border-line px-3 text-sm text-muted hover:text-text">
                <Archive size={14} strokeWidth={1.75} /> Archive
              </button>
              <button type="button" onClick={() => setAdding(true)}
                className="flex h-8 items-center gap-1.5 rounded bg-accent px-3 text-sm font-medium text-accent-text">
                <Plus size={14} strokeWidth={1.75} /> Add connector
              </button>
            </div>
          </div>
          {loadError && <p role="alert" className="px-6 pb-3 text-sm text-sev-high">{loadError}</p>}
          {connectors === null ? (
            <p className="px-6 text-sm text-muted">Loading connectors</p>
          ) : list.length === 0 ? (
            <div className="mx-6 border-t border-line pt-4 text-sm">
              <p>No connectors yet.</p>
              <p className="mt-1 text-muted">Add a GitHub repository or an HTTP log endpoint, new items get indexed on their own.</p>
            </div>
          ) : (
            <ConnectorTable
              projectId={projectId}
              connectors={list}
              onChanged={(c) => setConnectors((prev) => (prev ?? []).map((x) => (x.id === c.id ? c : x)))}
              onDeleted={(id) => setConnectors((prev) => (prev ?? []).filter((x) => x.id !== id))}
              onSync={(connector, jobId) => setSync({ connector, jobId })}
            />
          )}
        </div>
        {sync && (
          <SyncOutput key={sync.jobId} projectId={projectId} connector={sync.connector} jobId={sync.jobId}
            onClose={() => setSync(null)} onFinished={load} />
        )}
      </div>
      <ConnectorForm projectId={projectId} open={adding} onOpenChange={setAdding}
        onCreated={(c) => setConnectors((prev) => [...(prev ?? []), c])} />
      <ArchiveDialog projectId={projectId} connectors={list} open={archive} onOpenChange={setArchive} />
    </AppShell>
  );
}
