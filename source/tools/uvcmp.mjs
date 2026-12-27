// compare TEXCOORD_1 (lightmap UVs) of meshes between two GLBs
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const [a, b] = process.argv.slice(2);
const load = async (f) => { const d = await io.read(f); const m = {}; for (const n of d.getRoot().listNodes()) { const me = n.getMesh(); if (!me) continue; const arr = []; for (const p of me.listPrimitives()) { const t = p.getAttribute('TEXCOORD_1'); if (t) arr.push(...t.getArray()); } if (arr.length) m[n.getName()] = arr; } return m; };
const A = await load(a), B = await load(b);
for (const k of Object.keys(A)) { if (!B[k]) { console.log('missing in B', k); continue; } let md = 0; const n = Math.min(A[k].length, B[k].length); for (let i = 0; i < n; i++) md = Math.max(md, Math.abs(A[k][i] - B[k][i])); console.log(k, A[k].length === B[k].length ? 'len ok' : `len ${A[k].length} vs ${B[k].length}`, 'maxdiff', md.toExponential(2)); }
