const assert = require('node:assert/strict');
const { test } = require('node:test');
const { createApp } = require('../src/app');
const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcrypt');

test('실제 Prisma SQLite에 회원을 생성하고 bcrypt cost 12 해시를 저장한다', async () => {
  const prisma = new PrismaClient();
  const email = `register-${Date.now()}@example.com`;
  const server = createApp({ prisma }).listen(0);
  try {
    const response = await fetch(`http://127.0.0.1:${server.address().port}/api/auth/register`, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email, password: 'SecurePass123!', username: `name-${Date.now()}` })
    });
    const body = await response.json();
    const stored = await prisma.user.findUnique({ where: { email } });
    assert.equal(response.status, 201);
    assert.deepEqual(Object.keys(body.data.user).sort(), ['accountStatus', 'email', 'id', 'username']);
    assert.match(stored.passwordHash, /^\$2[aby]\$12\$/);
    assert.equal(await bcrypt.compare('SecurePass123!', stored.passwordHash), true);
  } finally {
    server.close();
    await prisma.user.deleteMany({ where: { email } });
    await prisma.$disconnect();
  }
});

test('요청 검증 및 중복 이메일 오류 코드를 반환한다', async () => {
  const users = new Map();
  const prisma = { user: {
    findUnique: async ({ where }) => [...users.values()].find(u => u.email === where.email || u.username === where.username) || null,
    create: async ({ data, select }) => { const u = { id: 'uuid-1', ...data, accountStatus: 'ACTIVE' }; users.set(u.id, u); return Object.fromEntries(Object.keys(select).map(k => [k, u[k]])); }
  }};
  const app = createApp({ prisma });
  const server = app.listen(0);
  try {
    const url = `http://127.0.0.1:${server.address().port}/api/auth/register`;
    const invalidEmail = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: 'bad', password: 'SecurePass123!' }) });
    assert.equal(invalidEmail.status, 400); assert.equal((await invalidEmail.json()).errorCode, 'EMAIL_INVALID');
    const missing = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: 'a@example.com' }) });
    assert.equal(missing.status, 400); assert.equal((await missing.json()).errorCode, 'VALIDATION_ERROR');
    const weak = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: 'b@example.com', password: 'weak' }) });
    assert.equal(weak.status, 400); assert.equal((await weak.json()).errorCode, 'PASSWORD_WEAK');
    users.set('existing', { id: 'existing', email: 'taken@example.com' });
    const duplicate = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: 'taken@example.com', password: 'SecurePass123!' }) });
    assert.equal(duplicate.status, 400); assert.equal((await duplicate.json()).errorCode, 'EMAIL_DUPLICATE');
  } finally { server.close(); }
});

test('분당 5회 초과 시 429를 반환한다', async () => {
  const prisma = { user: { findUnique: async () => null, create: async ({ data }) => ({ id: 'x', email: data.email, username: null, accountStatus: 'ACTIVE' }) } };
  const app = createApp({ prisma });
  const server = app.listen(0);
  try {
    const statuses = [];
    for (let i = 0; i < 6; i++) statuses.push((await fetch(`http://127.0.0.1:${server.address().port}/api/auth/register`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: `a${i}@b.com`, password: 'SecurePass123!' }) })).status);
    assert.deepEqual(statuses, [201, 201, 201, 201, 201, 429]);
  } finally { server.close(); }
});
