"use client";

import { FileText, Terminal, Tag, StickyNote } from "lucide-react";
import { cn } from "@/lib/utils";

type SourceType = "document" | "log" | "ticket" | "note";

const TYPE_CONFIG: Record<SourceType, { icon: React.ElementType; border: string; text: string }> = {
  document: { icon: FileText,   border: "border-l-indigo-500", text: "text-indigo-400" },
  log:      { icon: Terminal,   border: "border-l-amber-500",  text: "text-amber-400"  },
  ticket:   { icon: Tag,        border: "border-l-rose-500",   text: "text-rose-400"   },
  note:     { icon: StickyNote, border: "border-l-emerald-500",text: "text-emerald-400" },
};

interface Props {
  sourceType: string;
  source: string;
  index: number;
}

export function CitationBadge({ sourceType, source, index }: Props) {
  const type = (sourceType as SourceType) in TYPE_CONFIG ? (sourceType as SourceType) : "document";
  const { icon: Icon, border, text } = TYPE_CONFIG[type];

  return (
    <div className={cn("flex items-center gap-2 border-l-2 pl-2", border)}>
      <Icon size={11} className={cn("shrink-0", text)} />
      <span className="text-zinc-400 text-xs truncate">{source}</span>
      <span className={cn("text-xs font-mono shrink-0", text)}>[{index}]</span>
    </div>
  );
}
