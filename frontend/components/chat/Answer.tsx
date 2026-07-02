"use client";

import { createContext, useContext } from "react";
import Markdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Chunk } from "@/lib/api";
import { CodeBlock } from "./CodeBlock";

interface Props {
  text: string;
  sources: Chunk[];
  onCite: (index: number) => void;
}

// [2] or [1][3] in the answer become links we can catch below
export function linkCitations(text: string, count: number): string {
  return text.replace(/\[(\d{1,2})\](?!\()/g, (all, n) => (Number(n) >= 1 && Number(n) <= count ? `[${n}](#cite-${n})` : all));
}

// `app/worker.py:12` opens the code source with that line
export function findCodeSource(text: string, sources: Chunk[]): number {
  const m = /^([\w.\/-]+\.\w+)(?::(\d+)(?:-\d+)?)?$/.exec(text.trim());
  if (!m) return 0;
  const [, path, line] = m;
  let pathOnly = 0;
  for (const [i, c] of sources.entries()) {
    if (c.source_type !== "code" || !(c.path === path || c.source.endsWith(`/${path}`))) continue;
    if (!line) return i + 1;
    if (c.start_line != null && c.end_line != null && +line >= c.start_line && +line <= c.end_line) return i + 1;
    pathOnly ||= i + 1;
  }
  return pathOnly;
}

const CiteContext = createContext<Pick<Props, "sources" | "onCite">>({ sources: [], onCite: () => {} });

// built once, else citation buttons remount mid click
const components: Components = {
  a: function Cite({ href, children }) {
    const { sources, onCite } = useContext(CiteContext);
    const n = href?.startsWith("#cite-") ? Number(href.slice(6)) : 0;
    if (n) {
      const src = sources[n - 1];
      return (
        <button
          type="button"
          onClick={() => onCite(n)}
          title={src ? `${src.source}${src.page != null ? `, page ${src.page}` : ""}` : undefined}
          className="mx-0.5 inline-flex h-4 min-w-4 -translate-y-px items-center justify-center rounded-sm border border-accent/40 px-1 align-baseline font-mono text-[11px] leading-none text-accent hover:bg-accent hover:text-accent-text"
        >
          {children}
        </button>
      );
    }
    return <a href={href} target="_blank" rel="noreferrer" className="text-accent underline underline-offset-2">{children}</a>;
  },
  code: function Code({ className, children }) {
    const { sources, onCite } = useContext(CiteContext);
    const lang = /language-(\w+)/.exec(className ?? "")?.[1];
    const body = String(children);
    if (lang || body.includes("\n")) return <CodeBlock code={body} language={lang} />;
    const n = findCodeSource(body, sources);
    if (n) {
      return (
        <button type="button" onClick={() => onCite(n)} title={`Open source ${n}`}
          className="rounded-sm bg-panel px-1 py-px font-mono text-[13px] text-hl-yellow underline decoration-dotted underline-offset-2 hover:decoration-solid">
          {children}
        </button>
      );
    }
    return <code className="rounded-sm bg-panel px-1 py-px font-mono text-[13px] text-hl-green">{children}</code>;
  },
  pre: ({ children }) => <>{children}</>,
  h1: ({ children }) => <h3 className="mt-4 mb-1 text-base font-semibold text-hl-blue">{children}</h3>,
  h2: ({ children }) => <h3 className="mt-4 mb-1 text-base font-semibold text-hl-blue">{children}</h3>,
  h3: ({ children }) => <h4 className="mt-3 mb-1 text-sm font-semibold text-hl-blue">{children}</h4>,
  strong: ({ children }) => <strong className="font-semibold text-hl-orange">{children}</strong>,
  p: ({ children }) => <p className="my-2">{children}</p>,
  ul: ({ children }) => <ul className="my-2 list-disc space-y-1 pl-5 marker:text-hl-purple">{children}</ul>,
  ol: ({ children }) => <ol className="my-2 list-decimal space-y-1 pl-5 marker:text-hl-purple">{children}</ol>,
  table: ({ children }) => <table className="my-3 w-full border-collapse text-sm">{children}</table>,
  th: ({ children }) => <th className="border-b border-line py-1 pr-4 text-left text-xs font-medium text-muted">{children}</th>,
  td: ({ children }) => <td className="border-b border-line py-1 pr-4">{children}</td>,
  blockquote: ({ children }) => <blockquote className="my-2 border-l-2 border-line pl-3 text-muted">{children}</blockquote>,
};

export function Answer({ text, sources, onCite }: Props) {
  return (
    <CiteContext.Provider value={{ sources, onCite }}>
      <div className="answer">
        <Markdown remarkPlugins={[remarkGfm]} components={components}>
          {linkCitations(text, sources.length)}
        </Markdown>
      </div>
    </CiteContext.Provider>
  );
}
