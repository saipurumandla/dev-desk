"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export type RecordType = "all" | "document" | "log" | "ticket" | "note";

const TABS: { id: RecordType; label: string }[] = [
  { id: "all", label: "All" },
  { id: "document", label: "Docs" },
  { id: "log", label: "Logs" },
  { id: "ticket", label: "Tickets" },
  { id: "note", label: "Notes" },
];

interface Props {
  active: RecordType;
  onChange: (t: RecordType) => void;
}

export function RecordTypeTabs({ active, onChange }: Props) {
  return (
    <div className="flex gap-1 relative">
      {TABS.map((tab) => (
        <button
          key={tab.id}
          onClick={() => onChange(tab.id)}
          className={cn(
            "relative px-3 py-1.5 text-xs rounded-md transition-colors",
            active === tab.id ? "text-zinc-50" : "text-zinc-500 hover:text-zinc-300"
          )}
        >
          {active === tab.id && (
            <motion.div
              layoutId="tab-indicator"
              className="absolute inset-0 bg-zinc-800 rounded-md"
              transition={{ type: "spring", stiffness: 400, damping: 30 }}
            />
          )}
          <span className="relative z-10">{tab.label}</span>
        </button>
      ))}
    </div>
  );
}
