// Move very thin triangles of lightmapped meshes (cornices, reveals, panel edges) into their own
// primitives with material "<name>__thin": the viewer lights those from the probe instead of the lightmap,
// because narrow lightmap islands bake as streaks.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const [inp, out, thrArg, groupsArg] = process.argv.slice(2);
const THR = parseFloat(thrArg || '0.13');
const doc = await io.read(inp);
const root = doc.getRoot();
const GROUPS = groupsArg ? groupsArg.split(',') : ['LM_SHELL', 'LM_MISC', 'LM_KITCHEN', 'LM_EXT'];
const thinMats = {};
let moved = 0, total = 0;
const P = [0, 0, 0].map(() => [0, 0, 0]);
for (const node of root.listNodes()) {
  const mesh = node.getMesh(); if (!mesh) continue;
  const g = (node.getExtras() || {}).lmgroup; if (!GROUPS.includes(g)) continue;
  for (const prim of [...mesh.listPrimitives()]) {
    if (!prim.getAttribute('TEXCOORD_1')) continue;
    const pos = prim.getAttribute('POSITION'), idx = prim.getIndices(); const ia = idx.getArray();
    const thick = [], thin = [];
    for (let i = 0; i < ia.length; i += 3) {
      for (let k = 0; k < 3; k++) pos.getElement(ia[i + k], P[k]);
      const e = [0, 1, 2].map((k) => { const a = P[k], b = P[(k + 1) % 3]; return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); });
      const s = (e[0] + e[1] + e[2]) / 2; const area = Math.sqrt(Math.max(0, s * (s - e[0]) * (s - e[1]) * (s - e[2])));
      const h = 2 * area / Math.max(...e);
      (h < THR ? thin : thick).push(ia[i], ia[i + 1], ia[i + 2]);
    }
    total += ia.length / 3;
    if (!thin.length) continue;
    moved += thin.length / 3;
    const mname = prim.getMaterial().getName() + '__thin';
    if (!thinMats[mname]) thinMats[mname] = doc.createMaterial(mname);
    const IA = ia.constructor;
    if (!thick.length) { prim.setMaterial(thinMats[mname]); continue; }
    const p2 = prim.clone();
    p2.setIndices(doc.createAccessor().setType('SCALAR').setArray(new IA(thin)).setBuffer(idx.getBuffer()));
    p2.setMaterial(thinMats[mname]);
    prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new IA(thick)).setBuffer(idx.getBuffer()));
    mesh.addPrimitive(p2);
  }
}
await io.write(out, doc);
console.log(`moved ${moved} of ${total} lightmapped triangles to probe lighting; materials: ${Object.keys(thinMats).join(', ')}`);
