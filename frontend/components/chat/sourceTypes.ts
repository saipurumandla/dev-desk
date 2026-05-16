import { FileText, NotebookPen, ScrollText, Ticket, type LucideIcon } from "lucide-react";

export type SourceFilter = "all" | "document" | "log" | "ticket" | "note";

export const SOURCE_TYPES: { id: Exclude<SourceFilter, "all">; label: string; Icon: LucideIcon; tone: string }[] = [
  { id: "document", label: "Docs", Icon: FileText, tone: "text-hl-blue" },
  { id: "log", label: "Logs", Icon: ScrollText, tone: "text-hl-orange" },
  { id: "ticket", label: "Issues", Icon: Ticket, tone: "text-hl-green" },
  { id: "note", label: "Notes", Icon: NotebookPen, tone: "text-hl-purple" },
];

export function sourceType(id: string | undefined) {
  return SOURCE_TYPES.find((t) => t.id === id) ?? SOURCE_TYPES[0];
}
