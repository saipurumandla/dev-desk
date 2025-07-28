"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Loader2, CheckCircle2, XCircle, Clock } from "lucide-react";

type Status = "pending" | "running" | "completed" | "failed";

const CONFIG: Record<Status, { icon: React.ReactNode; label: string; color: string }> = {
  pending:   { icon: <Clock className="h-3 w-3" />,     label: "Pending",   color: "text-zinc-400 border-zinc-700 bg-zinc-800" },
  running:   { icon: <Loader2 className="h-3 w-3 animate-spin" />, label: "Indexing", color: "text-indigo-300 border-indigo-500/30 bg-indigo-500/10" },
  completed: { icon: <CheckCircle2 className="h-3 w-3" />, label: "Indexed", color: "text-emerald-300 border-emerald-500/30 bg-emerald-500/10" },
  failed:    { icon: <XCircle className="h-3 w-3" />,    label: "Failed",    color: "text-rose-300 border-rose-500/30 bg-rose-500/10" },
};

interface Props {
  status: Status;
}

export function IngestionStatusBadge({ status }: Props) {
  const cfg = CONFIG[status];
  return (
    <AnimatePresence mode="wait">
      <motion.span
        key={status}
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.9 }}
        transition={{ duration: 0.15 }}
        className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium ${cfg.color}`}
      >
        {cfg.icon}
        {cfg.label}
      </motion.span>
    </AnimatePresence>
  );
}
