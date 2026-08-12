"use client";

import { useEffect, useRef, useState } from "react";
import { CornerDownLeft, FileText, LoaderCircle, TriangleAlert, X } from "lucide-react";
import { AppShell } from "@/components/shell/AppShell";
import { askDocument, askQuestion, fetchDocumentParts, streamRetrieve, type Chunk, type DocPlan, type SymbolHit } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Answer } from "./Answer";
import { EvidencePane } from "./EvidencePane";
import { SourceTypeFilter } from "./SourceTypeFilter";
import { SymbolPane } from "./SymbolPane";
import { SymbolSearch } from "./SymbolSearch";
import { sourceType, type SourceFilter } from "./sourceTypes";

interface Turn {
  id: string;
  question: string;
  filter: SourceFilter;
  answer: string;
  sources: Chunk[];
  state: "searching" | "writing" | "done" | "error";
  error?: string;
  // asked about one whole document
  doc?: string;
  plan?: DocPlan;
  progress?: string;
}

export function ChatInterface({ projectId }: { projectId: string }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<SourceFilter>("all");
  const [focus, setFocusState] = useState<{ turn: string; source: number | null } | null>(null);
  const [picked, setPicked] = useState<SymbolHit | null>(null);
  const [doc, setDoc] = useState<string | null>(null);
  // opening a source leaves the symbol view
  const setFocus = (f: { turn: string; source: number | null }) => {
    setPicked(null);
    setFocusState(f);
  };
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const busy = turns.some((t) => t.state === "searching" || t.state === "writing");

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [turns]);

  function patch(id: string, p: Partial<Turn> | ((t: Turn) => Partial<Turn>)) {
    setTurns((prev) => prev.map((t) => (t.id === id ? { ...t, ...(typeof p === "function" ? p(t) : p) } : t)));
  }

  async function ask() {
    const q = query.trim();
    if (!q || busy) return;
    const id = `t-${Date.now()}`;
    const st = filter === "all" ? undefined : filter;
    setQuery("");
    const target = doc;
    setTurns((prev) => [...prev, { id, question: q, filter, answer: "", sources: [], state: "searching", doc: target ?? undefined }]);
    setFocus({ turn: id, source: null });
    try {
      if (target) {
        patch(id, { sources: await fetchDocumentParts(projectId, target), state: "writing" });
        for await (const e of askDocument(projectId, target, q)) {
          if (e.plan) patch(id, { plan: e.plan });
          if (e.progress) patch(id, { progress: e.progress });
          if (e.token) patch(id, (t) => ({ answer: t.answer + e.token, progress: undefined }));
        }
      } else {
        const sources = await askQuestion(projectId, q, 5, st);
        patch(id, { sources, state: "writing" });
        for await (const token of streamRetrieve(projectId, q, 5, st)) {
          patch(id, (t) => ({ answer: t.answer + token }));
        }
      }
      patch(id, { state: "done" });
    } catch (err) {
      patch(id, { state: "error", error: err instanceof Error ? err.message : "Something went wrong" });
    } finally {
      inputRef.current?.focus();
    }
  }

  const shown = turns.find((t) => t.id === focus?.turn) ?? turns[turns.length - 1];

  return (
    <AppShell
      section="chat"
      projectId={projectId}
      left={
        <>
          <SourceTypeFilter value={filter} onChange={setFilter} />
          <SymbolSearch projectId={projectId} onPick={setPicked} />
        </>
      }
      status={shown ? `${shown.sources.length} sources · ${shown.state === "done" ? "answered" : shown.state}` : "Chat"}
      evidence={picked ? <SymbolPane projectId={projectId} hit={picked} onBack={() => setPicked(null)} /> : (
        <EvidencePane
          projectId={projectId}
          sources={shown?.sources ?? []}
          selected={shown && focus?.turn === shown.id ? focus.source : null}
          onSelect={(n) => shown && setFocus({ turn: shown.id, source: n })}
          onAskWhole={(source) => { setDoc(source); inputRef.current?.focus(); }}
        />
      )}
    >
      <div className="flex h-full flex-col">
        <div className="flex-1 overflow-y-auto px-8 py-6">
          {turns.length === 0 ? (
            <div className="max-w-[72ch] pt-10">
              <h1 className="text-xl font-semibold">Ask your project</h1>
              <p className="mt-1 text-sm text-muted">
                Answers come from your docs, issues, logs and code, with a numbered source for each claim.
              </p>
              <p className="mt-6 text-xs text-muted">For example</p>
              <ul className="mt-1 space-y-1 text-sm">
                {["Why did the payment worker restart last night?", "How do we rotate the API keys?", "Which issues mention timeouts?"].map((ex) => (
                  <li key={ex}>
                    <button type="button" onClick={() => setQuery(ex)} className="text-accent hover:underline">{ex}</button>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <ol className="space-y-8">
              {turns.map((t) => (
                <li key={t.id} className={cn("border-l-2 pl-5", shown?.id === t.id ? "border-accent" : "border-line")}>
                  <h2 className="text-base font-semibold">{t.question}</h2>
                  <p className="mt-0.5 text-xs text-muted">
                    {t.doc ? (
                      <>
                        Whole document <span className="font-mono">{t.doc}</span>
                        {t.plan && ` · ${t.plan.pages || 1} page${t.plan.pages === 1 ? "" : "s"}`}
                        {t.plan?.mode === "parts" && ` · read in ${t.plan.parts} parts`}
                      </>
                    ) : (
                      <>
                        {t.filter === "all" ? "All sources" : sourceType(t.filter).label}
                        {t.sources.length > 0 && ` · ${t.sources.length} sources`}
                      </>
                    )}
                  </p>
                  <div className="mt-3">
                    {t.state === "searching" && (
                      <p className="flex items-center gap-2 text-sm text-muted">
                        <LoaderCircle size={16} strokeWidth={1.75} className="motion-safe:animate-spin" /> Searching your sources…
                      </p>
                    )}
                    {t.answer && <Answer text={t.answer} sources={t.sources} onCite={(n) => setFocus({ turn: t.id, source: n })} />}
                    {t.state === "writing" && (t.answer ? <span className="caret" aria-hidden /> : <p className="text-sm text-muted">{t.progress ? `${t.progress[0].toUpperCase()}${t.progress.slice(1)}…` : t.doc ? "Reading the document…" : "Writing the answer…"}</p>)}
                    {t.state === "error" && (
                      <p role="alert" className="mt-2 flex items-start gap-2 whitespace-pre-wrap text-sm text-sev-high">
                        <TriangleAlert size={16} strokeWidth={1.75} className="mt-0.5 shrink-0" /> {t.error}
                      </p>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => { e.preventDefault(); ask(); }}
          className="shrink-0 border-t border-line px-8 py-3"
        >
          {doc && (
            <p className="mb-2 flex items-center gap-1.5 text-xs">
              <FileText size={12} strokeWidth={1.75} className="text-hl-blue" />
              Next question goes to the whole document <span className="font-mono">{doc}</span>
              <button type="button" onClick={() => setDoc(null)} aria-label="Ask all sources again" className="text-muted hover:text-text">
                <X size={12} strokeWidth={1.75} />
              </button>
            </p>
          )}
          <div className="flex max-w-[calc(72ch+1.5rem)] items-end gap-2">
            <label className="flex-1">
              <span className="sr-only">Question</span>
              <textarea
                ref={inputRef}
                rows={1}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(); }
                }}
                placeholder={doc ? `Ask about ${doc}` : "Ask about your docs, issues and logs"}
                className="block max-h-40 min-h-8 w-full resize-none rounded border border-line bg-bg px-2 py-1.5 text-sm text-text placeholder:text-muted focus:border-accent focus:outline-none"
              />
            </label>
            <button
              type="submit"
              disabled={busy || !query.trim()}
              className="flex h-8 items-center gap-1.5 rounded bg-accent px-3 text-sm font-medium text-accent-text disabled:opacity-50"
            >
              Ask <CornerDownLeft size={14} strokeWidth={1.75} />
            </button>
          </div>
          <p className="mt-1 text-xs text-muted">Enter to ask, Shift+Enter for a new line</p>
        </form>
      </div>
    </AppShell>
  );
}
