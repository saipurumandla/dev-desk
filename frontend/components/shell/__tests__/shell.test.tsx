// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Link from "next/link";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }), usePathname: () => "/chat/p1" }));
vi.mock("@/lib/api", () => ({ fetchProjects: vi.fn().mockResolvedValue([]) }));
vi.mock("../ShellPalette", () => ({ ShellPalette: () => null }));
vi.mock("@/components/sidebar/ProjectSwitcher", () => ({
  ProjectSwitcher: () => <Link href="/chat/p2">other project</Link>,
}));

import { AppShell } from "../AppShell";

afterEach(cleanup);

describe("AppShell on a phone", () => {
  it("opens the side pane from the top bar and closes it after a pick", async () => {
    render(<AppShell section="chat" projectId="p1">answer</AppShell>);
    const toggle = screen.getByRole("button", { name: "Projects and filters" });
    const pane = document.getElementById("side-pane")!;
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    expect(pane.className).toContain("hidden");
    await userEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    expect(pane.className).not.toContain("hidden");
    await userEvent.click(screen.getByText("other project"));
    expect(pane.className).toContain("hidden");
  });

  it("keeps tab names for screen readers when only icons show", () => {
    render(<AppShell section="incidents" projectId="p1">x</AppShell>);
    expect(screen.getByRole("link", { name: "Incidents" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("button", { name: "Sign out" })).toBeTruthy();
  });
});
