const assert = require('node:assert/strict');
const { PrismaClient } = require('@prisma/client');
const { test } = require('node:test');

test('Prisma가 UUID를 만들고 User 데이터를 SQLite에 저장한다', async () => {
  const prisma = new PrismaClient();
  const email = `verify-${crypto.randomUUID()}@example.com`;
  try {
    const user = await prisma.user.create({ data: { email, passwordHash: 'test-hash' } });
    assert.match(user.id, /^[0-9a-f-]{36}$/i);
    assert.equal(user.accountStatus, 'ACTIVE');
    assert.ok(user.createdAt instanceof Date);
    assert.ok(user.updatedAt instanceof Date);
    await prisma.user.delete({ where: { id: user.id } });
  } finally {
    await prisma.$disconnect();
  }
});
