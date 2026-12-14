const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');

function createDatabase() {
  const db = new DatabaseSync(':memory:');
  db.exec('PRAGMA foreign_keys = ON');
  for (const migration of ['20261213000000_create_users_table/migration.sql', '20261213001000_create_categories_table/migration.sql', '20261213002000_create_todos_table/migration.sql']) db.exec(fs.readFileSync(path.join(__dirname, '../prisma/migrations', migration), 'utf8'));
  db.prepare('INSERT INTO users (id, email, password_hash) VALUES (?, ?, ?)').run('user-1', 'a@example.com', 'hash');
  db.prepare('INSERT INTO categories (id, user_id, name) VALUES (?, ?, ?)').run('cat-1', 'user-1', '업무');
  return db;
}

test('TODO 생성 시 기본값과 선택 필드가 적용된다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO todos (id, user_id, title) VALUES (?, ?, ?)').run('todo-1', 'user-1', '작업');
    const todo = db.prepare('SELECT * FROM todos').get();
    assert.equal(todo.title, '작업'); assert.equal(todo.is_completed, 0); assert.equal(todo.priority, 'MEDIUM');
    assert.equal(todo.description, null); assert.equal(todo.due_date, null); assert.equal(todo.deleted_at, null);
    assert.ok(todo.created_at); assert.ok(todo.updated_at);
  } finally { db.close(); }
});

test('제목과 사용자 외래키를 필수로 강제한다', () => {
  const db = createDatabase();
  try {
    assert.throws(() => db.prepare('INSERT INTO todos (id, user_id, title) VALUES (?, ?, ?)').run('t1', 'user-1', null), /NOT NULL/);
    assert.throws(() => db.prepare('INSERT INTO todos (id, user_id, title) VALUES (?, ?, ?)').run('t2', 'missing', '작업'), /FOREIGN KEY/);
  } finally { db.close(); }
});

test('우선순위는 LOW, MEDIUM, HIGH만 허용한다', () => {
  const db = createDatabase();
  try {
    const insert = db.prepare('INSERT INTO todos (id, user_id, title, priority) VALUES (?, ?, ?, ?)');
    for (const [i, priority] of ['LOW', 'MEDIUM', 'HIGH'].entries()) insert.run(`valid-${i}`, 'user-1', '유효', priority);
    assert.throws(() => insert.run('invalid', 'user-1', '오류', 'URGENT'), /CHECK constraint failed/);
  } finally { db.close(); }
});

test('카테고리 삭제 시 TODO의 category_id만 NULL로 설정된다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO todos (id, user_id, title, category_id) VALUES (?, ?, ?, ?)').run('todo-1', 'user-1', '작업', 'cat-1');
    db.prepare('DELETE FROM categories WHERE id = ?').run('cat-1');
    assert.equal(db.prepare('SELECT category_id FROM todos WHERE id = ?').get('todo-1').category_id, null);
  } finally { db.close(); }
});

test('사용자 삭제 시 TODO가 연쇄 삭제되고 소프트 삭제 행은 유지된다', () => {
  const db = createDatabase();
  try {
    db.prepare('INSERT INTO todos (id, user_id, title, deleted_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)').run('todo-1', 'user-1', '삭제됨');
    assert.equal(db.prepare('SELECT count(*) AS count FROM todos').get().count, 1);
    db.prepare('DELETE FROM users WHERE id = ?').run('user-1');
    assert.equal(db.prepare('SELECT count(*) AS count FROM todos').get().count, 0);
  } finally { db.close(); }
});

test('TODO 조회 및 정렬에 필요한 인덱스가 생성된다', () => {
  const db = createDatabase();
  try {
    const names = db.prepare("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'todos'").all().map(row => row.name);
    for (const name of ['idx_todos_user_completed', 'idx_todos_due_date', 'idx_todos_category', 'idx_todos_priority', 'idx_todos_user_due']) assert.ok(names.includes(name), name);
  } finally { db.close(); }
});
