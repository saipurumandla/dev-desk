"use client";

import { useEffect, useState } from "react";
import { GitCommitHorizontal } from "lucide-react";
import { fetchRelated, type Chunk, type LinkedCommit } from "@/lib/api";
import { cn } from "@/lib/utils";
import { CodeView } from "./CodeView";

// issue chunks start each issue with "#12 Title"
export function issueNumbers(text: string): number[] {
  return [...new Set([...text.matchAll(/^#(\d+)\s/gm)].map((m) => Number(m[1])))];
}

export function RelatedChanges({ projectId, issueText }: { projectId: string; issueText: string }) {
  const [found, setFound] = useState<{ issue: number; commits: LinkedCommit[] }[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);

  useEffect(() => {
    const numbers = issueNumbers(issueText).slice(0, 10);
    Promise.all(numbers.map((n) => fetchRelated(projectId, n).then((commits) => ({ issue: n, commits })).catch(() => ({ issue: n, commits: [] }))))
      .then((all) => setFound(all.filter((x) => x.commits.length > 0)));
  }, [projectId, issueText]);

  if (!found?.length) return null;
  return (
    <section aria-label="Related changes" className="border-t border-line px-4 py-2 text-xs">
      <h3 className="mb-1 text-muted">Related changes</h3>
      {found.map(({ issue, commits }) =>
        commits.map((c) => (
          <div key={`${issue}-${c.sha}`} className="mb-2">
            <p className="flex items-start gap-1.5">
              <GitCommitHorizontal size={14} strokeWidth={1.75} className="mt-px shrink-0 text-hl-blue" />
              <span>
                <span className="font-mono text-hl-blue">{c.sha.slice(0, 7)}</span>{" "}
                <span className={c.kind === "fixes" ? "text-ok" : "text-muted"}>{c.kind} #{issue}</span>{" "}
                {c.subject}
              </span>
            </p>
            {c.files.map((f) => (
              <div key={f.path} className="ml-5 mt-1">
                <p className="font-mono text-muted">{f.path}</p>
                <div className="flex flex-wrap gap-x-2">
                  {f.symbols.map((s) => {
                    const id = `${c.sha}:${f.path}:${s.symbol}`;
                    return (
                      <button key={id} type="button" aria-expanded={open === id} onClick={() => setOpen(open === id ? null : id)}
                        className={cn("font-mono text-hl-yellow hover:underline", open === id && "underline")}>
                        {s.symbol}
                      </button>
                    );
                  })}
                </div>
                {f.symbols.map((s) => {
                  const id = `${c.sha}:${f.path}:${s.symbol}`;
                  if (open !== id) return null;
                  const chunk: Chunk = {
                    id, text: "", source: `${c.repo}/${f.path}`, chunk_idx: 0, score: 0, page: null, source_type: "code",
                    path: f.path, start_line: s.start_line, end_line: s.end_line, language: f.language, connector_id: f.connector_id,
                  };
                  return <div key={id} className="mt-1 border border-line"><CodeView projectId={projectId} chunk={chunk} /></div>;
                })}
              </div>
            ))}
          </div>
        ))
      )}
    </section>
  );
}
