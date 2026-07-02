"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { Highlighter, prismLanguage, theme } from "./highlight";

export function CodeBlock({ code, language }: { code: string; language?: string }) {
  const [copied, setCopied] = useState(false);
  const lang = prismLanguage(language);

  async function copy() {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="my-3 overflow-hidden rounded border border-line bg-code">
      <div className="flex h-7 items-center justify-between border-b border-line px-3 text-xs text-muted">
        <span className="font-mono">{language || "text"}</span>
        <button type="button" onClick={copy} className="flex items-center gap-1 hover:text-text" aria-label="Copy code">
          {copied ? <Check size={14} strokeWidth={1.75} /> : <Copy size={14} strokeWidth={1.75} />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <Highlighter
        language={lang}
        style={theme}
        customStyle={{ padding: "10px 12px", fontSize: "13px", lineHeight: "20px", background: "transparent" }}
        codeTagProps={{ style: { fontFamily: "var(--font-mono)" } }}
      >
        {code.replace(/\n$/, "")}
      </Highlighter>
    </div>
  );
}
