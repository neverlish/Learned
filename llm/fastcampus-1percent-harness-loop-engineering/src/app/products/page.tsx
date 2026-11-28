import { Header } from "@/components/Header";
import { ProductCard } from "@/components/ProductCard";
import { products } from "@/data/products";

export default function ProductsPage() {
  return (
    <>
      <Header />
      <main className="mx-auto w-full max-w-[1280px] px-5 pb-20 pt-12 sm:px-8 sm:pb-24 sm:pt-16 lg:px-12 lg:pt-[76px]">
        <section aria-labelledby="products-heading">
          <div className="flex flex-col justify-between gap-8 border-b border-line pb-8 sm:flex-row sm:items-end sm:pb-10">
            <div>
              <p className="mb-4 text-[11px] font-semibold tracking-[0.2em] text-accent">
                패캠 스토어의 작은 큐레이션
              </p>
              <h1
                className="font-serif text-[42px] font-medium leading-[1.15] tracking-[-0.07em] text-foreground sm:text-[56px]"
                id="products-heading"
              >
                상품 목록
              </h1>
              <p className="mt-4 max-w-md text-sm leading-7 text-muted sm:text-[15px]">
                매일의 순간에 오래 곁에 둘 물건을 소개합니다.
              </p>
            </div>

            <p className="flex items-center gap-2 pb-1 text-sm text-muted">
              <span className="font-semibold tabular-nums text-foreground">
                {products.length}
              </span>
              개의 상품
            </p>
          </div>

          <ul
            aria-label="상품 목록"
            className="grid grid-cols-1 gap-x-6 gap-y-10 pt-8 sm:grid-cols-2 sm:gap-x-7 sm:gap-y-12 sm:pt-10 lg:grid-cols-3 lg:gap-x-8 lg:gap-y-14"
          >
            {products.map((product, index) => (
              <ProductCard
                key={product.id}
                preload={index === 0}
                product={product}
              />
            ))}
          </ul>
        </section>
      </main>
    </>
  );
}
