"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { PrismLight as Highlighter } from "react-syntax-highlighter";
import bash from "react-syntax-highlighter/dist/esm/languages/prism/bash";
import go from "react-syntax-highlighter/dist/esm/languages/prism/go";
import json from "react-syntax-highlighter/dist/esm/languages/prism/json";
import python from "react-syntax-highlighter/dist/esm/languages/prism/python";
import sql from "react-syntax-highlighter/dist/esm/languages/prism/sql";
import tsx from "react-syntax-highlighter/dist/esm/languages/prism/tsx";
import typescript from "react-syntax-highlighter/dist/esm/languages/prism/typescript";
import yaml from "react-syntax-highlighter/dist/esm/languages/prism/yaml";

const LANGS = { bash, sh: bash, shell: bash, go, json, python, py: python, sql, tsx, typescript, ts: typescript, js: typescript, javascript: typescript, yaml, yml: yaml };
for (const [name, lang] of Object.entries(LANGS)) Highlighter.registerLanguage(name, lang);

// colours from css tokens, so both themes work
const v = (name: string) => ({ color: `var(--code-${name})` });
const theme = {
  'code[class*="language-"]': { fontFamily: "var(--font-mono)" },
  'pre[class*="language-"]': { margin: 0, background: "transparent" },
  comment: v("comment"), prolog: v("comment"),
  keyword: v("keyword"), builtin: v("keyword"), important: v("keyword"), "class-name": v("fn"),
  string: v("string"), char: v("string"), "attr-value": v("string"), regex: v("string"),
  number: v("number"), boolean: v("number"), constant: v("number"),
  function: v("fn"), "attr-name": v("fn"), property: v("fn"),
  punctuation: { color: "var(--muted)" }, operator: { color: "var(--muted)" },
};

export function CodeBlock({ code, language }: { code: string; language?: string }) {
  const [copied, setCopied] = useState(false);
  const lang = language && language in LANGS ? language : undefined;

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
