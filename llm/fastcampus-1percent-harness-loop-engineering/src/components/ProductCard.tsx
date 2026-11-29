import Image from "next/image";
import Link from "next/link";
import type { Product } from "@/entities/product";
import { formatPrice } from "@/lib/format";

interface ProductCardProps {
  product: Product;
  preload?: boolean;
}

export function ProductCard({
  product,
  preload = false,
}: ProductCardProps) {
  return (
    <li>
      <Link
        aria-label={`${product.name}, ${formatPrice(product.price)}`}
        className="group block rounded-card focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent"
        href={`/products/${product.id}`}
      >
        <div className="relative aspect-square overflow-hidden rounded-card bg-image-surface">
          <Image
            alt={product.name}
            className="object-cover transition-transform duration-700 ease-out group-hover:scale-[1.035]"
            fill
            preload={preload}
            sizes="(max-width: 639px) calc(100vw - 40px), (max-width: 1023px) calc(50vw - 48px), (max-width: 1359px) calc(33vw - 48px), 400px"
            src={product.imageUrl}
          />
          <span
            aria-hidden="true"
            className="absolute left-4 top-4 flex size-9 items-center justify-center rounded-full border border-white/70 bg-surface/85 font-serif text-xs text-foreground backdrop-blur-sm"
          >
            {product.id.padStart(2, "0")}
          </span>
          <span
            aria-hidden="true"
            className="absolute bottom-4 right-4 flex size-10 translate-y-2 items-center justify-center rounded-full bg-surface text-foreground opacity-0 shadow-sm transition duration-300 group-hover:translate-y-0 group-hover:opacity-100 group-focus-visible:translate-y-0 group-focus-visible:opacity-100"
          >
            <svg
              aria-hidden="true"
              className="size-4"
              fill="none"
              viewBox="0 0 20 20"
            >
              <path
                d="M4.5 10h11m-4.5-4.5 4.5 4.5-4.5 4.5"
                stroke="currentColor"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="1.4"
              />
            </svg>
          </span>
        </div>

        <div className="flex items-start justify-between gap-4 px-1 pt-4">
          <h2 className="text-[15px] font-medium leading-6 tracking-[-0.025em] text-foreground sm:text-base">
            {product.name}
          </h2>
          <p className="shrink-0 pt-0.5 text-sm font-semibold tabular-nums tracking-[-0.02em] text-foreground sm:text-[15px]">
            {formatPrice(product.price)}
          </p>
        </div>
      </Link>
    </li>
  );
}
