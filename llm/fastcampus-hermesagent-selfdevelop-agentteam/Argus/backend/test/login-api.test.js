const assert = require('node:assert/strict');
const { test } = require('node:test');
const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const { createApp } = require('../src/app');

const prisma = new PrismaClient();
const records = [];
let server;
let baseUrl;
const logs = [];

 test('로그인은 실제 DB와 토큰·쿠키·성공 로그를 갱신한다', async () => {
  const email = `login-${Date.now()}@example.com`;
  const user = await prisma.user.create({ data: { email, passwordHash: await bcrypt.hash('SecurePass123!', 4), username: `login-${Date.now()}` } });
  records.push(email);
  const before = Date.now();
  const response = await fetch(`${baseUrl}/api/auth/login`, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': 'login-test-agent' }, body: JSON.stringify({ email, password: 'SecurePass123!' }) });
  const body = await response.json();
  const after = Date.now();
  const stored = await prisma.user.findUnique({ where: { id: user.id } });
  assert.equal(response.status, 200);
  assert.deepEqual(body.data.user, { id: user.id, email, username: user.username });
  assert.equal(body.data.tokens.expiresIn, 900);
  assert.equal(body.data.tokens.refreshToken, undefined);
  const access = jwt.verify(body.data.tokens.accessToken, process.env.JWT_SECRET);
  assert.equal(access.sub, user.id);
  assert.equal(access.type, 'access');
  assert.equal(access.exp - access.iat, 900);
  const setCookie = response.headers.get('set-cookie');
  assert.match(setCookie, /refreshToken=[^;]+/);
  assert.match(setCookie, /HttpOnly/i);
  assert.match(setCookie, /SameSite=Strict/i);
  assert.match(setCookie, /Path=\/api\/auth/i);
  assert.match(setCookie, /Max-Age=604800/i);
  assert.equal(/; Secure(?:;|$)/i.test(setCookie), process.env.NODE_ENV === 'production');
  const refreshToken = setCookie.match(/refreshToken=([^;]+)/)[1];
  const refresh = jwt.verify(refreshToken, process.env.JWT_REFRESH_SECRET);
  assert.equal(refresh.sub, user.id);
  assert.equal(refresh.type, 'refresh');
  assert.equal(refresh.exp - refresh.iat, 7 * 24 * 60 * 60);
  assert.ok(stored.lastLoginAt.getTime() >= before && stored.lastLoginAt.getTime() <= after);
  assert.ok(logs.some(entry => entry.event === '로그인 성공' && entry.userId === user.id));
});

for (const [label, mutate, status, errorCode, reason] of [
  ['없는 이메일', null, 401, 'INVALID_CREDENTIALS', 'INVALID_CREDENTIALS'],
  ['잘못된 비밀번호', 'wrong', 401, 'INVALID_CREDENTIALS', 'INVALID_CREDENTIALS'],
  ['탈퇴 계정', 'deleted', 403, 'ACCOUNT_DELETED', 'ACCOUNT_DELETED'],
  ['비활성 계정', 'inactive', 403, 'ACCOUNT_INACTIVE', 'ACCOUNT_INACTIVE'],
  ['정지 계정', 'suspended', 403, 'ACCOUNT_SUSPENDED', 'ACCOUNT_SUSPENDED']
]) {
  test(`${label} 로그인은 계약된 오류와 민감정보 없는 WARN 로그를 남긴다`, async () => {
    const email = `failure-${label}-${Date.now()}@example.com`;
    const password = 'SecurePass123!';
    if (mutate !== null) {
      await prisma.user.create({ data: { email, passwordHash: await bcrypt.hash(password, 4), username: `u-${Date.now()}-${Math.random()}`, accountStatus: ['deleted', 'inactive', 'suspended'].includes(mutate) ? ({ deleted: 'DELETED', inactive: 'INACTIVE', suspended: 'SUSPENDED' })[mutate] : 'ACTIVE', ...(mutate === 'deleted' ? { deletedAt: new Date() } : {}) } });
      records.push(email);
    }
    const attemptedEmail = mutate === null ? email : email;
    const attemptedPassword = mutate === 'wrong' ? 'WrongPass123!' : password;
    const response = await fetch(`${baseUrl}/api/auth/login`, { method: 'POST', headers: { 'content-type': 'application/json', 'x-forwarded-for': `192.0.2.${records.length + 1}` }, body: JSON.stringify({ email: attemptedEmail, password: attemptedPassword }) });
    const body = await response.json();
    assert.equal(response.status, status);
    assert.equal(body.errorCode, errorCode);
    assert.equal(response.headers.get('set-cookie'), null);
    const entry = logs.findLast(item => item.event === '로그인 실패' && item.email === attemptedEmail);
    assert.ok(entry, '실패 로그가 있어야 함');
    assert.equal(entry.reason, reason);
    assert.ok(entry.ip);
    assert.equal(JSON.stringify(entry).includes(password), false);
    assert.equal(JSON.stringify(entry).includes('passwordHash'), false);
  });
}

test('로그인 필수값 누락은 400 오류를 반환한다', async () => {
  const response = await fetch(`${baseUrl}/api/auth/login`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email: 'missing@example.com' }) });
  assert.equal(response.status, 400);
  assert.equal((await response.json()).errorCode, 'VALIDATION_ERROR');
});

test.before(async () => {
  process.env.NODE_ENV = 'production';
  process.env.JWT_SECRET = 'test-access-secret-at-least-32-chars';
  process.env.JWT_REFRESH_SECRET = 'test-refresh-secret-at-least-32-chars';
  const app = createApp({ prisma, logger: { info: entry => logs.push(entry), warn: entry => logs.push(entry), error: entry => logs.push(entry) } });
  app.set('trust proxy', 'loopback');
  server = app.listen(0);
  await new Promise(resolve => server.once('listening', resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
});

test.after(async () => {
  await prisma.user.deleteMany({ where: { email: { in: records } } });
  await new Promise(resolve => server.close(resolve));
  await prisma.$disconnect();
});
