"use client";

import { useState } from "react";
import { AnswerPanel } from "./AnswerPanel";
import { CitationList } from "./CitationList";
import { SourcePreview } from "./SourcePreview";
import { RecordTypeTabs, type RecordType } from "./RecordTypeTabs";
import { SourceFilterBar } from "./SourceFilterBar";
import { askQuestion, type Chunk } from "@/lib/api";

interface Props {
  projectId: string;
}

export function ChatInterface({ projectId }: Props) {
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState("");
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedChunk, setSelectedChunk] = useState<Chunk | null>(null);
  const [activeTab, setActiveTab] = useState<RecordType>("all");
  const [activeFilters, setActiveFilters] = useState<string[]>([]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q || loading) return;

    setLoading(true);
    setAnswer("");
    setChunks([]);
    setSelectedChunk(null);

    const sourceType = activeTab === "all" ? undefined : activeTab;

    try {
      const res = await askQuestion(projectId, q, 5, sourceType);
      setAnswer(res.answer);
      setChunks(res.chunks);
    } catch {
      setAnswer("Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  const visibleChunks = activeFilters.length
    ? chunks.filter((c) => activeFilters.includes(c.source_type ?? "document"))
    : chunks;

  return (
    <div className="flex h-full">
      <div className="flex-1 flex flex-col overflow-hidden">
        <div className="border-b border-zinc-800 px-4 py-2 space-y-2">
          <RecordTypeTabs active={activeTab} onChange={setActiveTab} />
          <SourceFilterBar
            selected={activeFilters as any}
            onChange={setActiveFilters as any}
          />
        </div>
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          <AnswerPanel answer={answer} loading={loading} />
          <CitationList
            citations={visibleChunks.map((c) => ({ id: c.id, source: c.source, text: c.text, score: c.score }))}
            onSelect={(cit) => setSelectedChunk(chunks.find((c) => c.id === cit.id) ?? null)}
          />
        </div>
        <div className="border-t border-zinc-800 p-4">
          <form onSubmit={handleSubmit} className="flex gap-2">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask anything about your documents…"
              disabled={loading}
              className="flex-1 px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 text-zinc-50 text-sm placeholder:text-zinc-500 focus:outline-none focus:border-indigo-500 disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="px-4 py-2 rounded-lg bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 text-white text-sm font-medium transition-colors"
            >
              Ask
            </button>
          </form>
        </div>
      </div>
      <SourcePreview chunk={selectedChunk} onClose={() => setSelectedChunk(null)} />
    </div>
  );
}
