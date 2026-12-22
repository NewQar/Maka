// Database: users, sessions, labels, pieces and every uploaded image.
// Online: set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN (free Turso database).
// On your computer: nothing to set; it uses a local file at ./data/maka.db.
import { createClient } from '@libsql/client';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { PATTERNS } from './patterns.js';

const env = process.env;
let url = env.TURSO_DATABASE_URL || env.TURSO_URL || env.LIBSQL_URL;
if (!url) {
  // Vercel can't keep files, so without Turso the data only lasts until the function restarts.
  if (env.VERCEL) console.warn('TURSO_DATABASE_URL is not set: using a temporary database that will be wiped. Connect Turso to keep your data.');
  const file = env.DATABASE_PATH || (env.VERCEL ? '/tmp/maka.db' : path.join(process.cwd(), 'data', 'maka.db'));
  fs.mkdirSync(path.dirname(file), { recursive: true });
  url = 'file:' + file;
}
export const client = createClient({ url, authToken: env.TURSO_AUTH_TOKEN || env.TURSO_TOKEN || env.LIBSQL_AUTH_TOKEN });
export const remote = !url.startsWith('file:');

// small helpers: every call returns a promise
export const rows = async (sql, ...args) => (await client.execute({ sql, args })).rows;
export const row = async (sql, ...args) => (await rows(sql, ...args))[0];
export const run = (sql, ...args) => client.execute({ sql, args });

export async function setup() {
  await client.executeMultiple(`
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL COLLATE NOCASE, name TEXT,
  pass TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'editor', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS brands (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0, updated_at TEXT);
CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0, updated_at TEXT, updated_by INTEGER);
CREATE TABLE IF NOT EXISTS models (
  id TEXT PRIMARY KEY, data TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS tryon_log (
  ts INTEGER NOT NULL, ip TEXT, cached INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS nominations (
  id INTEGER PRIMARY KEY, city TEXT, label TEXT, link TEXT, note TEXT, ip TEXT, created_at INTEGER);
CREATE TABLE IF NOT EXISTS passes (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, until INTEGER NOT NULL, amount_sen INTEGER, ref TEXT, created_at INTEGER);
CREATE TABLE IF NOT EXISTS images (
  id TEXT PRIMARY KEY, mime TEXT NOT NULL, bytes BLOB NOT NULL, width INTEGER, height INTEGER,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, created_by INTEGER);
`);
  for (const col of ['user_id INTEGER', 'gid TEXT', 'via TEXT']) { try { await client.execute('ALTER TABLE tryon_log ADD COLUMN ' + col); } catch { } }
  if (!remote) await client.execute('PRAGMA journal_mode = WAL');
}

/* ---------- passwords (scrypt, built into Node) ---------- */
export function hashPassword(pw) {
  const salt = crypto.randomBytes(16).toString('hex');
  return `scrypt$${salt}$${crypto.scryptSync(pw, salt, 64).toString('hex')}`;
}
export function checkPassword(pw, stored) {
  const [kind, salt, hash] = String(stored).split('$');
  if (kind !== 'scrypt' || !salt || !hash) return false;
  const a = Buffer.from(hash, 'hex'), b = crypto.scryptSync(pw, salt, 64);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
export async function createUser({ email, name = '', password, role = 'editor' }) {
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email || '')) throw new Error('Enter a valid email address.');
  if (!password || password.length < 10) throw new Error('Passwords need at least 10 characters.');
  if (!['admin', 'editor'].includes(role)) throw new Error('Role must be admin or editor.');
  const r = await run('INSERT INTO users (email, name, pass, role) VALUES (?, ?, ?, ?)', email.trim(), String(name).trim(), hashPassword(password), role);
  return Number(r.lastInsertRowid);
}

