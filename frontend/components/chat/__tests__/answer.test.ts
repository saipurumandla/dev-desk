import { describe, expect, it } from "vitest";
import { findCodeSource, linkCitations } from "../Answer";

describe("linkCitations", () => {
  it("turns known source numbers into citation links", () => {
    expect(linkCitations("Restart it [1][2].", 2)).toBe("Restart it [1](#cite-1)[2](#cite-2).");
  });

  it("leaves numbers without a source and real links alone", () => {
    expect(linkCitations("see [7] and [docs](https://x.dev) [1]", 1)).toBe("see [7] and [docs](https://x.dev) [1](#cite-1)");
    expect(linkCitations("arr[0] is first", 3)).toBe("arr[0] is first");
  });
});

describe("findCodeSource", () => {
  const code = (path: string, start: number, end: number) =>
    ({ id: path + start, text: "", source: `billing/${path}`, chunk_idx: 0, score: 1, page: null, source_type: "code", path, start_line: start, end_line: end });
  const sources = [
    { id: "d", text: "", source: "notes.md", chunk_idx: 0, score: 1, page: null, source_type: "document" },
    code("app/worker.py", 1, 8),
    code("app/worker.py", 9, 16),
  ];

  it("picks the chunk holding the line", () => {
    expect(findCodeSource("app/worker.py:12", sources)).toBe(3);
    expect(findCodeSource("app/worker.py:3", sources)).toBe(2);
    expect(findCodeSource(" app/worker.py:10-14 ", sources)).toBe(3);
  });

  it("falls back to the file, ignores what is not a source", () => {
    expect(findCodeSource("app/worker.py", sources)).toBe(2);
    expect(findCodeSource("app/worker.py:99", sources)).toBe(2);
    expect(findCodeSource("app/other.py:3", sources)).toBe(0);
    expect(findCodeSource("process()", sources)).toBe(0);
    expect(findCodeSource("notes.md", sources)).toBe(0);
  });
});
