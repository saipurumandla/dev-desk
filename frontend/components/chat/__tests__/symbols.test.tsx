// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ searchSymbols: vi.fn(), fetchCodeLines: vi.fn() }));
vi.mock("@/lib/api", () => api);

import { SymbolSearch } from "../SymbolSearch";

afterEach(cleanup);

const hit = { symbol: "Worker.process", kind: "method", path: "app/worker.py", start_line: 9, end_line: 16, language: "python", connector_id: "g1", match: "exact" };

describe("SymbolSearch", () => {
  it("waits for two letters, lists hits and picks one", async () => {
    api.searchSymbols.mockResolvedValue([hit, { ...hit, symbol: "charge", path: "app/pay.py", start_line: 1, match: "similar" }]);
    const onPick = vi.fn();
    render(<SymbolSearch projectId="p1" onPick={onPick} />);
    await userEvent.type(screen.getByLabelText("Find symbol", { selector: "input" }), "p");
    await new Promise((r) => setTimeout(r, 250));
    expect(api.searchSymbols).not.toHaveBeenCalled();
    await userEvent.type(screen.getByLabelText("Find symbol", { selector: "input" }), "rocess");
    expect(await screen.findByText("Worker.process")).toBeTruthy();
    expect(api.searchSymbols).toHaveBeenLastCalledWith("p1", "process");
    expect(screen.getByText("app/worker.py:9")).toBeTruthy();
    expect(screen.getByText("similar")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: /Worker\.process/ }));
    expect(onPick).toHaveBeenCalledWith(hit);
  });
});
