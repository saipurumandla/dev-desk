// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ saveReport: vi.fn() }));
vi.mock("@/lib/api", () => api);

import { ReportEditor } from "../ReportEditor";

afterEach(cleanup);
const report = { title: "error spike in worker, 2026-09-05", start: "2026-09-05T09:00", end: "2026-09-05T11:00", body: "## Summary\nCharges failed [2]." };

describe("ReportEditor", () => {
  it("can not save while the model is still writing", () => {
    render(<ReportEditor projectId="p1" report={report} writing onBody={() => {}} onSaved={() => {}} onClose={() => {}} />);
    expect((screen.getByRole("button", { name: "Save report" }) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByLabelText("Report text") as HTMLTextAreaElement).readOnly).toBe(true);
  });

  it("saves the edited title and text", async () => {
    api.saveReport.mockResolvedValue({ ...report, id: "r1", created_at: "", updated_at: "" });
    const onSaved = vi.fn();
    const onBody = vi.fn();
    render(<ReportEditor projectId="p1" report={report} writing={false} onBody={onBody} onSaved={onSaved} onClose={() => {}} />);
    await userEvent.type(screen.getByLabelText("Report text"), "!");
    expect(onBody).toHaveBeenLastCalledWith("## Summary\nCharges failed [2].!");
    const title = screen.getByLabelText("Report title");
    await userEvent.clear(title);
    await userEvent.type(title, "Charge timeouts");
    await userEvent.click(screen.getByRole("button", { name: "Save report" }));
    expect(api.saveReport).toHaveBeenCalledWith("p1", { ...report, title: "Charge timeouts" }, undefined);
    expect(onSaved).toHaveBeenCalled();
  });
});
