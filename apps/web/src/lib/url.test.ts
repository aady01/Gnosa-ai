import { describe, expect, it } from "vitest";

import { isSafeUrl } from "./url";

describe("isSafeUrl", () => {
  it("accepts http and https", () => {
    expect(isSafeUrl("http://example.com")).toBe(true);
    expect(isSafeUrl("https://example.com/path?q=1")).toBe(true);
  });

  it("rejects javascript, data and malformed values", () => {
    expect(isSafeUrl("javascript:alert(1)")).toBe(false);
    expect(isSafeUrl("data:text/html,<script>alert(1)</script>")).toBe(false);
    expect(isSafeUrl("not a url")).toBe(false);
    expect(isSafeUrl("")).toBe(false);
    expect(isSafeUrl("/relative/path")).toBe(false);
  });
});
