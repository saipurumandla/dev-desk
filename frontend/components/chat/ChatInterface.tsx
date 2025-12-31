"use client";

import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { SourcePreview } from "./SourcePreview";
import { RecordTypeTabs, type RecordType } from "./RecordTypeTabs";
import { SourceFilterBar } from "./SourceFilterBar";
import { CitationBadge } from "./CitationBadge";
import { askQuestion, streamRetrieve, type Chunk } from "@/lib/api";

interface Props {
  projectId: string;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
  chunks?: Chunk[];
  streaming?: boolean;
  loading?: boolean;
}

export function ChatInterface({ projectId }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);
  const [selectedChunk, setSelectedChunk] = useState<Chunk | null>(null);
  const [activeTab, setActiveTab] = useState<RecordType>("all");
  const [activeFilters, setActiveFilters] = useState<string[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function patchLast(patch: Partial<Message>) {
    setMessages((prev) => {
      const next = [...prev];
      next[next.length - 1] = { ...next[next.length - 1], ...patch };
      return next;
    });
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q || busy) return;

    setBusy(true);
    setQuery("");

    const userMsg: Message = { id: `u-${Date.now()}`, role: "user", text: q };
    const assistantMsg: Message = {
      id: `a-${Date.now()}`,
      role: "assistant",
      text: "",
      chunks: [],
      loading: true,
      streaming: false,
    };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);

    const sourceType = activeTab === "all" ? undefined : activeTab;

    try {
      const retrieved = await askQuestion(projectId, q, 5, sourceType);
      const visible = activeFilters.length
        ? retrieved.filter((c) => activeFilters.includes(c.source_type ?? "document"))
        : retrieved;
      patchLast({ chunks: visible, loading: false, streaming: true });

      for await (const token of streamRetrieve(projectId, q, 5, sourceType)) {
        setMessages((prev) => {
          const next = [...prev];
          const last = next[next.length - 1];
          next[next.length - 1] = { ...last, text: last.text + token };
          return next;
        });
      }
    } catch {
      patchLast({ text: "Something went wrong. Try again.", loading: false, streaming: false });
    } finally {
      patchLast({ streaming: false });
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  return (
    <div className="flex h-full">
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* filters bar */}
        <div className="border-b border-zinc-800 px-4 py-2 space-y-2 flex-shrink-0">
          <RecordTypeTabs active={activeTab} onChange={setActiveTab} />
          <SourceFilterBar selected={activeFilters as any} onChange={setActiveFilters as any} />
        </div>

        {/* message list */}
        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
          <AnimatePresence initial={false}>
            {messages.length === 0 && (
              <motion.p
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="text-center text-zinc-600 text-sm mt-16"
              >
                Ask anything about your documents.
              </motion.p>
            )}
            {messages.map((msg) =>
              msg.role === "user" ? (
                <motion.div
                  key={msg.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ type: "spring", stiffness: 260, damping: 24 }}
                  className="flex justify-end"
                >
                  <div className="max-w-[75%] px-4 py-2.5 rounded-2xl rounded-tr-sm bg-indigo-500 text-white text-sm leading-relaxed">
                    {msg.text}
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  key={msg.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ type: "spring", stiffness: 260, damping: 24 }}
                  className="flex justify-start"
                >
                  <div className="max-w-[85%] space-y-3">
                    {/* answer bubble */}
                    <div className="px-4 py-3 rounded-2xl rounded-tl-sm bg-zinc-900 border border-zinc-800">
                      {msg.loading ? (
                        <div className="space-y-2 py-1">
                          {[80, 60, 40].map((w) => (
                            <div
                              key={w}
                              className="h-2.5 rounded bg-zinc-800 animate-pulse"
                              style={{ width: `${w}%` }}
                            />
                          ))}
                        </div>
                      ) : (
                        <p className="text-zinc-100 text-sm font-mono leading-relaxed whitespace-pre-wrap">
                          {msg.text}
                          <AnimatePresence>
                            {msg.streaming && (
                              <motion.span
                                key="cursor"
                                animate={{ opacity: [1, 0] }}
                                transition={{ repeat: Infinity, duration: 0.8, ease: [0, 0, 1, 1], times: [0, 0.5] }}
                                exit={{ opacity: 0 }}
                                className="inline-block w-[2px] h-[1em] bg-indigo-400 ml-0.5 align-text-bottom"
                              />
                            )}
                          </AnimatePresence>
                        </p>
                      )}
                    </div>

                    {/* citations */}
                    {!!msg.chunks?.length && (
                      <motion.div
                        initial={{ opacity: 0, y: 4 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.1 }}
                        className="flex flex-wrap gap-2 pl-1"
                      >
                        {msg.chunks.map((c, i) => (
                          <button
                            key={c.id}
                            onClick={() => setSelectedChunk(c)}
                            className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 hover:border-zinc-600 transition-colors"
                          >
                            <CitationBadge
                              sourceType={c.source_type ?? "document"}
                              source={c.source}
                              index={i + 1}
                            />
                            <span className="text-zinc-500 font-mono text-xs">
                              {Math.max(0, Math.round(c.score * 100))}%
                            </span>
                          </button>
                        ))}
                      </motion.div>
                    )}
                  </div>
                </motion.div>
              )
            )}
          </AnimatePresence>
          <div ref={bottomRef} />
        </div>

        {/* input bar */}
        <div className="border-t border-zinc-800 p-4 flex-shrink-0">
          <form onSubmit={handleSubmit} className="flex gap-2">
            <input
              ref={inputRef}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e as any);
                }
              }}
              placeholder="Ask anything about your documents…"
              disabled={busy}
              className="flex-1 px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 text-zinc-50 text-sm placeholder:text-zinc-500 focus:outline-none focus:border-indigo-500 disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={busy || !query.trim()}
              className="px-4 py-2 rounded-lg bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 text-white text-sm font-medium transition-colors"
            >
              {busy ? "…" : "Ask"}
            </button>
          </form>
        </div>
      </div>
      <SourcePreview chunk={selectedChunk} onClose={() => setSelectedChunk(null)} />
    </div>
  );
}

