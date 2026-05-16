"use client";

import { useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";
import { currentTheme, setTheme, type Theme } from "@/lib/theme";

const listeners = new Set<() => void>();

function subscribe(cb: () => void) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

export function ThemeToggle() {
  const theme = useSyncExternalStore<Theme>(subscribe, currentTheme, () => "dark");
  const next: Theme = theme === "dark" ? "light" : "dark";

  return (
    <button
      type="button"
      onClick={() => { setTheme(next); listeners.forEach((l) => l()); }}
      aria-label={`Use ${next} theme`}
      title={`Use ${next} theme`}
      className="flex h-5 items-center gap-1 text-muted transition-colors duration-[120ms] hover:text-text"
    >
      {theme === "dark" ? <Sun size={12} strokeWidth={1.75} /> : <Moon size={12} strokeWidth={1.75} />}
      {theme === "dark" ? "Dark" : "Light"}
    </button>
  );
}
