import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";

export async function GET() {
  try {
    const products = await prisma.product.findMany({
      orderBy: { id: "asc" },
      select: {
        id: true,
        name: true,
        price: true,
        imageUrl: true,
        description: true,
      },
    });

    return NextResponse.json({ products });
  } catch {
    return NextResponse.json(
      { error: "상품 목록을 불러오지 못했습니다." },
      { status: 500 },
    );
  }
}
