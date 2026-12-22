// node --test: the one-time label look update keeps admin edits and deletions
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'maka-'));
process.env.DATABASE_PATH = path.join(dir, 'maka.db');
delete process.env.TURSO_DATABASE_URL; delete process.env.VERCEL_ENV;
const { seed, row, run } = await import('../db.js');

test('label look update keeps what the admin changed', async () => {
  await seed();
  // put the database back to how it was before the update, then make admin changes
  await run("DELETE FROM meta WHERE k = 'labels_look_v1'");
  const cap = JSON.parse((await row('SELECT data FROM products WHERE id = ?', 'tcc-klf')).data);
  cap.price = 199; cap.style = 'cap'; cap.colors = cap.colors.map(({ pattern, ...c }) => c).slice(0, 2); cap.colors[1].soldOut = true; delete cap.patternCm;
  await run('UPDATE products SET data = ? WHERE id = ?', JSON.stringify(cap), 'tcc-klf');
  await run('DELETE FROM products WHERE id = ?', 'ftmd-seersucker-shorts');

  await seed();

  const after = JSON.parse((await row('SELECT data FROM products WHERE id = ?', 'tcc-klf')).data);
  assert.equal(after.price, 199, 'admin price kept');
  assert.equal(after.colors.length, 2, 'admin colour list kept');
  assert.equal(after.colors[1].soldOut, true, 'admin sold-out mark kept');
  assert.ok(after.colors[0].pattern && after.colors[1].pattern, 'pinstripe patterns added');
  assert.equal(after.style, 'fitted'); assert.equal(after.patternCm, 10);
  assert.equal(await row('SELECT id FROM products WHERE id = ?', 'ftmd-seersucker-shorts'), undefined, 'deleted piece stays deleted');
  assert.ok(await row("SELECT v FROM meta WHERE k = 'labels_look_v1'"));
  assert.ok(await row('SELECT id FROM images WHERE id = ?', '630c62f971324bd1d54712ef'), 'pattern pictures added');
});

test('Double Sleeve Tee moves to the long-sleeve tee unless the admin changed its shape', async () => {
  await run("DELETE FROM meta WHERE k = 'lstee_v1'");
  const d = JSON.parse((await row('SELECT data FROM products WHERE id = ?', 'svg-double-sleeve')).data);
  d.style = 'tee'; d.price = 199; d.desc = 'My own words.'; await run('UPDATE products SET data = ? WHERE id = ?', JSON.stringify(d), 'svg-double-sleeve');
  await seed();
  const a = JSON.parse((await row('SELECT data FROM products WHERE id = ?', 'svg-double-sleeve')).data);
  assert.equal(a.style, 'lstee'); assert.equal(a.price, 199, 'admin price kept'); assert.equal(a.desc, 'My own words.', 'admin description kept');
  await run("DELETE FROM meta WHERE k = 'lstee_v1'");
  a.style = 'longsleeve'; await run('UPDATE products SET data = ? WHERE id = ?', JSON.stringify(a), 'svg-double-sleeve');
  await seed();
  assert.equal(JSON.parse((await row('SELECT data FROM products WHERE id = ?', 'svg-double-sleeve')).data).style, 'longsleeve', 'admin shape kept');
  // the old starting note (from before this shape existed) is replaced with the new one
  await run("DELETE FROM meta WHERE k = 'lstee_v1'");
  a.style = 'tee'; a.desc = 'MAKA has no long-sleeve tee shape yet, so the picture shows the boxy body.'; await run('UPDATE products SET data = ? WHERE id = ?', JSON.stringify(a), 'svg-double-sleeve');
  await seed();
  assert.match(JSON.parse((await row('SELECT data FROM products WHERE id = ?', 'svg-double-sleeve')).data).desc, /long-sleeve cut/);
});
