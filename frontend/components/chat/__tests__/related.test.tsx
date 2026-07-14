// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ fetchRelated: vi.fn(), fetchCodeLines: vi.fn() }));
vi.mock("@/lib/api", () => api);

import { issueNumbers, RelatedChanges } from "../RelatedChanges";

afterEach(cleanup);

describe("RelatedChanges", () => {
  it("finds issue numbers at line starts only", () => {
    expect(issueNumbers("#12 Collection not found\nstate: closed\nsee #3\n\n#17 Job stuck\n#12 again")).toEqual([12, 17]);
  });

  it("lists linked commits and opens the touched function", async () => {
    api.fetchRelated.mockImplementation(async (_p: string, n: number) => n !== 12 ? [] : [{
      sha: "b5597bfdc1b5", kind: "fixes", subject: "load existing collection on startup", author: "Maya",
      committed_at: "2026-05-20T15:30:00", repo: "billing",
      files: [{ path: "app/store.py", language: "python", connector_id: "g1", symbols: [{ symbol: "collection_for", kind: "function", start_line: 13, end_line: 16 }] }],
    }]);
    api.fetchCodeLines.mockResolvedValue({ path: "app/store.py", first_line: 13, lines: ["def collection_for(p):"], start_line: 13, end_line: 16 });
    render(<RelatedChanges projectId="p1" issueText={"#12 Collection not found\n\n#17 Job stuck"} />);
    expect(await screen.findByText("b5597bf")).toBeTruthy();
    expect(screen.getByText("fixes #12")).toBeTruthy();
    expect(api.fetchRelated).toHaveBeenCalledTimes(2);
    await userEvent.click(screen.getByRole("button", { name: "collection_for" }));
    expect(api.fetchCodeLines).toHaveBeenCalledWith("p1", expect.objectContaining({ path: "app/store.py", start_line: 13, connector_id: "g1" }));
    expect(await screen.findByText(/app\/store\.py:13-16/)).toBeTruthy();
  });

  it("shows nothing when no commit links the issue", async () => {
    api.fetchRelated.mockResolvedValue([]);
    const { container } = render(<RelatedChanges projectId="p1" issueText="#40 nothing" />);
    await new Promise((r) => setTimeout(r, 20));
    expect(container.textContent).toBe("");
  });
});
