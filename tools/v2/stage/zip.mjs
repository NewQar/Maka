// Squeezes the packed v2 garment files for the web (EXT_meshopt_compression, no visible change): node tools/v2/stage/zip.mjs
// Run after pack.py. Needs: npm i @gltf-transform/core @gltf-transform/extensions meshoptimizer (in any folder, NODE_DIR=that folder).
// To edit a squeezed file in Python, open it first with:  node tools/v2/stage/zip.mjs --open in.glb out.glb
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
const req = createRequire(path.join(process.env.NODE_DIR || process.cwd(), 'x.js')), imp = n => import(pathToFileURL(req.resolve(n)));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression } = await imp('@gltf-transform/extensions'), { MeshoptEncoder, MeshoptDecoder } = await imp('meshoptimizer');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }).setVertexLayout('separate');
const names = d => d.getRoot().listExtensionsUsed().map(e => e.extensionName);
if (process.argv[2] === '--open') { const d = await io.read(process.argv[3]); d.getRoot().listExtensionsUsed().filter(e => e.extensionName === 'EXT_meshopt_compression').forEach(e => e.dispose()); await io.write(process.argv[4], d); process.exit(); }
const pub = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../../public/models'), dir = path.join(pub, 'v2');
let a = 0, b = 0;
for (const f of [...fs.readdirSync(dir).filter(f => f.endsWith('.glb')).map(f => path.join(dir, f)), ...['rigged', 'petite'].map(k => { const o = path.join(pub, `mannequin-${k}.min.glb`); fs.copyFileSync(path.join(pub, `mannequin-${k}.glb`), o); return o; })]) {
  const s = fs.statSync(f).size, d = await io.read(f); a += s; if (names(d).includes('EXT_meshopt_compression')) { b += s; continue; }
  for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {   // order the triangles and points so they squeeze well; the shape is untouched
    const ix = p.getIndices(); if (!ix) continue; const n = p.getAttribute('POSITION').getCount(), I = new Uint32Array(ix.getArray()), [map, u] = MeshoptEncoder.reorderMesh(I, true, false);
    if (p.listAttributes().some(x => x.listParents().filter(q => q.propertyType === 'Primitive').length > 1)) { console.warn('shared points, order kept', f); continue; }
    ix.setArray(u < 65535 ? new Uint16Array(I) : I);
    for (const at of p.listAttributes()) { const s0 = at.getArray(), k = at.getElementSize(), o = new s0.constructor(u * k); for (let i = 0; i < n; i++) if (map[i] < u) for (let c = 0; c < k; c++) o[map[i] * k + c] = s0[i * k + c]; at.setArray(o); }
  }
  d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const z = await io.writeBinary(d); if (z.length < s) { fs.writeFileSync(f, z); b += z.length; } else b += s;
}
console.log((a / 1e6).toFixed(1), 'MB ->', (b / 1e6).toFixed(1), 'MB');
