// @vitest-environment jsdom
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Chunk } from "@/lib/api";

const api = vi.hoisted(() => ({ fetchCodeLines: vi.fn() }));
vi.mock("@/lib/api", () => api);

import { CodeView } from "../CodeView";

afterEach(cleanup);

const chunk: Chunk = {
  id: "c", text: "def process():\n    pass", source: "billing/app/worker.py", chunk_idx: 1, score: 0.5, page: null,
  source_type: "code", path: "app/worker.py", start_line: 9, end_line: 10, commit: "c48bb376aa", language: "python", connector_id: "g1",
};

describe("CodeView", () => {
  it("numbers lines like the file and marks the cited ones", async () => {
    api.fetchCodeLines.mockResolvedValue({ path: "app/worker.py", first_line: 7, lines: ["", "", "def process():", "    pass", ""], start_line: 9, end_line: 10 });
    const { container } = render(<CodeView projectId="p1" chunk={chunk} />);
    expect(screen.getByText(/app\/worker\.py:9-10/)).toBeTruthy();
    expect(screen.getByText(/@ c48bb37/)).toBeTruthy();
    await waitFor(() => expect(container.querySelector('[data-line="7"]')).toBeTruthy());
    expect(api.fetchCodeLines).toHaveBeenCalledWith("p1", chunk);
    const marked = (n: number) => (container.querySelector(`[data-line="${n}"]`) as HTMLElement).style.opacity;
    expect([marked(8), marked(9), marked(10), marked(11)]).toEqual(["0.6", "1", "1", "0.6"]);
  });

  it("shows the chunk itself when the file can not be loaded", async () => {
    api.fetchCodeLines.mockRejectedValue(new Error("gone"));
    const { container } = render(<CodeView projectId="p1" chunk={chunk} />);
    await waitFor(() => expect(container.querySelector('[data-line="9"]')).toBeTruthy());
    expect(container.textContent).toContain("def process():");
  });
});
