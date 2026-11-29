// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from "vitest";

const { findMany } = vi.hoisted(() => ({ findMany: vi.fn() }));

vi.mock("@/lib/prisma", () => ({
  prisma: { product: { findMany } },
}));

import { GET } from "./route";

describe("GET /api/products", () => {
  beforeEach(() => findMany.mockReset());

  it("returns all products in ascending ID order for product cards", async () => {
    const products = [
      {
        id: "1",
        name: "미니멀 화이트 머그컵",
        price: 12000,
        imageUrl: "/images/product-01.png",
        description: "세라믹 머그컵입니다.",
      },
    ];
    findMany.mockResolvedValue(products);

    const response = await GET();

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ products });
    expect(findMany).toHaveBeenCalledWith({
      orderBy: { id: "asc" },
      select: {
        id: true,
        name: true,
        price: true,
        imageUrl: true,
        description: true,
      },
    });
  });

  it("returns a server error when the database query fails", async () => {
    findMany.mockRejectedValueOnce("database unavailable");

    const response = await GET();

    expect(response.status).toBe(500);
    expect(await response.json()).toEqual({
      error: "상품 목록을 불러오지 못했습니다.",
    });
  });
});
