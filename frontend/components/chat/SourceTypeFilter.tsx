"use client";

import { Layers } from "lucide-react";
import { cn } from "@/lib/utils";
import { SOURCE_TYPES, type SourceFilter } from "./sourceTypes";

export function SourceTypeFilter({ value, onChange }: { value: SourceFilter; onChange: (v: SourceFilter) => void }) {
  const options = [{ id: "all" as const, label: "All sources", Icon: Layers, tone: "text-accent" }, ...SOURCE_TYPES];
  return (
    <fieldset className="border-t border-line py-2">
      <legend className="px-4 pt-2 pb-1 text-xs text-muted">Search in</legend>
      {options.map(({ id, label, Icon, tone }) => (
        <label
          key={id}
          className={cn(
            "flex h-8 cursor-pointer items-center gap-2 border-l-2 px-4 text-sm transition-colors duration-[120ms]",
            value === id ? "border-accent bg-bg text-text" : "border-transparent text-muted hover:text-text"
          )}
        >
          <input type="radio" name="source-type" value={id} checked={value === id} onChange={() => onChange(id)} className="sr-only" />
          <Icon size={16} strokeWidth={1.75} className={tone} />
          {label}
        </label>
      ))}
    </fieldset>
  );
}
