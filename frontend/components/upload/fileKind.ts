import { FileText, NotebookPen, ScrollText, Ticket, type LucideIcon } from "lucide-react";

// guess from the name only, the server decides for .json
export function fileKind(name: string): { label: string; Icon: LucideIcon; tone: string } {
  const ext = name.toLowerCase().split(".").pop();
  if (ext === "log") return { label: "Log", Icon: ScrollText, tone: "text-hl-orange" };
  if (ext === "json") return { label: "Issues", Icon: Ticket, tone: "text-hl-green" };
  if (ext === "md") return { label: "Note", Icon: NotebookPen, tone: "text-hl-purple" };
  return { label: "Doc", Icon: FileText, tone: "text-hl-blue" };
}
