"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import { PlugIcon, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { AppShell } from "@/components/shell/AppShell";
import { ConnectorCard } from "@/components/connectors/ConnectorCard";
import { ConnectorForm } from "@/components/connectors/ConnectorForm";
import { SyncProgressPanel } from "@/components/connectors/SyncProgressPanel";
import { fetchConnectors, type ConnectorConfig } from "@/lib/api";

export default function ConnectorsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [connectors, setConnectors] = useState<ConnectorConfig[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [syncState, setSyncState] = useState<{ connector: ConnectorConfig; jobId: string } | null>(null);

  useEffect(() => {
    fetchConnectors(projectId)
      .then(setConnectors)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [projectId]);

  function handleCreated(c: ConnectorConfig) {
    setConnectors(prev => [...prev, c]);
  }

  function handleDeleted(id: string) {
    setConnectors(prev => prev.filter(c => c.id !== id));
  }

  function handleSync(connector: ConnectorConfig, jobId: string) {
    setSyncState({ connector, jobId });
  }

  return (
    <AppShell section="connectors" projectId={projectId}>
      <div className="flex items-center justify-between px-6 pt-5">
        <h1 className="text-xl font-semibold">Connectors</h1>
        <button
          type="button"
          onClick={() => setShowForm(true)}
          className="flex h-8 items-center gap-1.5 rounded bg-accent px-3 text-sm font-medium text-accent-text"
        >
          <Plus size={16} strokeWidth={1.75} /> Add connector
        </button>
      </div>

      {/* content */}
      <main className="px-6 py-6">
        {loading ? (
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            {[1, 2].map(i => (
              <div key={i} className="h-40 bg-zinc-900 rounded-xl border border-zinc-800 animate-pulse" />
            ))}
          </div>
        ) : connectors.length === 0 ? (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col items-center justify-center py-24 gap-4"
          >
            <PlugIcon size={48} className="text-zinc-600" />
            <div className="text-center">
              <p className="text-zinc-300 font-medium">No connectors yet</p>
              <p className="text-zinc-500 text-sm mt-1">
                Add a GitHub Issues or HTTP log source to start live syncing.
              </p>
            </div>
            <Button
              size="sm"
              className="bg-indigo-600 hover:bg-indigo-500 text-white mt-2"
              onClick={() => setShowForm(true)}
            >
              Add Connector
            </Button>
          </motion.div>
        ) : (
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            {connectors.map(c => (
              <ConnectorCard
                key={c.id}
                connector={c}
                projectId={projectId}
                onEdit={() => {}}
                onSync={handleSync}
                onDeleted={handleDeleted}
              />
            ))}
          </div>
        )}
      </main>

      <ConnectorForm
        projectId={projectId}
        open={showForm}
        onOpenChange={setShowForm}
        onCreated={handleCreated}
      />

      {syncState && (
        <SyncProgressPanel
          key={syncState.jobId}
          projectId={projectId}
          connector={syncState.connector}
          jobId={syncState.jobId}
          open={true}
          onOpenChange={(v) => { if (!v) setSyncState(null); }}
        />
      )}
    </AppShell>
  );
}
