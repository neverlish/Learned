const assert = require('node:assert/strict');
const { test } = require('node:test');
const { PrismaClient } = require('@prisma/client');
const jwt = require('jsonwebtoken');
const { createApp } = require('../src/app');

const prisma = new PrismaClient();
const ownedUserIds = [];
let server;
let baseUrl;
let userA;
let userB;
const auth = userId => `Bearer ${jwt.sign({ type: 'access' }, process.env.JWT_SECRET, { subject: userId, expiresIn: '5m' })}`;
const request = (path, { method = 'GET', token = userA?.id, body } = {}) => fetch(`${baseUrl}${path}`, { method, headers: { ...(token ? { authorization: auth(token) } : {}), ...(body ? { 'content-type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });

test('카테고리 CRUD, 사용자 격리, soft delete 및 TODO 분리를 실제 SQLite에서 검증한다', async () => {
  const create = await request('/api/categories', { method: 'POST', body: { name: '업무', color: '#FF5733' } });
  assert.equal(create.status, 201);
  const category = (await create.json()).data.category;
  assert.equal(category.name, '업무');
  assert.equal(category.color, '#FF5733');
  const stored = await prisma.category.findUnique({ where: { id: category.id } });
  assert.equal(stored.userId, userA.id);

  const duplicate = await request('/api/categories', { method: 'POST', body: { name: '업무' } });
  assert.equal(duplicate.status, 400);
  assert.equal((await duplicate.json()).errorCode, 'NAME_DUPLICATE');
  const badColor = await request('/api/categories', { method: 'POST', body: { name: '색상오류', color: 'red' } });
  assert.equal(badColor.status, 400);
  assert.equal((await badColor.json()).errorCode, 'INVALID_COLOR');

  const other = await prisma.category.create({ data: { userId: userB.id, name: '타인용' } });
  const forbidden = await request(`/api/categories/${other.id}`, { method: 'PUT', body: { name: '침범' } });
  assert.equal(forbidden.status, 403);
  assert.equal((await forbidden.json()).errorCode, 'FORBIDDEN');

  const todo = await prisma.todo.create({ data: { userId: userA.id, title: '연결 TODO', categoryId: category.id } });
  const list = await request('/api/categories');
  const categories = (await list.json()).data.categories;
  assert.equal(categories.some(item => item.id === other.id), false);
  assert.equal(categories.find(item => item.id === category.id).todoCount, 1);

  const updated = await request(`/api/categories/${category.id}`, { method: 'PUT', body: { name: '직무', color: null } });
  assert.equal(updated.status, 200);
  assert.deepEqual((await updated.json()).data.category, { id: category.id, name: '직무', color: null });

  const deleted = await request(`/api/categories/${category.id}`, { method: 'DELETE' });
  assert.equal(deleted.status, 200);
  assert.ok((await prisma.category.findUnique({ where: { id: category.id } })).deletedAt);
  assert.equal((await prisma.todo.findUnique({ where: { id: todo.id } })).categoryId, null);
  assert.equal((await request('/api/categories')).status, 200);
  assert.equal((await prisma.category.findMany({ where: { userId: userA.id, deletedAt: null } })).some(item => item.id === category.id), false);

  const recreated = await request('/api/categories', { method: 'POST', body: { name: '직무' } });
  assert.equal(recreated.status, 201);
  assert.notEqual((await recreated.json()).data.category.id, category.id);
  const duplicateActive = await request('/api/categories', { method: 'POST', body: { name: '직무' } });
  assert.equal(duplicateActive.status, 400);
  assert.equal((await duplicateActive.json()).errorCode, 'NAME_DUPLICATE');
});

test('인증 누락·토큰 오류·없는 카테고리를 계약된 상태로 처리한다', async () => {
  const missingAuth = await request('/api/categories', { token: null });
  assert.equal(missingAuth.status, 401);
  assert.equal((await missingAuth.json()).errorCode, 'UNAUTHORIZED');
  const badAuth = await fetch(`${baseUrl}/api/categories`, { headers: { authorization: 'Bearer invalid' } });
  assert.equal(badAuth.status, 401);
  const notFound = await request('/api/categories/not-a-category', { method: 'DELETE' });
  assert.equal(notFound.status, 404);
  assert.equal((await notFound.json()).errorCode, 'CATEGORY_NOT_FOUND');
});

test.before(async () => {
  process.env.JWT_SECRET = 'category-test-secret-at-least-32-chars';
  userA = await prisma.user.create({ data: { email: `category-a-${Date.now()}@example.com`, passwordHash: 'unused' } });
  userB = await prisma.user.create({ data: { email: `category-b-${Date.now()}@example.com`, passwordHash: 'unused' } });
  ownedUserIds.push(userA.id, userB.id);
  server = createApp({ prisma }).listen(0);
  await new Promise(resolve => server.once('listening', resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
});

test.after(async () => {
  await prisma.user.deleteMany({ where: { id: { in: ownedUserIds } } });
  await new Promise(resolve => server.close(resolve));
  await prisma.$disconnect();
});
