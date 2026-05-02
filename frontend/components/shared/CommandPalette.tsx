"use client";

import { useEffect, useState } from "react";
import { Command } from "cmdk";
import { motion, AnimatePresence } from "framer-motion";
import { Search } from "lucide-react";

interface CommandItem {
  id: string;
  label: string;
  group: string;
  onSelect: () => void;
}

interface Props {
  items: CommandItem[];
}

export function CommandPalette({ items }: Props) {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const groups = Array.from(new Set(items.map((i) => i.group)));

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm"
            onClick={() => setOpen(false)}
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: -8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: -8 }}
            transition={{ duration: 0.15 }}
            className="fixed left-1/2 top-[20%] z-50 w-[560px] -translate-x-1/2 rounded-xl border border-zinc-800 bg-zinc-900 shadow-2xl overflow-hidden"
          >
            <Command className="**:[[cmdk-input-wrapper]]:border-b **:[[cmdk-input-wrapper]]:border-zinc-800">
              <div className="flex items-center gap-2 px-4 py-3">
                <Search className="h-4 w-4 text-zinc-500 shrink-0" />
                <Command.Input
                  placeholder="Search commands..."
                  className="flex-1 bg-transparent text-sm text-zinc-100 placeholder:text-zinc-600 focus:outline-none"
                />
              </div>
              <Command.List className="max-h-80 overflow-y-auto p-2">
                <Command.Empty className="py-6 text-center text-sm text-zinc-600">
                  No results found.
                </Command.Empty>
                {groups.map((group) => (
                  <Command.Group
                    key={group}
                    heading={group}
                    className="**:[[cmdk-group-heading]]:px-2 **:[[cmdk-group-heading]]:py-1.5 **:[[cmdk-group-heading]]:text-xs **:[[cmdk-group-heading]]:font-medium **:[[cmdk-group-heading]]:text-zinc-600"
                  >
                    {items
                      .filter((i) => i.group === group)
                      .map((item) => (
                        <Command.Item
                          key={item.id}
                          onSelect={() => { item.onSelect(); setOpen(false); }}
                          className="flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-sm text-zinc-300 aria-selected:bg-zinc-800 aria-selected:text-zinc-100"
                        >
                          {item.label}
                        </Command.Item>
                      ))}
                  </Command.Group>
                ))}
              </Command.List>
            </Command>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
