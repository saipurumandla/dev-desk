"use client";

import { useState } from "react";
import { saveReport, type IncidentReport } from "@/lib/api";

interface Props {
  projectId: string;
  report: Pick<IncidentReport, "title" | "start" | "end" | "body"> & { id?: string };
  writing: boolean;
  onBody: (body: string) => void;
  onSaved: (r: IncidentReport) => void;
  onClose: () => void;
}

export function ReportEditor({ projectId, report, writing, onBody, onSaved, onClose }: Props) {
  const [title, setTitle] = useState(report.title);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    setSaving(true);
    setError(null);
    try {
      onSaved(await saveReport(projectId, { ...report, title: title.trim() || "Incident" }, report.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "could not save");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section aria-label="Incident report" className="mx-6 my-4 rounded border border-line bg-panel">
      <div className="flex items-center gap-2 border-b border-line px-3 py-2">
        <input aria-label="Report title" value={title} onChange={(e) => setTitle(e.target.value)}
          className="h-7 flex-1 rounded border border-line bg-bg px-2 text-sm" />
        <button type="button" onClick={onClose} className="h-7 px-2 text-sm text-muted hover:text-text">Close</button>
        <button type="button" onClick={save} disabled={writing || saving || !report.body.trim()}
          className="h-7 rounded bg-accent px-3 text-sm font-medium text-accent-text disabled:opacity-50">
          {report.id ? "Save changes" : "Save report"}
        </button>
      </div>
      <p className="px-3 pt-2 text-xs text-sev-mid">
        {writing ? "The local model is writing a draft from the events above…" : "Draft from the model: check every line against the timeline before saving. [n] is the row number."}
      </p>
      <textarea aria-label="Report text" value={report.body} onChange={(e) => onBody(e.target.value)} readOnly={writing}
        className="block h-72 w-full resize-y bg-transparent px-3 py-2 font-mono text-xs leading-5 text-text focus:outline-none" />
      {error && <p role="alert" className="px-3 pb-2 text-xs text-sev-high">{error}</p>}
    </section>
  );
}
