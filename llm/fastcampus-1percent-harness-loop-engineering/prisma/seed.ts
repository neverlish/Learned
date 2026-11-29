import { prisma } from "../src/lib/prisma";

const products = [
  {
    id: "1",
    name: "미니멀 화이트 머그컵",
    price: 12000,
    imageUrl: "/images/product-01.png",
    description: "군더더기 없는 300ml 세라믹 머그컵입니다. 전자레인지와 식기세척기에서 사용할 수 있습니다.",
  },
  {
    id: "2",
    name: "원목 도마 세트",
    price: 29000,
    imageUrl: "/images/product-02.png",
    description: "아카시아 원목으로 만든 대·소 두 가지 크기의 도마 세트입니다. 자연스러운 나뭇결이 주방에 따뜻한 분위기를 더합니다.",
  },
  {
    id: "3",
    name: "코튼 캔버스 에코백",
    price: 18000,
    imageUrl: "/images/product-03.png",
    description: "두툼한 12온스 캔버스 원단으로 만든 데일리 에코백입니다. 안쪽에 작은 소지품을 보관할 수 있는 주머니가 있습니다.",
  },
  {
    id: "4",
    name: "아로마 소이 캔들",
    price: 22000,
    imageUrl: "/images/product-04.png",
    description: "100% 천연 소이왁스로 만든 아로마 캔들입니다. 은은한 우디 향이 퍼지며 약 40시간 동안 사용할 수 있습니다.",
  },
  {
    id: "5",
    name: "스테인리스 텀블러 500ml",
    price: 25000,
    imageUrl: "/images/product-05.png",
    description: "이중 진공 단열 구조의 500ml 스테인리스 텀블러입니다. 최대 6시간 보온과 12시간 보냉이 가능하며 누수 방지 뚜껑을 갖췄습니다.",
  },
  {
    id: "6",
    name: "리넨 룸슬리퍼",
    price: 15000,
    imageUrl: "/images/product-06.png",
    description: "통기성이 좋은 리넨 소재로 만든 실내 슬리퍼입니다. 바닥에는 미끄럼을 줄이는 논슬립 밑창을 사용했습니다.",
  },
];

async function main() {
  for (const product of products) {
    await prisma.product.upsert({
      where: { id: product.id },
      create: product,
      update: product,
    });
  }
}

main()
  .then(async () => prisma.$disconnect())
  .catch(async (error: unknown) => {
    console.error(error);
    await prisma.$disconnect();
    process.exitCode = 1;
  });
