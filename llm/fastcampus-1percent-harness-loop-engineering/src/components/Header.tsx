import Link from "next/link";

export function Header() {
  return (
    <header className="border-b border-line/80 bg-surface/85">
      <div className="mx-auto flex h-[76px] max-w-[1280px] items-center justify-between px-5 sm:px-8 lg:px-12">
        <Link
          aria-label="패캠 스토어 상품 목록으로 이동"
          className="group inline-flex items-center gap-3 rounded-sm focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent"
          href="/products"
        >
          <span
            aria-hidden="true"
            className="relative flex size-9 items-center justify-center rounded-full bg-accent"
          >
            <span className="size-3 rounded-full border border-white/80" />
            <span className="absolute size-5 rounded-full border border-white/35" />
          </span>
          <span className="font-serif text-[19px] font-semibold tracking-[-0.04em] text-foreground transition-colors group-hover:text-accent">
            패캠 스토어
          </span>
        </Link>

        <p className="hidden text-xs tracking-[0.08em] text-muted sm:block">
          오래 곁에 두고 싶은 생활 소품
        </p>
      </div>
    </header>
  );
}
