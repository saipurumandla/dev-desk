"use client";

import { useEffect, useState } from "react";
import { fetchCodeLines, type Chunk, type CodeLines } from "@/lib/api";
import { Highlighter, prismLanguage, theme } from "./highlight";

// chunk lines plus context, numbered like the file
export function CodeView({ projectId, chunk, tall = false }: { projectId: string; chunk: Chunk; tall?: boolean }) {
  const [file, setFile] = useState<CodeLines | null>(null);

  useEffect(() => {
    if (!chunk.connector_id || !chunk.path || chunk.start_line == null) return;
    fetchCodeLines(projectId, chunk).then(setFile).catch(() => setFile(null));
  }, [projectId, chunk]);

  const first = file?.first_line ?? chunk.start_line ?? 1;
  const code = file ? file.lines.join("\n") : chunk.text;
  const from = chunk.start_line ?? first;
  const to = chunk.end_line ?? first;

  return (
    <div className={tall ? "bg-code text-xs" : "max-h-96 overflow-auto bg-code text-xs"} data-testid="code-view">
      {chunk.path && (
        <div className="sticky top-0 border-b border-line bg-code px-3 py-1 font-mono text-muted">
          {chunk.path}:{from}{to !== from ? `-${to}` : ""}
          {chunk.commit && <span className="ml-2">@ {chunk.commit.slice(0, 7)}</span>}
        </div>
      )}
      <Highlighter
        language={prismLanguage(chunk.language)}
        style={theme}
        showLineNumbers
        startingLineNumber={first}
        wrapLines
        lineNumberStyle={{ minWidth: "3em", paddingRight: "1em", color: "var(--muted)", textAlign: "right" }}
        lineProps={(n: number) => ({
          style: { display: "block", background: n >= from && n <= to ? "var(--panel)" : undefined, opacity: n >= from && n <= to ? 1 : 0.6 },
          "data-line": n,
        })}
        customStyle={{ margin: 0, padding: "6px 0", fontSize: "12px", lineHeight: "18px", background: "transparent" }}
        codeTagProps={{ style: { fontFamily: "var(--font-mono)" } }}
      >
        {code}
      </Highlighter>
    </div>
  );
}
