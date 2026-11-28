// Database: one SQLite file holds users, sessions, labels, pieces and every uploaded image.
import { DatabaseSync } from 'node:sqlite';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const file = process.env.DATABASE_PATH || path.join(process.cwd(), 'data', 'maka.db');
fs.mkdirSync(path.dirname(file), { recursive: true });
export const db = new DatabaseSync(file);
db.exec(`
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL COLLATE NOCASE, name TEXT,
  pass TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'editor', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS brands (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0, updated_at TEXT);
CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0, updated_at TEXT, updated_by INTEGER);
CREATE TABLE IF NOT EXISTS images (
  id TEXT PRIMARY KEY, mime TEXT NOT NULL, bytes BLOB NOT NULL, width INTEGER, height INTEGER,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, created_by INTEGER);
`);

/* ---------- passwords (scrypt, built into Node) ---------- */
export function hashPassword(pw) {
  const salt = crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(pw, salt, 64).toString('hex');
  return `scrypt$${salt}$${hash}`;
}
export function checkPassword(pw, stored) {
  const [kind, salt, hash] = String(stored).split('$');
  if (kind !== 'scrypt' || !salt || !hash) return false;
  const a = Buffer.from(hash, 'hex'), b = crypto.scryptSync(pw, salt, 64);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
export function createUser({ email, name = '', password, role = 'editor' }) {
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email || '')) throw new Error('Enter a valid email address.');
  if (!password || password.length < 10) throw new Error('Passwords need at least 10 characters.');
  if (!['admin', 'editor'].includes(role)) throw new Error('Role must be admin or editor.');
  const r = db.prepare('INSERT INTO users (email, name, pass, role) VALUES (?, ?, ?, ?)').run(email.trim(), name.trim(), hashPassword(password), role);
  return Number(r.lastInsertRowid);
}

/* ---------- first run: load the starting catalogue from public/data.js ---------- */
export async function seed() {
  const n = db.prepare('SELECT COUNT(*) AS n FROM products').get().n;
  if (!n) {
    const data = await import('./public/data.js');
    const ins = db.prepare('INSERT INTO products (id, data, sort, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)');
    data.PRODUCTS.forEach((p, i) => {
      const { id, ...rest } = p;
      rest.colors = p.colors.map(([name, hex, so]) => ({ name, hex, soldOut: !!so }));
      ins.run(id, JSON.stringify(rest), i);
    });
    const insB = db.prepare('INSERT OR IGNORE INTO brands (id, data, sort, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)');
    data.BRANDS.forEach((b, i) => { const { id, ...rest } = b; insB.run(id, JSON.stringify(rest), i); });
    console.log(`Loaded ${data.PRODUCTS.length} pieces and ${data.BRANDS.length} labels into the database.`);
  }
  const users = db.prepare('SELECT COUNT(*) AS n FROM users').get().n;
  if (!users && process.env.ADMIN_EMAIL && process.env.ADMIN_PASSWORD) {
    createUser({ email: process.env.ADMIN_EMAIL, name: process.env.ADMIN_NAME || 'Admin', password: process.env.ADMIN_PASSWORD, role: 'admin' });
    console.log(`Created admin account for ${process.env.ADMIN_EMAIL}. You can remove ADMIN_PASSWORD from the environment now.`);
  } else if (!users) {
    console.log('No accounts yet. Set ADMIN_EMAIL and ADMIN_PASSWORD and restart, or run: npm run create-admin -- you@example.com "a long password"');
  }
}
