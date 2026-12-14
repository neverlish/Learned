const express = require('express');
const { rateLimit } = require('express-rate-limit');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');

const CATEGORY_COLOR_RE = /^#[0-9A-Fa-f]{6}$/;

const SALT_ROUNDS = 12;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const safeLogger = { info() {}, warn() {}, error() {} };

function createApp({ prisma, logger = safeLogger } = {}) {
  if (!prisma?.user) throw new TypeError('prisma.user is required');
  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: '16kb', strict: true }));
  const limiter = rateLimit({ windowMs: 60_000, limit: 5, standardHeaders: 'draft-8', legacyHeaders: false, message: { success: false, message: '회원가입 시도가 너무 많습니다. 잠시 후 다시 시도해주세요.', errorCode: 'RATE_LIMITED' } });

  app.post('/api/auth/register', limiter, async (req, res) => {
    const ip = req.ip;
    const { email, password, username } = req.body || {};
    logger.info({ event: '회원가입 시도', email, ip });
    if (typeof email !== 'string' || typeof password !== 'string' || (username !== undefined && username !== null && typeof username !== 'string')) {
      logger.warn({ event: '회원가입 실패', reason: 'VALIDATION_ERROR', ip });
      return res.status(400).json({ success: false, message: '이메일과 비밀번호를 입력해주세요.', errorCode: 'VALIDATION_ERROR' });
    }
    if (!EMAIL_RE.test(email) || email.length > 254) {
      logger.warn({ event: '회원가입 실패', reason: 'EMAIL_INVALID', ip });
      return res.status(400).json({ success: false, message: '잘못된 이메일 형식입니다.', errorCode: 'EMAIL_INVALID' });
    }
    if (password.length < 8 || password.length > 128 || !/[a-z]/.test(password) || !/[A-Z]/.test(password) || !/[0-9]/.test(password)) {
      logger.warn({ event: '회원가입 실패', reason: 'PASSWORD_WEAK', ip });
      return res.status(400).json({ success: false, message: '비밀번호는 8자 이상 128자 이하이며 영문 대소문자와 숫자를 포함해야 합니다.', errorCode: 'PASSWORD_WEAK' });
    }
    if (username !== undefined && username !== null && (username.trim().length === 0 || username.length > 100)) {
      logger.warn({ event: '회원가입 실패', reason: 'VALIDATION_ERROR', ip });
      return res.status(400).json({ success: false, message: '닉네임 형식이 올바르지 않습니다.', errorCode: 'VALIDATION_ERROR' });
    }
    try {
      const existing = await prisma.user.findUnique({ where: { email } });
      if (existing) {
        logger.warn({ event: '이메일 중복 시도', email, ip });
        return res.status(400).json({ success: false, message: '이미 사용 중인 이메일입니다.', errorCode: 'EMAIL_DUPLICATE' });
      }
      if (username) {
        const nameOwner = await prisma.user.findUnique({ where: { username } });
        if (nameOwner) return res.status(400).json({ success: false, message: '이미 사용 중인 닉네임입니다.', errorCode: 'USERNAME_DUPLICATE' });
      }
      const passwordHash = await bcrypt.hash(password, SALT_ROUNDS);
      const user = await prisma.user.create({ data: { email, passwordHash, username: username || null, accountStatus: 'ACTIVE' }, select: { id: true, email: true, username: true, accountStatus: true } });
      logger.info({ event: '회원가입 성공', userId: user.id, ip });
      return res.status(201).json({ success: true, message: '회원가입이 완료되었습니다.', data: { user } });
    } catch (error) {
      if (error?.code === 'P2002') {
        const field = error.meta?.target;
        const isUsername = Array.isArray(field) ? field.includes('username') : String(field).includes('username');
        const errorCode = isUsername ? 'USERNAME_DUPLICATE' : 'EMAIL_DUPLICATE';
        logger.warn({ event: '회원가입 실패', reason: errorCode, ip });
        return res.status(400).json({ success: false, message: isUsername ? '이미 사용 중인 닉네임입니다.' : '이미 사용 중인 이메일입니다.', errorCode });
      }
      logger.error({ event: '회원가입 실패', reason: 'INTERNAL_ERROR', ip });
      return res.status(500).json({ success: false, message: '서버 내부 오류가 발생했습니다.', errorCode: 'INTERNAL_ERROR' });
    }
  });
  const loginLimiter = rateLimit({ windowMs: 60_000, limit: 5, standardHeaders: 'draft-8', legacyHeaders: false, message: { success: false, message: '로그인 시도가 너무 많습니다. 잠시 후 다시 시도해주세요.', errorCode: 'TOO_MANY_ATTEMPTS' } });
  app.post('/api/auth/login', loginLimiter, async (req, res) => {
    const ip = req.ip;
    const { email, password } = req.body || {};
    logger.info({ event: '로그인 시도', email, ip, userAgent: req.get('user-agent') });
    if (typeof email !== 'string' || !email || typeof password !== 'string' || !password) {
      logger.warn({ event: '로그인 실패', reason: 'VALIDATION_ERROR', ip });
      return res.status(400).json({ success: false, message: '이메일과 비밀번호를 입력해주세요.', errorCode: 'VALIDATION_ERROR' });
    }
    try {
      const user = await prisma.user.findUnique({ where: { email } });
      if (!user) {
        logger.warn({ event: '로그인 실패', email, ip, reason: 'INVALID_CREDENTIALS' });
        return res.status(401).json({ success: false, message: '이메일 또는 비밀번호가 올바르지 않습니다.', errorCode: 'INVALID_CREDENTIALS' });
      }
      if (user.deletedAt || user.accountStatus === 'DELETED') {
        logger.warn({ event: '로그인 실패', email, ip, reason: 'ACCOUNT_DELETED' });
        return res.status(403).json({ success: false, message: '접근할 수 없는 계정입니다.', errorCode: 'ACCOUNT_DELETED' });
      }
      if (user.accountStatus === 'SUSPENDED') {
        logger.warn({ event: '로그인 실패', email, ip, reason: 'ACCOUNT_SUSPENDED' });
        return res.status(403).json({ success: false, message: '접근할 수 없는 계정입니다.', errorCode: 'ACCOUNT_SUSPENDED' });
      }
      if (user.accountStatus !== 'ACTIVE') {
        logger.warn({ event: '로그인 실패', email, ip, reason: 'ACCOUNT_INACTIVE' });
        return res.status(403).json({ success: false, message: '접근할 수 없는 계정입니다.', errorCode: 'ACCOUNT_INACTIVE' });
      }
      if (!await bcrypt.compare(password, user.passwordHash)) {
        logger.warn({ event: '로그인 실패', email, ip, reason: 'INVALID_CREDENTIALS' });
        return res.status(401).json({ success: false, message: '이메일 또는 비밀번호가 올바르지 않습니다.', errorCode: 'INVALID_CREDENTIALS' });
      }
      const secret = process.env.JWT_SECRET;
      const refreshSecret = process.env.JWT_REFRESH_SECRET;
      if (!secret || !refreshSecret) throw new Error('JWT secrets are not configured');
      const accessToken = jwt.sign({ email: user.email, type: 'access' }, secret, { subject: user.id, expiresIn: '15m' });
      const refreshToken = jwt.sign({ type: 'refresh' }, refreshSecret, { subject: user.id, expiresIn: '7d' });
      await prisma.user.update({ where: { id: user.id }, data: { lastLoginAt: new Date() } });
      res.cookie('refreshToken', refreshToken, { httpOnly: true, secure: process.env.NODE_ENV === 'production', sameSite: 'strict', path: '/api/auth', maxAge: 7 * 24 * 60 * 60 * 1000 });
      logger.info({ event: '로그인 성공', userId: user.id, ip });
      return res.status(200).json({ success: true, message: '로그인이 완료되었습니다.', data: { user: { id: user.id, email: user.email, username: user.username }, tokens: { accessToken, expiresIn: 900 } } });
    } catch (error) {
      logger.error({ event: '로그인 실패', reason: 'INTERNAL_ERROR', ip });
      return res.status(500).json({ success: false, message: '서버 내부 오류가 발생했습니다.', errorCode: 'INTERNAL_ERROR' });
    }
  });
  const authenticateAccess = (req, res, next) => {
    const authorization = req.get('authorization') || '';
    const match = authorization.match(/^Bearer\s+(.+)$/i);
    if (!match) return res.status(401).json({ success: false, message: '인증이 필요합니다.', errorCode: 'UNAUTHORIZED' });
    try {
      const secret = process.env.JWT_SECRET;
      if (!secret) throw new Error('JWT secret is not configured');
      const payload = jwt.verify(match[1], secret);
      if (payload.type !== 'access' || typeof payload.sub !== 'string' || !payload.sub) throw new Error('Invalid access token');
      req.userId = payload.sub;
      return next();
    } catch {
      return res.status(401).json({ success: false, message: '유효하지 않은 토큰입니다.', errorCode: 'UNAUTHORIZED' });
    }
  };
  const categoryError = (res, status, errorCode, message) => res.status(status).json({ success: false, message, errorCode });
  const categoryInput = (body, creating) => {
    if (!body || typeof body !== 'object' || Array.isArray(body)) return { error: 'VALIDATION_ERROR' };
    const allowed = new Set(['name', 'color']);
    if (Object.keys(body).some(key => !allowed.has(key))) return { error: 'VALIDATION_ERROR' };
    if (creating && (typeof body.name !== 'string' || !body.name.trim())) return { error: 'VALIDATION_ERROR' };
    if (!creating && body.name !== undefined && (typeof body.name !== 'string' || !body.name.trim())) return { error: 'VALIDATION_ERROR' };
    if (body.color !== undefined && body.color !== null && (typeof body.color !== 'string' || !CATEGORY_COLOR_RE.test(body.color))) return { error: 'INVALID_COLOR' };
    return { data: { ...(body.name !== undefined ? { name: body.name.trim() } : {}), ...(body.color !== undefined ? { color: body.color } : {}) } };
  };
  app.post('/api/categories', authenticateAccess, async (req, res) => {
    const input = categoryInput(req.body, true);
    if (input.error) return categoryError(res, 400, input.error, input.error === 'INVALID_COLOR' ? '잘못된 색상 코드입니다.' : '카테고리 이름을 입력해주세요.');
    try {
      const category = await prisma.category.create({ data: { userId: req.userId, name: input.data.name, color: input.data.color ?? null } });
      return res.status(201).json({ success: true, message: '카테고리가 생성되었습니다.', data: { category: { id: category.id, name: category.name, color: category.color } } });
    } catch (error) {
      if (error?.code === 'P2002') return categoryError(res, 400, 'NAME_DUPLICATE', '이미 사용 중인 카테고리 이름입니다.');
      logger.error({ event: '카테고리 생성 실패', reason: 'INTERNAL_ERROR', userId: req.userId });
      return categoryError(res, 500, 'INTERNAL_ERROR', '서버 내부 오류가 발생했습니다.');
    }
  });
  app.get('/api/categories', authenticateAccess, async (req, res) => {
    try {
      const categories = await prisma.category.findMany({
        where: { userId: req.userId, deletedAt: null },
        include: { _count: { select: { todos: { where: { deletedAt: null } } } } },
        orderBy: { createdAt: 'asc' }
      });
      return res.json({ success: true, data: { categories: categories.map(({ id, name, color, _count }) => ({ id, name, color, todoCount: _count.todos })) } });
    } catch (error) {
      logger.error({ event: '카테고리 조회 실패', reason: 'INTERNAL_ERROR', userId: req.userId });
      return categoryError(res, 500, 'INTERNAL_ERROR', '서버 내부 오류가 발생했습니다.');
    }
  });
  app.put('/api/categories/:id', authenticateAccess, async (req, res) => {
    const input = categoryInput(req.body, false);
    if (input.error || Object.keys(input.data || {}).length === 0) return categoryError(res, 400, input.error || 'VALIDATION_ERROR', input.error === 'INVALID_COLOR' ? '잘못된 색상 코드입니다.' : '수정할 항목을 입력해주세요.');
    try {
      const category = await prisma.category.findFirst({ where: { id: req.params.id, deletedAt: null } });
      if (!category) return categoryError(res, 404, 'CATEGORY_NOT_FOUND', '카테고리를 찾을 수 없습니다.');
      if (category.userId !== req.userId) return categoryError(res, 403, 'FORBIDDEN', '접근 권한이 없습니다.');
      const updated = await prisma.category.update({ where: { id: category.id }, data: input.data, select: { id: true, name: true, color: true } });
      return res.json({ success: true, message: '카테고리가 수정되었습니다.', data: { category: updated } });
    } catch (error) {
      if (error?.code === 'P2002') return categoryError(res, 400, 'NAME_DUPLICATE', '이미 사용 중인 카테고리 이름입니다.');
      logger.error({ event: '카테고리 수정 실패', reason: 'INTERNAL_ERROR', userId: req.userId });
      return categoryError(res, 500, 'INTERNAL_ERROR', '서버 내부 오류가 발생했습니다.');
    }
  });
  app.delete('/api/categories/:id', authenticateAccess, async (req, res) => {
    try {
      const category = await prisma.category.findFirst({ where: { id: req.params.id, deletedAt: null } });
      if (!category) return categoryError(res, 404, 'CATEGORY_NOT_FOUND', '카테고리를 찾을 수 없습니다.');
      if (category.userId !== req.userId) return categoryError(res, 403, 'FORBIDDEN', '접근 권한이 없습니다.');
      await prisma.$transaction([
        prisma.todo.updateMany({ where: { categoryId: category.id }, data: { categoryId: null } }),
        prisma.category.update({ where: { id: category.id }, data: { deletedAt: new Date() } })
      ]);
      return res.json({ success: true, message: '카테고리가 삭제되었습니다.' });
    } catch (error) {
      logger.error({ event: '카테고리 삭제 실패', reason: 'INTERNAL_ERROR', userId: req.userId });
      return categoryError(res, 500, 'INTERNAL_ERROR', '서버 내부 오류가 발생했습니다.');
    }
  });
  app.use((error, req, res, next) => {
    if (res.headersSent) return next(error);
    const status = error instanceof SyntaxError || error.type === 'entity.too.large' ? 400 : 500;
    return res.status(status).json({ success: false, message: '요청을 처리할 수 없습니다.', errorCode: status === 400 ? 'VALIDATION_ERROR' : 'INTERNAL_ERROR' });
  });
  return app;
}

module.exports = { createApp, SALT_ROUNDS };
