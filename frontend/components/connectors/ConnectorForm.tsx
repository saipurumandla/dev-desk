"use client";

import { useState, type ReactNode } from "react";
import { Plus, X } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { createConnector, type ConnectorConfig, type ConnectorType } from "@/lib/api";
import { CONNECTOR_TYPES } from "./connectorInfo";
import { buildConfig, EMPTY_FIELDS, type ConnectorFields } from "./connectorConfig";

interface Props {
  projectId: string;
  open: boolean;
  onOpenChange: (v: boolean) => void;
  onCreated: (c: ConnectorConfig) => void;
}

const POLL = [5, 15, 30, 60, 240, 1440];
const POLL_LABEL: Record<number, string> = { 5: "5 min", 15: "15 min", 30: "30 min", 60: "1 hour", 240: "4 hours", 1440: "1 day" };
const SELECT = "h-8 w-full rounded border border-line bg-bg px-2 text-sm text-text";

function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

function Choice<T extends string>({ options, value, onChange, name }: { options: { value: T; label: ReactNode }[]; value: T; onChange: (v: T) => void; name: string }) {
  return (
    <div role="radiogroup" aria-label={name} className="flex">
      {options.map((o, i) => (
        <button key={o.value} type="button" role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)}
          className={cn(
            "flex h-8 items-center gap-1.5 border border-line px-3 text-sm",
            i > 0 && "-ml-px", i === 0 && "rounded-l", i === options.length - 1 && "rounded-r",
            value === o.value ? "relative z-10 border-accent bg-panel text-text" : "text-muted hover:text-text"
          )}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function ConnectorForm({ projectId, open, onOpenChange, onCreated }: Props) {
  const [type, setType] = useState<ConnectorType>("github_issues");
  const [f, setF] = useState<ConnectorFields>(EMPTY_FIELDS);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const set = (patch: Partial<ConnectorFields>) => {
    setF((prev) => ({ ...prev, ...patch }));
    setError(null);
  };

  function close() {
    onOpenChange(false);
    setF(EMPTY_FIELDS);
    setError(null);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const built = buildConfig(type, f);
    if ("error" in built) return setError(built.error);
    setSaving(true);
    setError(null);
    try {
      onCreated(await createConnector(projectId, { connector_type: type, ...built }));
      close();
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not add the connector");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(v) => (v ? onOpenChange(true) : close())}>
      <DialogContent className="w-[520px]">
        <form onSubmit={submit}>
          <div className="border-b border-line px-5 py-3">
            <DialogTitle>Add connector</DialogTitle>
            <DialogDescription className="text-xs">Pulls new items on a timer and indexes them into this project.</DialogDescription>
          </div>
          <div className="space-y-4 px-5 py-4">
            <Choice name="Source" value={type} onChange={setType}
              options={(Object.keys(CONNECTOR_TYPES) as ConnectorType[]).map((t) => {
                const c = CONNECTOR_TYPES[t];
                return { value: t, label: <><c.Icon size={14} strokeWidth={1.75} className={c.tone} /> {c.label}</> };
              })} />
            {type === "git_repo" ? (
              <>
                <Field label="Repository" hint="https url or a path on the server. Only text files are read, nothing in the repo is run.">
                  <Input value={f.repoUrl} onChange={(e) => set({ repoUrl: e.target.value })} placeholder="https://github.com/acme/billing-service.git" />
                </Field>
                <Field label="Branch" hint="Empty means the default branch.">
                  <Input value={f.branch} onChange={(e) => set({ branch: e.target.value })} placeholder="main" />
                </Field>
              </>
            ) : type === "github_issues" ? (
              <>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Owner"><Input value={f.owner} onChange={(e) => set({ owner: e.target.value })} placeholder="acme" /></Field>
                  <Field label="Repository"><Input value={f.repo} onChange={(e) => set({ repo: e.target.value })} placeholder="billing-service" /></Field>
                </div>
                <Field label="Issues">
                  <Choice name="Issue state" value={f.state} onChange={(state) => set({ state })}
                    options={[{ value: "all", label: "All" }, { value: "open", label: "Open" }, { value: "closed", label: "Closed" }]} />
                </Field>
                <Field label="Labels" hint="Comma separated. Empty means every label.">
                  <Input value={f.labels} onChange={(e) => set({ labels: e.target.value })} placeholder="bug, incident" />
                </Field>
              </>
            ) : (
              <>
                <div className="flex gap-3">
                  <div className="w-28 shrink-0">
                    <Field label="Method">
                      <select className={SELECT} value={f.method} onChange={(e) => set({ method: e.target.value as "GET" | "POST" })}>
                        <option>GET</option><option>POST</option>
                      </select>
                    </Field>
                  </div>
                  <div className="flex-1"><Field label="URL"><Input value={f.url} onChange={(e) => set({ url: e.target.value })} placeholder="https://logs.example.com/api/events" /></Field></div>
                </div>
                <div>
                  <span className="mb-1 block text-xs text-muted">Headers</span>
                  {f.headers.map((h, i) => (
                    <div key={i} className="mb-2 flex gap-2">
                      <Input aria-label="Header name" value={h.key} placeholder="Authorization"
                        onChange={(e) => set({ headers: f.headers.map((p, j) => (j === i ? { ...p, key: e.target.value } : p)) })} />
                      <Input aria-label="Header value" value={h.value} placeholder="Bearer ..."
                        onChange={(e) => set({ headers: f.headers.map((p, j) => (j === i ? { ...p, value: e.target.value } : p)) })} />
                      <button type="button" aria-label="Remove header" className="px-1 text-muted hover:text-text"
                        onClick={() => set({ headers: f.headers.filter((_, j) => j !== i) })}><X size={14} strokeWidth={1.75} /></button>
                    </div>
                  ))}
                  <button type="button" className="flex items-center gap-1 text-xs text-accent hover:underline"
                    onClick={() => set({ headers: [...f.headers, { key: "", value: "" }] })}>
                    <Plus size={12} strokeWidth={1.75} /> Add header
                  </button>
                </div>
                <Field label="Cursor field" hint="Field used to fetch only newer entries, sent as a query parameter.">
                  <Input value={f.cursorField} onChange={(e) => set({ cursorField: e.target.value })} placeholder="timestamp" />
                </Field>
              </>
            )}
            <div className="grid grid-cols-2 gap-3">
              <Field label="Check every">
                <select className={SELECT} value={f.pollInterval} onChange={(e) => set({ pollInterval: Number(e.target.value) })}>
                  {POLL.map((m) => <option key={m} value={m}>{POLL_LABEL[m]}</option>)}
                </select>
              </Field>
              {type === "git_repo" ? (
                <p className="self-end pb-1 text-xs text-muted">Code stays searchable while it is in the repo.</p>
              ) : (
                <Field label="Keep for (days)" hint="Empty keeps items forever.">
                  <Input type="number" min={1} value={f.retentionDays} onChange={(e) => set({ retentionDays: e.target.value })} placeholder="60" />
                </Field>
              )}
            </div>
            {error && <p role="alert" className="text-sm text-sev-high">{error}</p>}
          </div>
          <div className="flex justify-end gap-2 border-t border-line px-5 py-3">
            <button type="button" onClick={close} className="h-8 rounded px-3 text-sm text-muted hover:text-text">Cancel</button>
            <button type="submit" disabled={saving} className="h-8 rounded bg-accent px-3 text-sm font-medium text-accent-text disabled:opacity-60">
              {saving ? "Adding" : "Add connector"}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
