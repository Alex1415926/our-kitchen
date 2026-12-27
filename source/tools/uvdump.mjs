import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import fs from 'fs';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(process.argv[2]);
const out = [];
for (const n of doc.getRoot().listNodes()) {
  const me = n.getMesh(); if (!me) continue;
  if (!n.getName().startsWith(process.argv[3])) continue;
  for (const p of me.listPrimitives()) {
    const mat = p.getMaterial()?.getName(); const uv = p.getAttribute('TEXCOORD_1'); const pos = p.getAttribute('POSITION'); const idx = p.getIndices();
    if (!uv) continue;
    const tris = []; const ia = idx.getArray();
    for (let i = 0; i < ia.length; i += 3) {
      const t = []; for (let k = 0; k < 3; k++) { const v = ia[i + k]; t.push([...uv.getElement(v, []), ...pos.getElement(v, [])]); } tris.push(t);
    }
    out.push({ node: n.getName(), mat, tris });
  }
}
fs.writeFileSync(process.argv[4], JSON.stringify(out));
console.log(out.map(o => `${o.node} ${o.mat} ${o.tris.length}`).join('\n'));
