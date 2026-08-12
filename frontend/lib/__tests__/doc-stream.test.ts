import { afterEach, describe, expect, it, vi } from "vitest";
import { askDocument } from "../api";

function sse(lines: string[], status = 200) {
  const body = new ReadableStream({
    start(c) {
      // split across reads, like a real network
      const text = lines.map((l) => `data: ${l}\n\n`).join("");
      c.enqueue(new TextEncoder().encode(text.slice(0, 20)));
      c.enqueue(new TextEncoder().encode(text.slice(20)));
      c.close();
    },
  });
  return new Response(body, { status });
}

afterEach(() => vi.unstubAllGlobals());

describe("askDocument", () => {
  it("yields the plan, progress and tokens", async () => {
    const fetchMock = vi.fn().mockResolvedValue(sse([
      JSON.stringify({ mode: "parts", parts: 3, pages: 40, tokens: 52000 }),
      JSON.stringify({ progress: "reading part 1 of 3" }),
      JSON.stringify({ token: "Timeouts " }),
      JSON.stringify({ token: "(p. 12)." }),
      "[DONE]",
    ]));
    vi.stubGlobal("fetch", fetchMock);
    const got = [];
    for await (const e of askDocument("p1", "manual.pdf", "why?")) got.push(e);
    expect(got).toEqual([
      { plan: { mode: "parts", parts: 3, pages: 40, tokens: 52000 } },
      { progress: "reading part 1 of 3" },
      { token: "Timeouts " },
      { token: "(p. 12)." },
    ]);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ source: "manual.pdf", question: "why?" });
  });

  it("throws the server error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(sse([JSON.stringify({ error: "answer failed: model not pulled" })])));
    const run = async () => { for await (const _ of askDocument("p1", "m.pdf", "q")) void _; };
    await expect(run()).rejects.toThrow("model not pulled");
  });
});
