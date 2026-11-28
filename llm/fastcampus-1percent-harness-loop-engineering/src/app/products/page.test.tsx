import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { products } from "@/data/products";
import { formatPrice } from "@/lib/format";
import ProductsPage from "./page";

afterEach(cleanup);

describe("상품 목록 페이지", () => {
  it("6개 상품을 이미지, 이름, 가격과 상세 링크로 보여준다", () => {
    render(<ProductsPage />);

    const list = screen.getByRole("list", { name: "상품 목록" });
    const cards = within(list).getAllByRole("listitem");

    expect(cards).toHaveLength(6);
    expect(
      screen.getByRole("heading", { name: "상품 목록", level: 1 }),
    ).toBeInTheDocument();

    for (const product of products) {
      const card = within(list).getByRole("link", {
        name: `${product.name}, ${formatPrice(product.price)}`,
      });

      expect(card).toHaveAttribute("href", `/products/${product.id}`);
      expect(
        within(card).getByRole("img", { name: product.name }),
      ).toBeInTheDocument();
      expect(
        within(card).getByText(formatPrice(product.price)),
      ).toBeInTheDocument();
    }
  });

  it("모바일 한 열, 태블릿 두 열, 데스크톱 세 열 그리드를 사용한다", () => {
    const { container } = render(<ProductsPage />);

    expect(
      within(container).getByRole("list", { name: "상품 목록" }),
    ).toHaveClass("grid-cols-1", "sm:grid-cols-2", "lg:grid-cols-3");
  });
});
