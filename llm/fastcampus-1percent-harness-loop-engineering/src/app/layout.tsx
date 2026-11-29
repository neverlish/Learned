import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "패캠 스토어",
  description: "간단한 쇼핑몰 - 상품 목록과 상품 상세 조회",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="flex min-h-full flex-col bg-background text-foreground">
        {children}
      </body>
    </html>
  );
}
