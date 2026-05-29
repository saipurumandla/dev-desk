import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// lint checks class names, this checks the css
const css = readFileSync(join(__dirname, "../../app/globals.css"), "utf8");

function block(selector: string): Record<string, string> {
  const start = css.indexOf(selector);
  const body = css.slice(css.indexOf("{", start) + 1, css.indexOf("}", start));
  return Object.fromEntries([...body.matchAll(/--([\w-]+):\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]));
}

function hue(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
  if (d === 0) return 0;
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return (h * 60 + 360) % 360;
}

describe("design guard", () => {
  it("has no gradients, blur or glow", () => {
    expect(css).not.toMatch(/gradient\(|backdrop-filter|blur\(|drop-shadow\(/);
  });

  it.each(["[data-theme='dark']", "[data-theme='light']"])("%s ui colours are not purple", (sel) => {
    const t = block(sel);
    for (const name of ["bg", "panel", "chrome", "line", "text", "muted", "accent"]) {
      const h = hue(t[name]);
      expect([name, h >= 250 && h <= 320]).toEqual([name, false]);
    }
  });

  it("both themes define the same tokens", () => {
    expect(Object.keys(block("[data-theme='light']")).sort()).toEqual(Object.keys(block("[data-theme='dark']")).sort());
  });
});
