import { describe, expect, it } from "vitest";
import { formatPrice } from "./format";

describe("formatPrice", () => {
  it("formats integer prices with Korean thousands separators and won", () => {
    expect(formatPrice(12000)).toBe("12,000원");
  });
});
