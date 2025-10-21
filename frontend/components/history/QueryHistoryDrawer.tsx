"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

interface HistoryEntry {
  id: string;
  query: string;
  answer: string;
  source_ids: string[];
  latency_ms: number;
  faithfulness_score: number | null;
  created_at: string;
}

interface Props {
  open: boolean;
  onClose: () => void;
  entries: HistoryEntry[];
}

function HistoryCard({ entry }: { entry: HistoryEntry }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border-l-2 border-zinc-800 pl-3">
      <button
        className="flex w-full items-start justify-between gap-2 text-left"
        onClick={() => setExpanded((v) => !v)}
      >
        <div className="flex-1 min-w-0">
          <p className="truncate text-sm text-zinc-200">{entry.query}</p>
          <p className="mt-0.5 text-xs text-zinc-600">{entry.created_at.slice(0, 16).replace("T", " ")}</p>
        </div>
        <ChevronDown
          className={cn("h-4 w-4 shrink-0 text-zinc-600 transition-transform mt-0.5", expanded && "rotate-180")}
        />
      </button>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ type: "spring", stiffness: 200, damping: 26 }}
            className="overflow-hidden"
          >
            <div className="mt-2 space-y-2 pb-1">
              <p className="font-mono text-xs leading-relaxed text-zinc-400">{entry.answer}</p>
              <div className="flex gap-3 text-xs text-zinc-600">
                <span>{entry.latency_ms}ms</span>
                {entry.faithfulness_score != null && (
                  <span>faithfulness {(entry.faithfulness_score * 100).toFixed(0)}%</span>
                )}
                <span>{entry.source_ids.length} sources</span>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export function QueryHistoryDrawer({ open, onClose, entries }: Props) {
  return (
    <Sheet open={open} onOpenChange={(v) => !v && onClose()}>
      <SheetContent
        side="right"
        className="w-[480px] border-zinc-800 bg-zinc-950 p-0"
      >
        <SheetHeader className="border-b border-zinc-800 px-5 py-4">
          <SheetTitle className="text-zinc-100">Query history</SheetTitle>
        </SheetHeader>

        <div className="h-full overflow-y-auto px-5 py-4">
          {entries.length === 0 ? (
            <p className="text-center text-sm text-zinc-600">No queries yet.</p>
          ) : (
            <div className="space-y-4">
              {entries.map((entry) => (
                <HistoryCard key={entry.id} entry={entry} />
              ))}
            </div>
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}
