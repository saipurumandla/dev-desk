"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { SlidersHorizontal, X } from "lucide-react";
import { cn } from "@/lib/utils";

type SourceType = "document" | "log" | "ticket" | "note";
type Level = "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL";

export interface MetadataFilter {
  source_type?: SourceType;
  service?: string;
  level?: Level;
  time_range?: { start?: string; end?: string };
}

interface Props {
  filter: MetadataFilter;
  onChange: (f: MetadataFilter) => void;
}

const LEVELS: Level[] = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"];
const SOURCE_TYPES: SourceType[] = ["document", "log", "ticket", "note"];

export function FilterBuilder({ filter, onChange }: Props) {
  const [open, setOpen] = useState(false);

  const hasActive =
    filter.source_type || filter.service || filter.level ||
    filter.time_range?.start || filter.time_range?.end;

  function clear() {
    onChange({});
  }

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className={cn(
          "flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs transition-colors",
          hasActive
            ? "border-indigo-500/40 bg-indigo-500/10 text-indigo-300"
            : "border-zinc-700 text-zinc-400 hover:border-zinc-600"
        )}
      >
        <SlidersHorizontal className="h-3 w-3" />
        Filters
        {hasActive && (
          <span
            onClick={(e) => { e.stopPropagation(); clear(); }}
            className="ml-0.5 hover:text-zinc-200"
          >
            <X className="h-3 w-3" />
          </span>
        )}
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: 4 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 4 }}
            transition={{ duration: 0.15 }}
            className="absolute left-0 top-full mt-1 z-20 w-72 rounded-xl border border-zinc-700 bg-zinc-900 p-4 shadow-xl"
          >
            <div className="space-y-4">
              <Field label="Source type">
                <div className="flex flex-wrap gap-1.5">
                  {SOURCE_TYPES.map((t) => (
                    <button
                      key={t}
                      onClick={() =>
                        onChange({ ...filter, source_type: filter.source_type === t ? undefined : t })
                      }
                      className={cn(
                        "px-2 py-0.5 rounded-full text-xs border transition-colors",
                        filter.source_type === t
                          ? "border-indigo-500/40 bg-indigo-500/15 text-indigo-300"
                          : "border-zinc-700 text-zinc-500 hover:border-zinc-600"
                      )}
                    >
                      {t}
                    </button>
                  ))}
                </div>
              </Field>

              <Field label="Level">
                <div className="flex flex-wrap gap-1.5">
                  {LEVELS.map((l) => (
                    <button
                      key={l}
                      onClick={() =>
                        onChange({ ...filter, level: filter.level === l ? undefined : l })
                      }
                      className={cn(
                        "px-2 py-0.5 rounded-full text-xs border transition-colors",
                        filter.level === l
                          ? "border-amber-500/40 bg-amber-500/15 text-amber-300"
                          : "border-zinc-700 text-zinc-500 hover:border-zinc-600"
                      )}
                    >
                      {l}
                    </button>
                  ))}
                </div>
              </Field>

              <Field label="Service">
                <input
                  type="text"
                  value={filter.service ?? ""}
                  placeholder="e.g. auth-service"
                  onChange={(e) =>
                    onChange({ ...filter, service: e.target.value || undefined })
                  }
                  className="w-full rounded-md border border-zinc-700 bg-zinc-800 px-2.5 py-1.5 text-xs text-zinc-100 placeholder:text-zinc-600 focus:border-indigo-500 focus:outline-none"
                />
              </Field>

              <Field label="Time range">
                <div className="flex gap-2">
                  <input
                    type="datetime-local"
                    value={filter.time_range?.start ?? ""}
                    onChange={(e) =>
                      onChange({
                        ...filter,
                        time_range: { ...filter.time_range, start: e.target.value || undefined },
                      })
                    }
                    className="flex-1 rounded-md border border-zinc-700 bg-zinc-800 px-2 py-1.5 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
                  />
                  <input
                    type="datetime-local"
                    value={filter.time_range?.end ?? ""}
                    onChange={(e) =>
                      onChange({
                        ...filter,
                        time_range: { ...filter.time_range, end: e.target.value || undefined },
                      })
                    }
                    className="flex-1 rounded-md border border-zinc-700 bg-zinc-800 px-2 py-1.5 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
                  />
                </div>
              </Field>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <p className="text-xs font-medium text-zinc-500 uppercase tracking-wider">{label}</p>
      {children}
    </div>
  );
}
