"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Github, Terminal, Check, Plus, X } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { createConnector, type ConnectorType, type ConnectorConfig } from "@/lib/api";

interface Props {
  projectId: string;
  open: boolean;
  onOpenChange: (v: boolean) => void;
  onCreated: (c: ConnectorConfig) => void;
}

const POLL_OPTIONS = [
  { label: "5 min", value: 5 },
  { label: "15 min", value: 15 },
  { label: "30 min", value: 30 },
  { label: "1 hour", value: 60 },
  { label: "4 hours", value: 240 },
  { label: "24 hours", value: 1440 },
];

interface HeaderPair { key: string; value: string }

export function ConnectorForm({ projectId, open, onOpenChange, onCreated }: Props) {
  const [step, setStep] = useState<1 | 2>(1);
  const [connType, setConnType] = useState<ConnectorType | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // GitHub fields
  const [owner, setOwner] = useState("");
  const [repo, setRepo] = useState("");
  const [state, setState] = useState<"all" | "open" | "closed">("all");
  const [labels, setLabels] = useState("");

  // HTTP Log fields
  const [url, setUrl] = useState("");
  const [method, setMethod] = useState<"GET" | "POST">("GET");
  const [headers, setHeaders] = useState<HeaderPair[]>([]);
  const [cursorField, setCursorField] = useState("");

  // Shared
  const [pollInterval, setPollInterval] = useState(15);
  const [retentionDays, setRetentionDays] = useState<string>("60");

  function reset() {
    setStep(1);
    setConnType(null);
    setError(null);
    setOwner(""); setRepo(""); setState("all"); setLabels("");
    setUrl(""); setMethod("GET"); setHeaders([]); setCursorField("");
    setPollInterval(15); setRetentionDays("60");
  }

  async function handleSubmit() {
    if (!connType) return;
    setError(null);
    setSubmitting(true);
    try {
      let configJson: string;
      if (connType === "github_issues") {
        configJson = JSON.stringify({
          owner, repo, state,
          labels: labels ? labels.split(",").map(s => s.trim()).filter(Boolean) : [],
          since: null,
        });
      } else {
        const headersObj: Record<string, string> = {};
        for (const h of headers) {
          if (h.key) headersObj[h.key] = h.value;
        }
        configJson = JSON.stringify({
          url, method,
          headers: headersObj,
          cursor_field: cursorField || null,
          cursor_value: null,
        });
      }
      const connector = await createConnector(projectId, {
        connector_type: connType,
        config_json: configJson,
        poll_interval: pollInterval,
        retention_days: retentionDays ? parseInt(retentionDays, 10) : null,
      });
      onCreated(connector);
      onOpenChange(false);
      reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create connector");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(v) => { onOpenChange(v); if (!v) reset(); }}>
      <DialogContent className="w-[560px] bg-zinc-900 border-zinc-800 rounded-2xl p-0 overflow-hidden">
        <DialogHeader className="px-6 pt-6 pb-4 border-b border-zinc-800">
          <DialogTitle className="text-zinc-100">
            {step === 1 ? "Add Connector" : `Configure ${connType === "github_issues" ? "GitHub Issues" : "HTTP Log"}`}
          </DialogTitle>
        </DialogHeader>

        <div className="px-6 py-5 min-h-[300px]">
          <AnimatePresence mode="wait">
            {step === 1 ? (
              <motion.div
                key="step1"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.2 }}
              >
                <p className="text-sm text-zinc-400 mb-4">Choose a source type to connect.</p>
                <div className="flex gap-3">
                  {(["github_issues", "http_log"] as ConnectorType[]).map((t) => {
                    const Icon = t === "github_issues" ? Github : Terminal;
                    const label = t === "github_issues" ? "GitHub Issues" : "HTTP Log Endpoint";
                    const desc = t === "github_issues"
                      ? "Sync issues from a GitHub repository"
                      : "Fetch logs from any paginated JSON endpoint";
                    const selected = connType === t;
                    return (
                      <button
                        key={t}
                        onClick={() => setConnType(t)}
                        className={cn(
                          "relative flex-1 bg-zinc-800 rounded-xl border-2 p-5 text-left cursor-pointer transition-all",
                          selected ? "border-indigo-500 bg-indigo-500/8" : "border-zinc-700 hover:border-zinc-600"
                        )}
                      >
                        <AnimatePresence>
                          {selected && (
                            <motion.span
                              initial={{ scale: 0 }}
                              animate={{ scale: 1 }}
                              exit={{ scale: 0 }}
                              className="absolute top-2 right-2 bg-indigo-500 rounded-full p-0.5"
                            >
                              <Check size={10} className="text-white" />
                            </motion.span>
                          )}
                        </AnimatePresence>
                        <Icon size={24} className={selected ? "text-indigo-400 mb-2" : "text-zinc-400 mb-2"} />
                        <p className={cn("font-medium text-sm", selected ? "text-zinc-100" : "text-zinc-300")}>
                          {label}
                        </p>
                        <p className="text-xs text-zinc-500 mt-1">{desc}</p>
                      </button>
                    );
                  })}
                </div>
              </motion.div>
            ) : (
              <motion.div
                key="step2"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                transition={{ duration: 0.2 }}
                className="space-y-4"
              >
                {connType === "github_issues" ? (
                  <>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-xs text-zinc-400 mb-1 block">Owner</label>
                        <Input value={owner} onChange={e => setOwner(e.target.value)}
                          placeholder="e.g. myorg"
                          className="bg-zinc-800 border-zinc-700 text-zinc-100 h-9" />
                      </div>
                      <div>
                        <label className="text-xs text-zinc-400 mb-1 block">Repository</label>
                        <Input value={repo} onChange={e => setRepo(e.target.value)}
                          placeholder="e.g. myrepo"
                          className="bg-zinc-800 border-zinc-700 text-zinc-100 h-9" />
                      </div>
                    </div>
                    <div>
                      <label className="text-xs text-zinc-400 mb-1 block">Issue state</label>
                      <div className="flex gap-2">
                        {(["all", "open", "closed"] as const).map(s => (
                          <button key={s} onClick={() => setState(s)}
                            className={cn(
                              "px-3 py-1 rounded text-xs font-medium border transition-colors",
                              state === s
                                ? "border-indigo-500 bg-indigo-500/15 text-indigo-300"
                                : "border-zinc-700 text-zinc-400 hover:border-zinc-600"
                            )}>{s}</button>
                        ))}
                      </div>
                    </div>
                    <div>
                      <label className="text-xs text-zinc-400 mb-1 block">Labels (optional)</label>
                      <Input value={labels} onChange={e => setLabels(e.target.value)}
                        placeholder="bug,enhancement — comma separated"
                        className="bg-zinc-800 border-zinc-700 text-zinc-100 h-9" />
                    </div>
                  </>
                ) : (
                  <>
                    <div>
                      <label className="text-xs text-zinc-400 mb-1 block">Endpoint URL</label>
                      <Input value={url} onChange={e => setUrl(e.target.value)}
                        placeholder="https://..."
                        className="bg-zinc-800 border-zinc-700 text-zinc-100 h-9" />
                    </div>
                    <div>
                      <label className="text-xs text-zinc-400 mb-1 block">Method</label>
                      <div className="flex gap-2">
                        {(["GET", "POST"] as const).map(m => (
                          <button key={m} onClick={() => setMethod(m)}
                            className={cn(
                              "px-3 py-1 rounded text-xs font-medium border transition-colors",
                              method === m
                                ? "border-indigo-500 bg-indigo-500/15 text-indigo-300"
                                : "border-zinc-700 text-zinc-400 hover:border-zinc-600"
                            )}>{m}</button>
                        ))}
                      </div>
                    </div>
                    <div>
                      <label className="text-xs text-zinc-400 mb-1 block">Headers</label>
                      <div className="space-y-2">
                        {headers.map((h, i) => (
                          <div key={i} className="flex gap-2">
                            <Input value={h.key} onChange={e => setHeaders(prev => prev.map((p, j) => j === i ? { ...p, key: e.target.value } : p))}
                              placeholder="Key" className="bg-zinc-800 border-zinc-700 text-zinc-100 h-8 text-xs" />
                            <Input value={h.value} onChange={e => setHeaders(prev => prev.map((p, j) => j === i ? { ...p, value: e.target.value } : p))}
                              placeholder="Value" className="bg-zinc-800 border-zinc-700 text-zinc-100 h-8 text-xs" />
                            <button onClick={() => setHeaders(prev => prev.filter((_, j) => j !== i))}
                              className="text-zinc-500 hover:text-zinc-300 px-1"><X size={12} /></button>
                          </div>
                        ))}
                        <button onClick={() => setHeaders(prev => [...prev, { key: "", value: "" }])}
                          className="text-xs text-zinc-500 hover:text-zinc-300 flex items-center gap-1">
                          <Plus size={11} /> Add Header
                        </button>
                      </div>
                    </div>
                    <div>
                      <label className="text-xs text-zinc-400 mb-1 block">Cursor field (optional)</label>
                      <Input value={cursorField} onChange={e => setCursorField(e.target.value)}
                        placeholder="timestamp"
                        className="bg-zinc-800 border-zinc-700 text-zinc-100 h-9" />
                      <p className="text-xs text-zinc-600 mt-1">Field name used to paginate — sent as query param on each poll.</p>
                    </div>
                  </>
                )}

                {/* Shared: poll interval + retention */}
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-xs text-zinc-400 mb-1 block">Poll interval</label>
                    <select value={pollInterval} onChange={e => setPollInterval(Number(e.target.value))}
                      className="w-full bg-zinc-800 border border-zinc-700 text-zinc-100 rounded-md h-9 px-2 text-sm">
                      {POLL_OPTIONS.map(o => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs text-zinc-400 mb-1 block">Retention (days)</label>
                    <Input type="number" value={retentionDays} onChange={e => setRetentionDays(e.target.value)}
                      placeholder="60"
                      className="bg-zinc-800 border-zinc-700 text-zinc-100 h-9" />
                    <p className="text-xs text-zinc-600 mt-1">Leave blank to keep forever.</p>
                  </div>
                </div>

                {error && <p className="text-xs text-rose-400">{error}</p>}
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* footer */}
        <div className="px-6 py-4 border-t border-zinc-800 flex items-center justify-between">
          <div className="flex gap-2">
            {step === 2 && (
              <Button variant="ghost" size="sm" className="text-zinc-400 hover:text-zinc-200"
                onClick={() => setStep(1)}>
                Back
              </Button>
            )}
            <Button variant="ghost" size="sm" className="text-zinc-400 hover:text-zinc-200"
              onClick={() => { onOpenChange(false); reset(); }}>
              Cancel
            </Button>
          </div>
          {step === 1 ? (
            <Button size="sm" disabled={!connType}
              className="bg-indigo-600 hover:bg-indigo-500 text-white"
              onClick={() => setStep(2)}>
              Next
            </Button>
          ) : (
            <Button size="sm" disabled={submitting}
              className="bg-indigo-600 hover:bg-indigo-500 text-white"
              onClick={handleSubmit}>
              {submitting ? "Creating…" : "Create Connector"}
            </Button>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
