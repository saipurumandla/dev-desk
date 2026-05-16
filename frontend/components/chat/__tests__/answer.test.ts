import { describe, expect, it } from "vitest";
import { linkCitations } from "../Answer";

describe("linkCitations", () => {
  it("turns known source numbers into citation links", () => {
    expect(linkCitations("Restart it [1][2].", 2)).toBe("Restart it [1](#cite-1)[2](#cite-2).");
  });

  it("leaves numbers without a source and real links alone", () => {
    expect(linkCitations("see [7] and [docs](https://x.dev) [1]", 1)).toBe("see [7] and [docs](https://x.dev) [1](#cite-1)");
    expect(linkCitations("arr[0] is first", 3)).toBe("arr[0] is first");
  });
});
