// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Chunk } from "@/lib/api";
import { Answer } from "../Answer";
import { EvidencePane } from "../EvidencePane";
import { SourceTypeFilter } from "../SourceTypeFilter";

afterEach(cleanup);
Element.prototype.scrollIntoView = vi.fn();

const chunk = (n: number, over: Partial<Chunk> = {}): Chunk => ({
  id: `c${n}`, text: `excerpt ${n}`, source: `file${n}.md`, chunk_idx: 0, score: 0.5, page: null, source_type: "document", ...over,
});

describe("Answer", () => {
  it("turns [n] into citation buttons that open the source", async () => {
    const onCite = vi.fn();
    render(<Answer text={"Restart the worker [2]. See also [7]."} sources={[chunk(1), chunk(2, { page: 4 })]} onCite={onCite} />);
    const cite = screen.getByRole("button", { name: "2" });
    expect(cite.getAttribute("title")).toBe("file2.md, page 4");
    await userEvent.click(cite);
    expect(onCite).toHaveBeenCalledWith(2);
    // no source 7, so it stays plain text
    expect(screen.queryByRole("button", { name: "7" })).toBeNull();
    expect(screen.getByText(/See also \[7\]/)).toBeTruthy();
  });

  it("renders fenced code with its language and a copy button", () => {
    render(<Answer text={"```bash\ncurl localhost:8000/health\n```"} sources={[]} onCite={() => {}} />);
    expect(screen.getByText("bash")).toBeTruthy();
    expect(screen.getByRole("button", { name: /copy/i })).toBeTruthy();
  });

  it("keeps links outside the app in a new tab", () => {
    render(<Answer text={"[docs](https://example.com/x)"} sources={[]} onCite={() => {}} />);
    const a = screen.getByRole("link", { name: "docs" });
    expect(a.getAttribute("target")).toBe("_blank");
    expect(a.getAttribute("rel")).toContain("noreferrer");
  });
});

describe("EvidencePane", () => {
  it("shows a hint before the first question", () => {
    render(<EvidencePane sources={[]} selected={null} onSelect={() => {}} />);
    expect(screen.getByText(/Ask a question/)).toBeTruthy();
  });

  it("lists sources with type and expands the selected one", async () => {
    const onSelect = vi.fn();
    const sources = [chunk(1), chunk(2, { source: "api.log", source_type: "log", text: "ERROR db timeout" })];
    const { rerender } = render(<EvidencePane sources={sources} selected={null} onSelect={onSelect} />);
    expect(screen.getByText("2 used")).toBeTruthy();
    expect(screen.queryByText("ERROR db timeout")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: /api\.log/ }));
    expect(onSelect).toHaveBeenCalledWith(2);
    rerender(<EvidencePane sources={sources} selected={2} onSelect={onSelect} />);
    expect(screen.getByText("ERROR db timeout")).toBeTruthy();
    expect(screen.getByRole("button", { name: /api\.log/ }).getAttribute("aria-expanded")).toBe("true");
  });
});

describe("EvidencePane code", () => {
  it("shows the symbol and line range for code", () => {
    const code = chunk(1, { source: "billing/app/worker.py", source_type: "code", symbol: "process", start_line: 9, end_line: 16 });
    render(<EvidencePane sources={[code, chunk(2)]} selected={null} onSelect={() => {}} />);
    expect(screen.getByText("process")).toBeTruthy();
    expect(screen.getByText(/lines 9–16/)).toBeTruthy();
    expect(screen.getByText(/part 1/)).toBeTruthy();
  });

  it("shows page range and the last part of the section", () => {
    const doc = chunk(1, { source: "gateway.pdf", page: 3, page_end: 4, section: "Error codes > 1. Charge errors" });
    render(<EvidencePane sources={[doc]} selected={null} onSelect={() => {}} />);
    expect(screen.getByTitle("Error codes > 1. Charge errors").textContent).toBe("· page 3–4 · 1. Charge errors");
    expect(screen.queryByText("0.50")).toBeTruthy();
  });

  it("names commits by short sha", () => {
    const commit = chunk(1, { source: "billing@c48bb376aa11", source_type: "code", kind: "commit", commit: "c48bb376aa11ff" });
    render(<EvidencePane sources={[commit]} selected={null} onSelect={() => {}} />);
    expect(screen.getByText("commit c48bb37")).toBeTruthy();
    expect(screen.queryByText(/part 1/)).toBeNull();
  });
});

describe("details", () => {
  it("hides the score of document parts", () => {
    render(<EvidencePane sources={[chunk(1, { score: 0, page: 2, section: "Errors" })]} selected={null} onSelect={() => {}} />);
    expect(screen.queryByText("0.00")).toBeNull();
    expect(screen.getByText("· page 2 · Errors")).toBeTruthy();
  });
});

describe("SourceTypeFilter", () => {
  it("is a radio group that reports the picked type", async () => {
    const onChange = vi.fn();
    render(<SourceTypeFilter value="all" onChange={onChange} />);
    expect((screen.getByRole("radio", { name: /All sources/ }) as HTMLInputElement).checked).toBe(true);
    await userEvent.click(screen.getByRole("radio", { name: /Logs/ }));
    expect(onChange).toHaveBeenCalledWith("log");
  });
});
