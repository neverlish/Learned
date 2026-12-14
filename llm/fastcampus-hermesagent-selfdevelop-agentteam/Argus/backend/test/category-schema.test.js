const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');

function createDatabase() {
  const db = new DatabaseSync(':memory:');
  db.exec('PRAGMA foreign_keys = ON');
  db.exec(fs.readFileSync(path.join(__dirname, '../prisma/migrations/20261213000000_create_users_table/migration.sql'), 'utf8'));
  db.exec(fs.readFileSync(path.join(__dirname, '../prisma/migrations/20261213001000_create_categories_table/migration.sql'), 'utf8'));
  db.exec(fs.readFileSync(path.join(__dirname, '../prisma/migrations/20261213003000_active_category_name_unique/migration.sql'), 'utf8'));
  db.prepare('INSERT INTO users (id, email, password_hash) VALUES (?, ?, ?)').run('user-1', 'a@example.com', 'hash');
  return db;
}

test('카테고리 생성 시 선택 필드와 생성·수정 일시 기본값이 적용된다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-1', 'user-1', '업무');
    const category = db.prepare('SELECT * FROM categories').get();
    assert.equal(category.id, 'cat-1');
    assert.equal(category.name, '업무');
    assert.equal(category.color, null);
    assert.equal(category.deleted_at, null);
    assert.ok(category.created_at);
    assert.ok(category.updated_at);
  } finally { db.close(); }
});

test('색상은 #RRGGBB 형식 또는 NULL만 허용한다', () => {
  const db = createDatabase();
  try {
    const insert = db.prepare('INSERT INTO categories (id, user_id, name, color) VALUES (?, ?, ?, ?)');
    insert.run('cat-valid', 'user-1', '유효 색상', '#a1B2c3');
    insert.run('cat-null', 'user-1', '색상 없음', null);
    assert.equal(db.prepare('SELECT color FROM categories WHERE id = ?').get('cat-valid').color, '#a1B2c3');
    assert.equal(db.prepare('SELECT color FROM categories WHERE id = ?').get('cat-null').color, null);
    for (const color of ['red', '', '#12345', '#1234567', '#12G456']) {
      assert.throws(() => insert.run(`cat-invalid-${color}`, 'user-1', `잘못된 색상 ${color}`, color), /CHECK constraint failed/);
    }
  } finally { db.close(); }
});

test('카테고리 필수값과 사용자 외래키를 강제한다', () => {
  const db = createDatabase();
  try {
    assert.throws(() => db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-1', 'missing-user', '업무'), /FOREIGN KEY/);
    assert.throws(() => db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-2', 'user-1', null), /NOT NULL/);
  } finally { db.close(); }
});

test('사용자별 이름 중복은 차단하고 다른 사용자는 같은 이름을 사용할 수 있다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-1', 'user-1', '업무');
    assert.throws(() => db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-2', 'user-1', '업무'), /UNIQUE/);
    db.prepare('UPDATE categories SET deleted_at = CURRENT_TIMESTAMP WHERE id = ?').run('cat-1');
    db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-2', 'user-1', '업무');
    assert.throws(() => db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-3', 'user-1', '업무'), /UNIQUE/);
    db.prepare('INSERT INTO users (id, email, password_hash) VALUES (?, ?, ?)').run('user-2', 'b@example.com', 'hash');
    db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-4', 'user-2', '업무');
  } finally { db.close(); }
});

test('사용자 삭제 시 해당 사용자 카테고리만 연쇄 삭제된다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-1', 'user-1', '업무');
    db.prepare('DELETE FROM users WHERE id = ?').run('user-1');
    assert.equal(db.prepare('SELECT count(*) AS count FROM categories').get().count, 0);
  } finally { db.close(); }
});

test('요구된 카테고리 인덱스가 생성된다', () => {
  const db = createDatabase();
  try {
    const names = db.prepare("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'categories'").all().map(row => row.name);
    assert.ok(names.includes('idx_categories_user_name'));
    const activeNameIndex = db.prepare("PRAGMA index_list('categories')").all().find(index => index.name === 'idx_categories_user_name_active');
    assert.equal(activeNameIndex?.unique, 1);
    assert.ok(names.includes('idx_categories_user'));
  } finally { db.close(); }
});
