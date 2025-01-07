"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

type SourceType = "document" | "log" | "ticket" | "note";

const SOURCE_COLORS: Record<SourceType, { border: string; bg: string; text: string }> = {
  document: { border: "border-indigo-500/40", bg: "bg-indigo-500/15", text: "text-indigo-300" },
  log:      { border: "border-amber-500/40",  bg: "bg-amber-500/15",  text: "text-amber-300"  },
  ticket:   { border: "border-rose-500/40",   bg: "bg-rose-500/15",   text: "text-rose-300"   },
  note:     { border: "border-emerald-500/40",bg: "bg-emerald-500/15",text: "text-emerald-300" },
};

interface Props {
  selected: SourceType[];
  onChange: (s: SourceType[]) => void;
}

export function SourceFilterBar({ selected, onChange }: Props) {
  function toggle(type: SourceType) {
    onChange(
      selected.includes(type) ? selected.filter((s) => s !== type) : [...selected, type]
    );
  }

  return (
    <div className="flex gap-1.5 flex-wrap">
      {(Object.keys(SOURCE_COLORS) as SourceType[]).map((type) => {
        const active = selected.includes(type);
        const c = SOURCE_COLORS[type];
        return (
          <motion.button
            key={type}
            whileTap={{ scale: 0.96 }}
            onClick={() => toggle(type)}
            className={cn(
              "px-2.5 py-1 rounded-full text-xs border transition-colors",
              active ? `${c.bg} ${c.border} ${c.text}` : "border-zinc-700 text-zinc-500 hover:border-zinc-600"
            )}
          >
            {type}
          </motion.button>
        );
      })}
    </div>
  );
}