/* ---------- first run: load the starting catalogue from public/data.js ---------- */
// data.js colours are [name, hex, soldOut?, pattern image id?]
const toColor = ([name, hex, so, pattern]) => ({ name, hex, soldOut: !!so, ...(pattern ? { pattern } : {}) });
export async function seed() {
  await setup();
  if (!Number((await row('SELECT COUNT(*) AS n FROM products')).n)) {
    const data = await import('./public/data.js');
    const stmts = data.PRODUCTS.map((p, i) => {
      const { id, ...rest } = p;
      rest.colors = p.colors.map(toColor);
      return { sql: 'INSERT INTO products (id, data, sort, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', args: [id, JSON.stringify(rest), i] };
    }).concat(data.BRANDS.map((b, i) => {
      const { id, ...rest } = b;
      return { sql: 'INSERT OR IGNORE INTO brands (id, data, sort, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', args: [id, JSON.stringify(rest), i] };
    }));
    await client.batch(stmts, 'write');
    console.log(`Loaded ${data.PRODUCTS.length} pieces and ${data.BRANDS.length} labels into the database.`);
  }
  // one-time: put the starting labels on the Kota Map (labels added later get their city in the admin)
  if (!(await row("SELECT v FROM meta WHERE k = 'kota_v1'"))) {
    const { BRANDS } = await import('./public/data.js');
    for (const b of BRANDS.filter(b => b.city)) {
      const r = await row('SELECT data FROM brands WHERE id = ?', b.id); if (!r) continue;
      const d = JSON.parse(r.data); if (!d.city) { d.city = b.city; await run('UPDATE brands SET data = ? WHERE id = ?', JSON.stringify(d), b.id); }
    }
    await run("INSERT INTO meta (k, v) VALUES ('kota_v1', '1')");
  }
  // one-time (Dec 2026): refresh the other labels' pieces to what their own shops sell now, each linked to its page.
  // MAKA's own pieces and anything added in the admin are left alone; only the old starting pieces are replaced.
  // Preview deployments share the live database, so only the live site (or your computer) runs this.
  if (process.env.VERCEL_ENV !== 'preview' && !(await row("SELECT v FROM meta WHERE k = 'labels_dec26'"))) {
    const OLD = ['tcc-klf', 'svg-astral-tee', 'svg-cargo', 'svg-jeans', 'pmc-pocket', 'pmc-rppc', 'pmc-oxford', 'pmc-cap', 'pmc-5p', 'ftmd-knee', 'ftmd-shorts', 'ftmd-raglan', 'ftmd-cord', 'nerd-tee', 'nerd-cap', 'nerd-shorts'];
    const { PRODUCTS } = await import('./public/data.js');
    const stmts = OLD.map(id => ({ sql: 'DELETE FROM products WHERE id = ?', args: [id] }));
    const base = Number((await row('SELECT COALESCE(MAX(sort), 0) AS s FROM products')).s) + 1;
    PRODUCTS.filter(p => p.brand !== 'maka').forEach((p, i) => {
      const { id, ...rest } = p; rest.colors = p.colors.map(toColor);
      stmts.push({ sql: 'INSERT OR REPLACE INTO products (id, data, sort, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', args: [id, JSON.stringify(rest), base + i] });
    });
    stmts.push({ sql: "INSERT OR IGNORE INTO meta (k, v) VALUES ('labels_dec26', '1')", args: [] });
    await client.batch(stmts, 'write');
    console.log('Refreshed the other labels\' pieces (Dec 2026).');
  }
  // the fabric patterns that the label pieces use (pinstripe, seersucker, ...), added once and never duplicated
  const want = Object.values(PATTERNS);
  const have = Number((await row(`SELECT COUNT(*) AS n FROM images WHERE id IN (${want.map(() => '?').join(',')})`, ...want.map(t => t.id))).n);
  if (have < want.length) await client.batch(want.map(t => ({ sql: 'INSERT OR IGNORE INTO images (id, mime, bytes, width, height) VALUES (?, ?, ?, 256, 256)', args: [t.id, t.mime, Buffer.from(t.b64, 'base64')] })), 'write');
  // one-time (Dec 2026): draw the label pieces closer to the real ones (cut, fabric pattern, colour).
  // Only the look changes (shape, colours, pattern size, note). Everything else an admin set stays, and a piece
  // removed in the admin stays removed. Live site only, like the step above.
  if (process.env.VERCEL_ENV !== 'preview' && !(await row("SELECT v FROM meta WHERE k = 'labels_look_v1'"))) {
    const { PRODUCTS } = await import('./public/data.js'); const stmts = [];
    for (const p of PRODUCTS.filter(p => p.brand !== 'maka')) {
      const r = await row('SELECT data FROM products WHERE id = ?', p.id); if (!r) continue;
      const d = JSON.parse(r.data);
      d.style = p.style; d.desc = p.desc; if (p.patternCm) d.patternCm = p.patternCm;
      // keep the admin's own colours and sold-out marks; add the pattern to the ones that match by name
      d.colors = (d.colors && d.colors.length ? d.colors : p.colors.map(toColor)).map(c => {
        const src = p.colors.find(x => x[0] === c.name); return src && src[3] && !c.pattern ? { ...c, pattern: src[3] } : c;
      });
      stmts.push({ sql: 'UPDATE products SET data = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?', args: [JSON.stringify(d), p.id] });
    }
    stmts.push({ sql: "INSERT OR IGNORE INTO meta (k, v) VALUES ('labels_look_v1', '1')", args: [] });
    await client.batch(stmts, 'write');
    console.log('Updated how the other labels\' pieces look (Dec 2026).');
  }
  // one-time (Dec 2026): the Double Sleeve Tee moves onto the new long-sleeve tee shape, unless the admin already
  // changed its shape. Live site only, like the steps above.
  if (process.env.VERCEL_ENV !== 'preview' && !(await row("SELECT v FROM meta WHERE k = 'lstee_v1'"))) {
    const { PRODUCTS } = await import('./public/data.js'); const src = PRODUCTS.find(p => p.id === 'svg-double-sleeve');
    const r = await row('SELECT data FROM products WHERE id = ?', 'svg-double-sleeve');
    if (src && r) { const d = JSON.parse(r.data); if (d.style === 'tee') { d.style = 'lstee'; if (/no long-sleeve tee shape yet/.test(d.desc || '')) d.desc = src.desc;   // the admin's own wording stays
      await run('UPDATE products SET data = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?', JSON.stringify(d), 'svg-double-sleeve'); } }
    await run("INSERT OR IGNORE INTO meta (k, v) VALUES ('lstee_v1', '1')");
  }
  // The admin account follows ADMIN_EMAIL / ADMIN_PASSWORD. Whenever ADMIN_PASSWORD changes on the host,
  // the account is created or its password reset to match. A password changed inside the admin stays
  // until ADMIN_PASSWORD is changed again.
  const email = (process.env.ADMIN_EMAIL || '').trim(), pw = (process.env.ADMIN_PASSWORD || '').trim();
  if (email && pw) {
    if (pw.length < 10) { console.log('ADMIN_PASSWORD is too short. Use at least 10 characters.'); return; }
    const mark = crypto.createHash('sha256').update(email.toLowerCase() + '\n' + pw).digest('hex');
    const seen = await row("SELECT v FROM meta WHERE k = 'admin_env'");
    const u = await row('SELECT id FROM users WHERE email = ?', email);
    if (!u) {
      await createUser({ email, name: process.env.ADMIN_NAME || 'Admin', password: pw, role: 'admin' });
      console.log(`Created admin account for ${email}.`);
    } else if (!seen || seen.v !== mark) {
      await run("UPDATE users SET pass = ?, role = 'admin' WHERE id = ?", hashPassword(pw), u.id);
      await run('DELETE FROM sessions WHERE user_id = ?', u.id);
      console.log(`Admin password for ${email} reset from ADMIN_PASSWORD.`);
    }
    await run("INSERT INTO meta (k, v) VALUES ('admin_env', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v", mark);
  } else if (!Number((await row('SELECT COUNT(*) AS n FROM users')).n)) {
    console.log('No accounts yet. Set ADMIN_EMAIL and ADMIN_PASSWORD and redeploy, or run: npm run create-admin -- you@example.com "a long password"');
  }
}
