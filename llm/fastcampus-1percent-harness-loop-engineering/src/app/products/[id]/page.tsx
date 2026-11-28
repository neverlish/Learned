import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Header } from "@/components/Header";
import { products } from "@/data/products";
import { formatPrice } from "@/lib/format";

interface ProductDetailPageProps {
  params: Promise<{ id: string }>;
}

export function generateStaticParams() {
  return products.map((product) => ({ id: product.id }));
}

export default async function ProductDetailPage({
  params,
}: ProductDetailPageProps) {
  const { id } = await params;
  const product = products.find((item) => item.id === id);

  if (!product) {
    notFound();
  }

  return (
    <>
      <Header />
      <main className="mx-auto w-full max-w-[1280px] px-5 pb-20 pt-7 sm:px-8 sm:pb-24 sm:pt-10 lg:px-12">
        <Link
          className="group inline-flex min-h-11 items-center gap-2 rounded-sm pr-3 text-sm text-muted transition-colors hover:text-accent focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent"
          href="/products"
        >
          <svg
            aria-hidden="true"
            className="size-4 transition-transform group-hover:-translate-x-1"
            fill="none"
            viewBox="0 0 20 20"
          >
            <path
              d="M15.5 10h-11m4.5 4.5L4.5 10 9 5.5"
              stroke="currentColor"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="1.4"
            />
          </svg>
          목록으로 돌아가기
        </Link>

        <article className="mt-5 grid gap-9 sm:mt-7 sm:gap-12 lg:grid-cols-[minmax(0,1.12fr)_minmax(360px,0.88fr)] lg:items-center lg:gap-16">
          <div className="relative aspect-[4/3] overflow-hidden rounded-card bg-image-surface sm:aspect-square">
            <Image
              alt={product.name}
              className="object-cover"
              fill
              priority
              sizes="(max-width: 639px) calc(100vw - 40px), (max-width: 1023px) calc(100vw - 64px), 650px"
              src={product.imageUrl}
            />
            <span className="absolute bottom-5 left-5 rounded-full border border-white/70 bg-surface/85 px-4 py-2 font-serif text-xs tracking-[0.14em] text-foreground backdrop-blur-sm sm:bottom-7 sm:left-7">
              상품 번호 {product.id.padStart(2, "0")}
            </span>
          </div>

          <div className="flex flex-col items-start lg:py-8">
            <p className="text-[11px] font-semibold tracking-[0.2em] text-accent">
              패캠 스토어의 작은 큐레이션
            </p>
            <h1 className="mt-5 font-serif text-[34px] font-medium leading-[1.25] tracking-[-0.065em] text-foreground sm:mt-6 sm:text-[46px] lg:text-[52px]">
              {product.name}
            </h1>
            <p className="mt-5 text-[22px] font-semibold tabular-nums tracking-[-0.035em] text-accent sm:mt-6 sm:text-[25px]">
              {formatPrice(product.price)}
            </p>

            <div className="my-8 h-px w-full bg-line sm:my-10" />

            <div>
              <h2 className="text-[11px] font-semibold tracking-[0.18em] text-muted">
                상품 이야기
              </h2>
              <p className="mt-4 max-w-xl text-[15px] leading-8 tracking-[-0.015em] text-foreground/80 sm:text-base sm:leading-9">
                {product.description}
              </p>
            </div>

            <div className="mt-9 flex w-full items-center gap-3 border-t border-line pt-5 text-xs leading-6 text-muted sm:mt-12 sm:pt-6">
              <span
                aria-hidden="true"
                className="flex size-8 shrink-0 items-center justify-center rounded-full bg-accent-soft text-accent"
              >
                <svg
                  className="size-4"
                  fill="none"
                  viewBox="0 0 20 20"
                >
                  <path
                    d="M10 2.75 16.25 5v4.68c0 3.42-2.48 6.13-6.25 7.57-3.77-1.44-6.25-4.15-6.25-7.57V5L10 2.75Z"
                    stroke="currentColor"
                    strokeLinejoin="round"
                    strokeWidth="1.2"
                  />
                  <path
                    d="m7.5 9.9 1.65 1.65 3.4-3.4"
                    stroke="currentColor"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="1.2"
                  />
                </svg>
              </span>
              <span>일상에 오래 두고 사용할 수 있도록 정성껏 고른 제품입니다.</span>
            </div>
          </div>
        </article>
      </main>
    </>
  );
}
