const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');

function createDatabase() {
  const db = new DatabaseSync(':memory:');
  db.exec('PRAGMA foreign_keys = ON');
  db.exec(fs.readFileSync(path.join(__dirname, '../prisma/migrations/20261213000000_create_users_table/migration.sql'), 'utf8'));
  return db;
}

test('사용자 생성 시 UUID와 기본 계정 상태 및 일시가 설정된다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO users (id, email, password_hash) VALUES (?, ?, ?)').run('user-1', 'a@example.com', 'bcrypt-hash');
    const user = db.prepare('SELECT * FROM users').get();
    assert.equal(user.id, 'user-1');
    assert.equal(user.account_status, 'ACTIVE');
    assert.equal(user.password_hash, 'bcrypt-hash');
    assert.ok(user.created_at);
    assert.ok(user.updated_at);
  } finally { db.close(); }
});

test('이메일과 사용자명 중복은 거부된다', () => {
  const db = createDatabase();
  try {
    const insert = db.prepare('INSERT INTO users (id, email, password_hash, username) VALUES (?, ?, ?, ?)');
    insert.run('user-1', 'a@example.com', 'hash', 'alice');
    assert.throws(() => insert.run('user-2', 'a@example.com', 'hash2', 'bob'), /UNIQUE/);
    assert.throws(() => insert.run('user-3', 'b@example.com', 'hash2', 'alice'), /UNIQUE/);
  } finally { db.close(); }
});

test('필수값 누락과 허용되지 않은 계정 상태는 거부된다', () => {
  const db = createDatabase();
  try {
    assert.throws(() => db.prepare('INSERT INTO users (id, email, password_hash) VALUES (?, ?, ?)').run('user-1', null, 'hash'), /NOT NULL/);
    assert.throws(() => db.prepare('INSERT INTO users (id, email, password_hash, account_status) VALUES (?, ?, ?, ?)').run('user-2', 'a@example.com', 'hash', 'UNKNOWN'), /CHECK/);
  } finally { db.close(); }
});

test('이메일 및 계정 상태 인덱스가 생성된다', () => {
  const db = createDatabase();
  try {
    const names = db.prepare("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'users'").all().map(row => row.name);
    assert.ok(names.includes('idx_users_email'));
    assert.ok(names.includes('idx_users_status'));
    assert.ok(names.includes('idx_users_email_status'));
  } finally { db.close(); }
});
