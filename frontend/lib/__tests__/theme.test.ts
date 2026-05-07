import { runInNewContext } from "node:vm";
import { describe, expect, it } from "vitest";
import { THEME_KEY, themeInitScript } from "../theme";

function run(saved: string | null, systemLight: boolean) {
  const documentElement = { dataset: {} as Record<string, string> };
  runInNewContext(themeInitScript, {
    localStorage: { getItem: (k: string) => (k === THEME_KEY ? saved : null) },
    matchMedia: () => ({ matches: systemLight }),
    document: { documentElement },
  });
  return documentElement.dataset.theme;
}

describe("theme init script", () => {
  it("uses the saved choice first", () => {
    expect(run("light", false)).toBe("light");
    expect(run("dark", true)).toBe("dark");
  });

  it("falls back to the system setting", () => {
    expect(run(null, true)).toBe("light");
    expect(run("garbage", false)).toBe("dark");
  });
});
