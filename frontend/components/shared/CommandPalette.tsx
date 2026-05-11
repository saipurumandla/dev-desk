"use client";

import { useEffect, useState } from "react";
import { Command } from "cmdk";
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
      } else if (e.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const groups = Array.from(new Set(items.map((i) => i.group)));

  if (!open) return null;

  return (
    <>
      <div className="fixed inset-0 z-40 bg-black/40" onClick={() => setOpen(false)} />
      <div
        role="dialog"
        aria-label="Commands"
        className="fixed left-1/2 top-[18%] z-50 w-[560px] -translate-x-1/2 overflow-hidden rounded-md border border-line bg-bg shadow-lg"
      >
        <Command label="Commands" className="text-sm">
          <div className="flex items-center gap-2 border-b border-line px-3">
            <Search size={16} strokeWidth={1.75} className="shrink-0 text-muted" />
            <Command.Input
              autoFocus
              placeholder="Go to a project or page"
              className="h-10 flex-1 bg-transparent text-sm text-text placeholder:text-muted focus:outline-none"
            />
          </div>
          <Command.List className="max-h-80 overflow-y-auto py-1">
            <Command.Empty className="px-3 py-4 text-muted">Nothing matches.</Command.Empty>
            {groups.map((group) => (
              <Command.Group
                key={group}
                heading={group}
                className="**:[[cmdk-group-heading]]:px-3 **:[[cmdk-group-heading]]:pb-1 **:[[cmdk-group-heading]]:pt-2 **:[[cmdk-group-heading]]:text-xs **:[[cmdk-group-heading]]:text-muted"
              >
                {items
                  .filter((i) => i.group === group)
                  .map((item) => (
                    <Command.Item
                      key={item.id}
                      onSelect={() => { item.onSelect(); setOpen(false); }}
                      className="flex h-8 cursor-pointer items-center px-3 text-text aria-selected:bg-panel aria-selected:text-accent"
                    >
                      {item.label}
                    </Command.Item>
                  ))}
              </Command.Group>
            ))}
          </Command.List>
        </Command>
      </div>
    </>
  );
}
