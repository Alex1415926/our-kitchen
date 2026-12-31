import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GroundedSkybox } from 'three/examples/jsm/objects/GroundedSkybox.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { CABINETS, BENCHTOPS } from './palettes.js';   // only the defaults are used now
import { DIMS, XDIMS } from './dims.js';
import { LDIMS } from './dims_laundry.js';
import { MDIMS } from './dims_master.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { Line2 } from 'three/examples/jsm/lines/Line2.js';
import { LineGeometry } from 'three/examples/jsm/lines/LineGeometry.js';

import sceneUrl from './assets/scene.glb?url';
import laundryUrl from './assets/laundry/scene.glb?url';
import masterUrl from './assets/master/scene.glb?url';
import xmasUrl from './assets/xmas/scene.glb?url';
const TEX = import.meta.glob('./assets/tex/*.{webp,jpg,png}', { eager: true, query: '?url', import: 'default' });
const LM = import.meta.glob('./assets/lm/*.webp', { eager: true, query: '?url', import: 'default' });
const LMMETA = import.meta.glob('./assets/lm/meta.json', { eager: true, import: 'default' });
const LLM = import.meta.glob('./assets/laundry/lm/*.webp', { eager: true, query: '?url', import: 'default' });
const LLMMETA = import.meta.glob('./assets/laundry/lm/meta.json', { eager: true, import: 'default' });
const MLM = import.meta.glob('./assets/master/lm/*.webp', { eager: true, query: '?url', import: 'default' });
const MLMMETA = import.meta.glob('./assets/master/lm/meta.json', { eager: true, import: 'default' });
const XLM = import.meta.glob('./assets/xmas/lm/*.webp', { eager: true, query: '?url', import: 'default' });
const XLMMETA = import.meta.glob('./assets/xmas/lm/meta.json', { eager: true, import: 'default' });
const tex = (name) => TEX[`./assets/tex/${name}`];

// ------------------------------------------------------------------ basics
const B = (x, y, z) => new THREE.Vector3(x, z, -y);          // Blender (x east, y north, z up) -> three
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
let HQ = true;
function setPixelRatio() { renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, HQ ? 1.75 : 1)); }
setPixelRatio();

const scene = new THREE.Scene();
const DOLL_BG = new THREE.Color('#e7e3dc');
scene.background = DOLL_BG;
const camera = new THREE.PerspectiveCamera(50, 1, 0.05, 400);
const maxAniso = renderer.capabilities.getMaxAnisotropy();

let needsRender = true;
const invalidate = () => { needsRender = true; };

// ------------------------------------------------------------------ the rooms
// Each room is its own baked scene (own GLB + lightmaps), with its own dollhouse, eye-level spots, measurements,
// reflection probe and exposure. The toggle at the top of the menu switches between them.
// Standing spots put the eye 1.68 m above the floor (a 1.8 m tall person); the stool and sofa spots are seated.
const ROOMS = {
  kitchen: {
    name: 'Kitchen & family', title: 'The new kitchen &amp; family room', sub: 'Rear extension &middot; concept model',
    url: sceneUrl, lm: LM, meta: Object.values(LMMETA)[0] || {}, dims: DIMS, sky: true,
    box: [[0, 9.02, 0], [8.15, 0, 3.0]], probe: [4.1, 4.4, 1.35], center: [4.1, 4.5],
    orbit: { min: 7, max: 24, minPolar: 0.12, maxPolar: 0.43 }, walk: [0.35, 7.8, 0.35, 8.7],
    exposure: { eye: 4.3, doll: 3.4, deck: 2.3 },
    spots: [['dollhouse', 'Dollhouse'], ['enter', 'Walking in'], ['sink', 'At the sink'], ['stool', 'Island stool'],
      ['dining', 'Dining table'], ['sofa', 'On the sofa'], ['deck', 'From the deck']],
    views: {
      dollhouse: { pos: B(-4.2, -5.6, 10.8), target: B(4.0, 4.4, 0.4), fov: 45 },
      enter: { pos: B(7.95, 4.92, 1.68), target: B(2.6, 3.4, 1.2), fov: 64 },
      sink: { pos: B(5.62, 1.02, 1.68), target: B(0.6, 5.0, 1.2), fov: 62 },
      stool: { pos: B(4.51, 2.86, 1.24), target: B(5.9, 0.0, 1.32), fov: 64 },
      dining: { pos: B(1.2, 4.05, 1.68), target: B(5.6, 0.9, 0.95), fov: 62 },
      sofa: { pos: B(5.0, 5.6, 1.12), target: B(4.1, 9.0, 1.25), fov: 64 },   // the L-sofa's corner seat, watching the TV
      deck: { pos: B(-2.05, 5.7, 1.68), target: B(6.0, 3.0, 1.1), fov: 62 },
    },
  },
  laundry: {
    name: 'Bath & laundry', title: 'The new bath &amp; laundry', sub: 'Shower, vanity &amp; laundry &middot; concept model',
    url: laundryUrl, lm: LLM, meta: Object.values(LLMMETA)[0] || {}, dims: LDIMS, sky: false,
    box: [[7.89, 3.62, 0], [9.987, 0, 3.0]], probe: [8.94, 1.85, 1.45], center: [8.94, 1.81],
    orbit: { min: 4, max: 12, minPolar: 0.06, maxPolar: 0.40 }, walk: [8.1, 9.75, 0.25, 3.4],
    exposure: { eye: 2.2, doll: 2.0 },
    // small room, seen close up: lightly tinted shower glass so the panels read as glass, brushed (rougher) stainless tub
    tweak: () => {
      for (const m of copiesOf('M_Glass', 'laundry')) {
        m.blending = THREE.NormalBlending; m.color.set('#d3e2dc'); m.opacity = 0.2; m.envMapIntensity = 0.3; m.needsUpdate = true;
      }
      for (const m of copiesOf('M_Steel', 'laundry')) m.roughness = 0.45;
      for (const m of [...copiesOf('M_DoorPaint', 'laundry'), ...copiesOf('M_DoorPanel', 'laundry')]) m.envMapIntensity = 1.7;   // probe-lit (it moves): lift it to match the baked white walls
    },
    // door from the living room: hinge on the vanity (L, west) or washer (R, east) side; dir = direction the closed leaf
    // points from its hinge; max = how far it can open (the washer-side version hits the washer/dryer door at ~69 degrees)
    door: { y: 3.624, width: 0.82, hinges: { L: { x: 8.52, dir: 1, max: 90 }, R: { x: 9.34, dir: -1, max: 69 } } },
    spots: [['dollhouse', 'Dollhouse'], ['door', 'In the doorway'], ['vanity', 'At the vanity'], ['shower', 'In the shower'], ['washer', 'At the washer']],
    views: {
      dollhouse: { pos: B(5.9, -2.0, 6.9), target: B(8.94, 1.81, 0.5), fov: 45 },
      door: { pos: B(8.92, 3.30, 1.68), target: B(8.75, 0.0, 1.15), fov: 72 },
      vanity: { pos: B(9.30, 2.45, 1.68), target: B(7.89, 2.45, 1.35), fov: 70 },
      shower: { pos: B(9.75, 0.40, 1.68), target: B(7.89, 0.75, 1.45), fov: 72 },
      washer: { pos: B(8.20, 3.35, 1.68), target: B(9.987, 2.75, 0.95), fov: 72 },
    },
  },
  // upstairs: floor at 3.30 (RL 84250); the ceiling is raked to a ridge ~1.2 m in from the south wall (15 degrees to the north wall)
  master: {
    name: 'Master Bedroom', title: 'The new master bedroom', sub: 'Raked ceiling &amp; walk-in robe &middot; concept model',
    // outside: a modelled suburb (OUT_ objects) under a painted sky dome instead of the garden photo
    url: masterUrl, lm: MLM, meta: Object.values(MLMMETA)[0] || {}, dims: MDIMS, sky: false, dome: true, floorZ: 3.30,
    box: [[-0.152, 5.694, 3.30], [7.088, 1.246, 6.35]], probe: [2.7, 3.3, 4.75], center: [3.4, 4.4],
    orbit: { min: 6, max: 20, minPolar: 0.08, maxPolar: 0.40 }, walk: [0.1, 6.9, 1.45, 7.55],
    exposure: { eye: 2.4, doll: 2.1, robe: 3.3 },
    spots: [['dollhouse', 'Dollhouse'], ['door', 'From the doorway'], ['bed', 'Foot of the bed'], ['window', 'At the big window'], ['desk', 'At the desk'], ['robe', 'In the walk-in robe']],
    views: {
      dollhouse: { pos: B(-3.6, -4.4, 13.6), target: B(3.3, 4.3, 3.7), fov: 45 },
      door: { pos: B(6.85, 3.72, 4.98), target: B(0.9, 3.95, 4.35), fov: 70 },
      bed: { pos: B(1.93, 1.75, 4.98), target: B(1.93, 5.6, 4.25), fov: 66 },
      window: { pos: B(2.95, 3.35, 4.98), target: B(1.95, 1.25, 4.7), fov: 70 },
      desk: { pos: B(5.05, 3.05, 4.98), target: B(5.95, 1.30, 4.25), fov: 66 },
      robe: { pos: B(5.72, 4.72, 4.98), target: B(5.72, 7.78, 4.45), fov: 72 },
    },
  },
};
// Christmas: the same room baked again with the 4.3 m table for 14 and decorations; the lounge slides 0.85 m towards the TV.
// Not in the room toggle: the Everyday / Christmas switch swaps it with the kitchen.
ROOMS.xmas = {
  ...ROOMS.kitchen, variantOf: 'kitchen', sub: 'Christmas lunch for 14 &middot; concept model',
  url: xmasUrl, lm: XLM, meta: Object.values(XLMMETA)[0] || {}, dims: XDIMS,
  views: {
    ...ROOMS.kitchen.views,
    dining: { pos: B(1.25, 6.55, 1.68), target: B(1.6, 0.9, 0.7), fov: 62 },   // at the head of the long table
    sofa: { pos: B(5.0, 6.45, 1.12), target: B(4.1, 9.0, 1.25), fov: 64 },
  },
};
for (const cfg of Object.values(ROOMS)) {
  const a = B(...cfg.box[0]), b = B(...cfg.box[1]);
  cfg.boxMin = new THREE.Vector3(Math.min(a.x, b.x), cfg.box[0][2], Math.min(a.z, b.z));
  cfg.boxMax = new THREE.Vector3(Math.max(a.x, b.x), cfg.box[1][2], Math.max(a.z, b.z));
  cfg.probePos = B(...cfg.probe); cfg.centerV = B(cfg.center[0], cfg.center[1], 0);
}
const rooms = {};          // runtime state per room
let R = null;              // the active room

// ------------------------------------------------------------------ loading UI
const ldFill = document.getElementById('ld-fill'), ldText = document.getElementById('ld-text');
const manager = new THREE.LoadingManager();
let progress = [0, 1];
manager.onProgress = (url, a, b) => { progress = [a, b]; ldFill.style.width = `${Math.round((a / b) * 100)}%`; ldText.textContent = `Loading ${a} of ${b}`; };
// resolves once every queued file (scenes, lightmaps, textures) has arrived: the probes must not capture a half-loaded room
const whenIdle = () => new Promise((res) => { const t = () => (progress[0] >= progress[1] ? res() : setTimeout(t, 50)); t(); });
const texLoader = new THREE.TextureLoader(manager);

function loadTex(name, { srgb = true, size = 1, repeat = true, rot = 0 } = {}) {
  const url = tex(name);
  if (!url) { console.warn('missing texture', name); return null; }
  const t = texLoader.load(url, invalidate);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / size, 1 / size); }
  t.rotation = rot; t.anisotropy = Math.min(8, maxAniso);
  return t;
}

// ------------------------------------------------------------------ shader patches
// 1) box-projected reflections so window/cabinet reflections line up with the room (box = the active room)
// 2) lightmapped surfaces take diffuse light only from the baked lightmap (not the probe)
const boxUniforms = { uBoxMin: { value: ROOMS.kitchen.boxMin }, uBoxMax: { value: ROOMS.kitchen.boxMax }, uProbePos: { value: ROOMS.kitchen.probePos } };
function setBox(cfg) { boxUniforms.uBoxMin.value = cfg.boxMin; boxUniforms.uBoxMax.value = cfg.boxMax; boxUniforms.uProbePos.value = cfg.probePos; }
function patch(mat, { lightmapped = false, boxProject = true } = {}) {
  mat.onBeforeCompile = (sh) => {
    if (boxProject) {
      Object.assign(sh.uniforms, boxUniforms);
      sh.vertexShader = 'varying vec3 vBPWorldPos;\n' + sh.vertexShader.replace('#include <worldpos_vertex>',
        '#include <worldpos_vertex>\n  vBPWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = 'uniform vec3 uBoxMin; uniform vec3 uBoxMax; uniform vec3 uProbePos; varying vec3 vBPWorldPos;\n' +
        sh.fragmentShader.replace('#include <envmap_physical_pars_fragment>',
          THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
            'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );',
            `reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );
            if (all(greaterThan(vBPWorldPos, uBoxMin - 0.02)) && all(lessThan(vBPWorldPos, uBoxMax + 0.02))) {
              vec3 rmax = (uBoxMax - vBPWorldPos) / reflectVec; vec3 rmin = (uBoxMin - vBPWorldPos) / reflectVec;
              vec3 rr = max(rmax, rmin); float d = min(min(rr.x, rr.y), rr.z);
              reflectVec = normalize(vBPWorldPos + reflectVec * d - uProbePos); }`));
    }
    if (lightmapped) {
      sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_maps>',
        THREE.ShaderChunk.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', ''));
    }
  };
  mat.customProgramCacheKey = () => `${lightmapped ? 'L' : ''}${boxProject ? 'B' : ''}`;
  return mat;
}

// ------------------------------------------------------------------ procedural textures
function canvasTex(c, size, srgb) {
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / size, 1 / size); t.anisotropy = Math.min(8, maxAniso);
  return t;
}
// rectangular tiles with grout; rows of w x h (metres) over a size x size tile, offset = fraction of w shifted per row
function tileSet({ size, w, h, offset = 0, grout = 0.002, base, vary = 4, groutCol, nrm = 0.6 }) {
  const W = 1024, px = W / size;
  const c = document.createElement('canvas'); c.width = c.height = W; const g = c.getContext('2d');
  const n = document.createElement('canvas'); n.width = n.height = W; const k = n.getContext('2d');
  g.fillStyle = groutCol; g.fillRect(0, 0, W, W);
  k.fillStyle = 'rgb(128,128,255)'; k.fillRect(0, 0, W, W);
  const gp = Math.max(1.5, grout * px), rows = Math.round(size / h), cols = Math.round(size / w) + 1;
  const [r0, g0, b0] = base;
  for (let j = 0; j < rows; j++) {
    const off = ((j * offset) % 1) * w;
    for (let i = -1; i < cols; i++) {
      const x = (i * w + off) * px, y = j * h * px, tw = w * px, th = h * px;
      const v = Math.round(Math.random() * vary * 2 - vary);
      g.fillStyle = `rgb(${r0 + v},${g0 + v},${b0 + v})`;
      g.fillRect(x + gp / 2, y + gp / 2, tw - gp, th - gp);
      // bevelled edges in the normal map so grout lines catch the reflections
      k.fillStyle = `rgb(${128 - 40 * nrm},128,230)`; k.fillRect(x - gp / 2, y, gp, th);
      k.fillStyle = `rgb(${128 + 40 * nrm},128,230)`; k.fillRect(x + tw - gp / 2, y, gp, th);
      k.fillStyle = `rgb(128,${128 + 40 * nrm},230)`; k.fillRect(x, y - gp / 2, tw, gp);
      k.fillStyle = `rgb(128,${128 - 40 * nrm},230)`; k.fillRect(x, y + th - gp / 2, tw, gp);
    }
  }
  return { map: canvasTex(c, size, true), nrm: canvasTex(n, size, false) };
}
const kitchenTiles = tileSet({ size: 0.6, w: 0.075, h: 0.3, base: [243, 243, 241], vary: 3, groutCol: '#d9d7d2' });   // vertical stack 75 x 300
const wallTiles = tileSet({ size: 1.2, w: 0.6, h: 0.2, offset: 0.5, base: [244, 244, 241], vary: 2, groutCol: '#dcdbd7' });   // white 600 x 200, half bond
function towelTexture() {   // white towelling with thin grey stripes (like the towel in the existing bathroom)
  const W = 256; const c = document.createElement('canvas'); c.width = c.height = W; const g = c.getContext('2d');
  g.fillStyle = '#f2f0ec'; g.fillRect(0, 0, W, W);
  g.fillStyle = '#c9c8c4'; for (const y of [0.2, 0.7]) g.fillRect(0, y * W, W, 0.04 * W);
  return canvasTex(c, 0.16, true);
}
const roofTilesGrey = tileSet({ size: 1.2, w: 0.24, h: 0.3, offset: 0.5, base: [92, 94, 98], vary: 10, groutCol: '#2a2b2d', grout: 0.012, nrm: 1.0 });   // the neighbours' grey tiles
function screenTexture() {   // the laptop's screen: a document open in a word processor
  const W = 640, H = 400; const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#e9ecef'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#2f5d9e'; g.fillRect(0, 0, W, 34);                       // title / ribbon bar
  g.fillStyle = '#f7f8fa'; g.fillRect(0, 34, W, 30);
  for (let i = 0; i < 9; i++) { g.fillStyle = '#c3c9d1'; g.fillRect(14 + i * 46, 44, 30, 10); }
  g.fillStyle = '#ffffff'; g.fillRect(150, 76, 340, 324);                 // the page
  g.fillStyle = '#26303a'; g.fillRect(180, 100, 170, 14);                 // heading
  let y = 132;
  for (let i = 0; i < 15; i++) {
    const w = i % 5 === 4 ? 150 : 260 + ((i * 37) % 20);
    g.fillStyle = '#9aa3ad'; g.fillRect(180, y, w, 6); y += i % 5 === 4 ? 22 : 14;
  }
  g.fillStyle = '#1f2328'; g.fillRect(180 + 160, y - 14 - 22 + 2, 2, 10);   // cursor
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = Math.min(8, maxAniso);
  return t;
}
const roofTiles = tileSet({ size: 1.2, w: 0.24, h: 0.3, offset: 0.5, base: [146, 78, 54], vary: 16, groutCol: '#3c2219', grout: 0.012, nrm: 1.0 });   // terracotta, seen below the windows
function ribTexture() {   // ribbed (waffle-ish) white coverlet: a normal map of fine raised ribs
  const W = 256; const c = document.createElement('canvas'); c.width = c.height = W; const g = c.getContext('2d');
  g.fillStyle = 'rgb(128,128,255)'; g.fillRect(0, 0, W, W);
  for (let i = 0; i < 16; i++) {
    const x = (i / 16) * W;
    g.fillStyle = 'rgb(88,128,235)'; g.fillRect(x, 0, W / 64, W);
    g.fillStyle = 'rgb(168,128,235)'; g.fillRect(x + W / 32, 0, W / 64, W);
  }
  return canvasTex(c, 0.12, false);
}
function knitTexture() {   // caramel chunky knit: rows of V stitches
  const W = 512; const c = document.createElement('canvas'); c.width = c.height = W; const g = c.getContext('2d');
  g.fillStyle = '#7d4a26'; g.fillRect(0, 0, W, W);
  const cols = 8, rows = 10, sw = W / cols, sh = W / rows;
  for (let j = -1; j <= rows; j++) {
    for (let i = 0; i < cols; i++) {
      for (const sgn of [-1, 1]) {
        const cx = i * sw + sw / 2 + sgn * sw * 0.22, cy = j * sh + sh * 0.55;
        g.save(); g.translate(cx, cy); g.rotate(sgn * -0.5);
        const gr = g.createRadialGradient(0, -sh * 0.12, 1, 0, 0, sh * 0.62);
        gr.addColorStop(0, '#c98d58'); gr.addColorStop(0.6, '#a8693a'); gr.addColorStop(1, '#7d4a26');
        g.fillStyle = gr; g.beginPath(); g.ellipse(0, 0, sw * 0.27, sh * 0.62, 0, 0, Math.PI * 2); g.fill(); g.restore();
      }
    }
  }
  return canvasTex(c, 0.22, true);
}
const mosaic = tileSet({ size: 0.3, w: 0.02, h: 0.15, base: [140, 141, 137], vary: 9, groutCol: '#8f908c', grout: 0.0025, nrm: 0.9 });   // grey finger mosaic
function frostedTexture() {
  const W = 256; const c = document.createElement('canvas'); c.width = c.height = W; const g = c.getContext('2d');
  g.fillStyle = '#e9ecec'; g.fillRect(0, 0, W, W);
  for (let i = 0; i < 420; i++) {
    const x = Math.random() * W, y = Math.random() * W, r = 4 + Math.random() * 10;
    const gr = g.createRadialGradient(x, y, 0, x, y, r); const v = Math.random() < 0.5 ? 255 : 205;
    gr.addColorStop(0, `rgba(${v},${v},${v},0.55)`); gr.addColorStop(1, `rgba(${v},${v},${v},0)`);
    g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  return canvasTex(c, 0.12, true);
}

function brickTexture() {
  const W = 1024, bw = 0.24, bh = 0.086, size = 1.2;      // 1.2m square tile
  const c = document.createElement('canvas'); c.width = c.height = W;
  const g = c.getContext('2d'); const px = W / size;
  g.fillStyle = '#6f675e'; g.fillRect(0, 0, W, W);
  const rows = Math.round(size / bh);
  for (let r = 0; r < rows; r++) {
    const off = (r % 2) * bw / 2;
    for (let x = -off; x < size; x += bw) {
      const k = 0.75 + Math.random() * 0.4, hue = Math.random() * 14 - 7;
      g.fillStyle = `rgb(${Math.round((86 + hue) * k)},${Math.round((44 + hue / 2) * k)},${Math.round(34 * k)})`;
      g.fillRect((x + 0.005) * px, (r * bh + 0.005) * px, (bw - 0.01) * px, (bh - 0.01) * px);
    }
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(1 / size, 1 / size); t.anisotropy = Math.min(8, maxAniso); return t;
}
// ------------------------------------------------------------------ base materials
const std = (o) => new THREE.MeshStandardMaterial(o);
const BASE = {
  M_Wall: std({ color: '#f3f1ec', roughness: 0.92 }),
  M_Ceiling: std({ color: '#f6f5f2', roughness: 0.95 }),
  M_Trim: std({ color: '#f4f3ef', roughness: 0.62 }),
  M_Frame: std({ color: '#f1f1ee', roughness: 0.35 }),
  // boards run north-south (window wall to window wall): the texture is turned 90 degrees
  M_Floor: std({ map: loadTex('floor_c.webp', { size: 0.95, rot: Math.PI / 2 }), normalMap: loadTex('floor_n.webp', { srgb: false, size: 0.95, rot: Math.PI / 2 }), roughnessMap: loadTex('floor_r.webp', { srgb: false, size: 0.95, rot: Math.PI / 2 }), roughness: 1.0, normalScale: new THREE.Vector2(0.6, 0.6) }),
  M_Brick: std({ color: '#ffffff', map: brickTexture(), roughness: 0.95 }),
  M_WallCut: std({ color: '#3d3a37', roughness: 0.9 }),
  M_Cab: std({ color: '#cfcdc8', roughness: 0.42 }),
  M_Island: std({ color: '#cfcdc8', roughness: 0.42 }),
  M_CabShadow: std({ color: '#4d4b48', roughness: 0.7, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 2 }),
  M_Kick: std({ color: '#2a2928', roughness: 0.6 }),
  M_Bench: std({ color: '#ffffff', roughness: 0.12 }),
  M_Tile: std({ map: kitchenTiles.map, normalMap: kitchenTiles.nrm, roughness: 0.1, normalScale: new THREE.Vector2(0.5, 0.5) }),
  M_Brass: std({ color: '#d2ae6d', metalness: 1, roughness: 0.32 }),
  M_Steel: std({ color: '#c9c9c9', metalness: 1, roughness: 0.28 }),
  M_BlackGlass: std({ color: '#0a0a0b', roughness: 0.04 }),
  M_BlackMetal: std({ color: '#1d1d1d', metalness: 0.6, roughness: 0.42 }),
  M_Opal: std({ color: '#fbf8f2', roughness: 0.3, emissive: '#fff6e8', emissiveIntensity: 0.06 }),
  M_Sofa: std({ color: '#e4dccf', map: loadTex('sofa_c.webp', { size: 0.5 }), normalMap: loadTex('sofa_n.webp', { srgb: false, size: 0.5 }), roughness: 0.95 }),
  M_Boucle: std({ color: '#f1ebe0', map: loadTex('boucle_c.webp', { size: 0.35 }), normalMap: loadTex('boucle_n.webp', { srgb: false, size: 0.35 }), roughness: 1.0, normalScale: new THREE.Vector2(1.2, 1.2) }),
  M_ChairFab: std({ color: '#e2ded6', map: loadTex('chair_c.webp', { size: 0.4 }), normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.4 }), roughness: 0.95 }),
  M_Rug: std({ color: '#ffffff', map: loadTex('rug_c.webp', { size: 1.0 }), normalMap: loadTex('rug_n.webp', { srgb: false, size: 1.0 }), roughness: 1.0 }),
  M_Oak: std({ color: '#ffffff', map: loadTex('oak_c.webp', { size: 1.2 }), roughness: 0.55 }),
  M_Walnut: std({ color: '#ffffff', map: loadTex('walnut_c.webp', { size: 1.2 }), roughness: 0.5 }),
  M_TableTop: std({ color: '#ffffff', map: loadTex('bench_carrara.webp', { size: 1.4 }), roughness: 0.15 }),
  M_TableWood: std({ color: '#ffffff', map: loadTex('table_c.webp', { size: 1.3 }), roughness: 0.38 }),
  M_ChairWood: std({ color: '#ffffff', map: loadTex('chairwood_c.webp', { size: 0.6, rot: Math.PI / 2 }), roughness: 0.4 }),
  M_SeatFab: std({ color: '#b9bfa8', map: loadTex('chair_c.webp', { size: 0.3 }), normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.3 }), roughness: 0.95 }),
  M_Fridge: std({ color: '#d3d4d5', metalness: 1, roughness: 0.3 }),
  M_Deck: std({ color: '#ffffff', map: loadTex('deck_c.webp', { size: 1.5, rot: Math.PI / 2 }), normalMap: loadTex('deck_n.webp', { srgb: false, size: 1.5, rot: Math.PI / 2 }), roughness: 0.75 }),
  M_Louvre: std({ color: '#46484b', metalness: 0.4, roughness: 0.5 }),
  M_Fence: std({ color: '#b9a690', map: loadTex('deck_c.webp', { size: 1.2 }), roughness: 0.9 }),
  M_Screen: std({ color: '#050505', roughness: 0.06 }),
  M_Downlight: std({ color: '#f0f0f0', roughness: 0.5, emissive: '#ffffff', emissiveIntensity: 0.02 }),
  M_Cord: std({ color: '#161616', roughness: 0.6 }),
  M_Soil: std({ color: '#ffffff', map: loadTex('grass_c.webp', { size: 2.5 }), roughness: 1.0 }),
  M_Carpet: std({ color: '#ffffff', map: loadTex('carpet_c.webp', { size: 0.6 }), normalMap: loadTex('rug_n.webp', { srgb: false, size: 0.6 }), roughness: 1.0, normalScale: new THREE.Vector2(0.6, 0.6) }),
  M_Glass: new THREE.MeshStandardMaterial({ color: '#000000', roughness: 0.02, metalness: 0, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }),
  // bath / laundry (finishes matched to the existing bathroom)
  M_WallTile: std({ map: wallTiles.map, normalMap: wallTiles.nrm, roughness: 0.12, normalScale: new THREE.Vector2(0.4, 0.4) }),
  M_Mosaic: std({ map: mosaic.map, normalMap: mosaic.nrm, roughness: 0.16, normalScale: new THREE.Vector2(0.7, 0.7) }),
  M_StoneFloor: std({ color: '#ffffff', map: loadTex('stonefloor_c.webp', { size: 1.2 }), roughness: 0.32 }),
  M_GreyStone: std({ color: '#ffffff', map: loadTex('stone_c.webp', { size: 1.4 }), roughness: 0.18 }),
  M_Vanity: std({ color: '#ffffff', map: loadTex('vanity_c.webp', { size: 1.0 }), roughness: 0.45 }),
  M_Ceramic: std({ color: '#f8f8f6', roughness: 0.07 }),
  M_Appliance: std({ color: '#f4f4f2', roughness: 0.22 }),
  M_Mirror: std({ color: '#e8eaeb', metalness: 1, roughness: 0.02 }),
  M_Frosted: std({ color: '#ffffff', emissive: '#ffffff', emissiveMap: frostedTexture(), emissiveIntensity: 0.33, roughness: 0.35 }),
  M_DownlightOn: std({ color: '#ffffff', emissive: '#fff3df', emissiveIntensity: 0.7, roughness: 0.5 }),
  M_DoorPaint: std({ color: '#f4f3ef', roughness: 0.32 }),
  M_DoorPanel: std({ color: '#dcd9d2', roughness: 0.34 }),   // recessed panels: a shade deeper so the 1-over-3 layout reads
  // existing house floorboards (living room beyond the laundry door): run east-west, unlike the new rooms
  M_FloorLiving: std({ map: loadTex('floor_c.webp', { size: 0.95 }), normalMap: loadTex('floor_n.webp', { srgb: false, size: 0.95 }), roughnessMap: loadTex('floor_r.webp', { srgb: false, size: 0.95 }), roughness: 1.0, normalScale: new THREE.Vector2(0.6, 0.6) }),
  M_Towel: std({ color: '#ffffff', map: towelTexture(), normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.15 }), roughness: 1.0, normalScale: new THREE.Vector2(0.8, 0.8) }),
  // master bedroom (finishes follow the existing parents' retreat)
  M_LoopCarpet: std({ color: '#fbf6ee', map: loadTex('carpet_c.webp', { size: 0.6 }), normalMap: loadTex('rug_n.webp', { srgb: false, size: 0.6 }), roughness: 1.0, normalScale: new THREE.Vector2(0.6, 0.6) }),
  M_Joinery: std({ color: '#f3f2ee', roughness: 0.38 }),
  M_Linen: std({ color: '#f5f3ee', normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.25 }), roughness: 0.95, normalScale: new THREE.Vector2(0.5, 0.5) }),
  M_Quilt: std({ color: '#f2f0ea', normalMap: ribTexture(), roughness: 0.95, normalScale: new THREE.Vector2(1.0, 1.0) }),
  M_Throw: std({ color: '#ffffff', map: knitTexture(), normalMap: loadTex('boucle_n.webp', { srgb: false, size: 0.2 }), roughness: 1.0, normalScale: new THREE.Vector2(1.4, 1.4) }),
  M_Headboard: std({ color: '#dedbd4', map: loadTex('sofa_c.webp', { size: 0.4 }), normalMap: loadTex('sofa_n.webp', { srgb: false, size: 0.4 }), roughness: 0.95 }),
  M_BoucleCaramel: std({ color: '#b77c4d', map: loadTex('boucle_c.webp', { size: 0.3 }), normalMap: loadTex('boucle_n.webp', { srgb: false, size: 0.3 }), roughness: 1.0, normalScale: new THREE.Vector2(1.2, 1.2) }),
  M_Shade: std({ color: '#f4f1ea', normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.2 }), roughness: 0.9, emissive: '#fff4e2', emissiveIntensity: 0.0 }),
  M_Fan: std({ color: '#f4f4f2', roughness: 0.38 }),
  M_RoofTile: std({ map: roofTiles.map, normalMap: roofTiles.nrm, roughness: 0.75, normalScale: new THREE.Vector2(0.8, 0.8) }),
  // bed and bedside tables in honey timber (the owner's photo); desk and chair in light oak; the laptop
  M_Pine: std({ color: '#f6c890', map: loadTex('oak_c.webp', { size: 1.0, rot: Math.PI / 2 }), roughness: 0.45 }),
  M_LightWood: std({ color: '#ffffff', map: loadTex('oak_c.webp', { size: 1.2 }), roughness: 0.5 }),
  M_Laptop: std({ color: '#c4c7cb', metalness: 0.7, roughness: 0.32 }),
  M_LaptopScreen: std({ color: '#0d0f12', emissive: '#ffffff', emissiveMap: screenTexture(), emissiveIntensity: 0.4, roughness: 0.15 }),
  // the suburb outside the bedroom
  M_Lawn: std({ color: '#ffffff', map: loadTex('grass_c.webp', { size: 2.0 }), roughness: 1.0 }),
  M_Render: std({ color: '#ebe4d6', roughness: 0.9 }),
  M_RoofGrey: std({ map: roofTilesGrey.map, normalMap: roofTilesGrey.nrm, roughness: 0.75, normalScale: new THREE.Vector2(0.8, 0.8) }),
  M_HouseWindow: std({ color: '#20262a', metalness: 0.3, roughness: 0.08 }),
  M_Foliage: std({ color: '#5a743f', normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.35 }), roughness: 0.95, normalScale: new THREE.Vector2(1.5, 1.5) }),
  M_Bark: std({ color: '#6d5b4a', roughness: 1.0 }),
  // Christmas (white, gold and red, a little green)
  M_Cloth: std({ color: '#f7f6f2', normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.25 }), roughness: 0.9, normalScale: new THREE.Vector2(0.35, 0.35) }),
  M_GoldSatin: std({ color: '#cfa640', metalness: 0.35, roughness: 0.35 }),
  M_Gold: std({ color: '#d8b45a', metalness: 1, roughness: 0.28 }),
  M_Plate: std({ color: '#f7f7f4', roughness: 0.08 }),
  M_Red: std({ color: '#a81c2c', normalMap: loadTex('chair_n.webp', { srgb: false, size: 0.2 }), roughness: 0.75, normalScale: new THREE.Vector2(0.4, 0.4) }),
  M_Greenery: std({ color: '#355f33', normalMap: loadTex('boucle_n.webp', { srgb: false, size: 0.12 }), roughness: 0.85, normalScale: new THREE.Vector2(1.4, 1.4) }),
  M_Candle: std({ color: '#f4eddc', roughness: 0.6 }),
  M_GlassWare: new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.02, metalness: 0, transparent: true, opacity: 0.18, depthWrite: false }),
  M_Card: std({ color: '#fbfaf6', roughness: 0.7 }),
  M_Fairy: std({ color: '#fff3df', emissive: '#ffcf8a', emissiveIntensity: 0.6, roughness: 0.4 }),
  M_Ginger: std({ color: '#a8662f', roughness: 0.8 }),
};
BASE.M_Glass.envMapIntensity = 1.0;
// on baked (lightmapped) surfaces the probe only adds reflections: keep them subtle on matte paint & fabric
const SPEC_SCALE = { M_Cloth: 0.3, M_GoldSatin: 0.8, M_Pine: 0.6, M_LightWood: 0.6, M_Lawn: 0.3, M_Render: 0.3, M_RoofGrey: 0.5, M_LoopCarpet: 0.35, M_Joinery: 0.6, M_Linen: 0.35, M_Quilt: 0.35, M_Throw: 0.3, M_Headboard: 0.4, M_BoucleCaramel: 0.4, M_RoofTile: 0.5, M_SeatFab: 0.5, M_Wall: 0.15, M_Ceiling: 0.15, M_WallCut: 0.15, M_Brick: 0.15, M_Trim: 0.4, M_Sofa: 0.5, M_Boucle: 0.5, M_ChairFab: 0.5, M_Rug: 0.5, M_Carpet: 0.4,
  M_WallTile: 0.6, M_Mosaic: 0.5, M_StoneFloor: 0.35, M_GreyStone: 0.5, M_Vanity: 0.3, M_Towel: 0.3 };
const PROBE_LIT = new Set(['M_Carpet']);   // lightmapped groups, but lit by the reflection probe instead (islands too small to bake cleanly)

// all instantiated copies per base name (per room and lightmap group), so colour swaps hit every copy
const COPIES = {};
function materialFor(room, name, lmgroup, lmTex, lmScale, exterior) {
  const base = BASE[name];
  if (!base) return null;
  const key = `${room}|${name}|${lmTex ? lmgroup : ''}|${exterior ? 'x' : ''}`;
  if (COPIES[key]) return COPIES[key];
  const m = base.clone();
  if (lmTex) {
    m.lightMap = lmTex; m.lightMapIntensity = Math.PI * lmScale;
    if (SPEC_SCALE[name] !== undefined) m.envMapIntensity = SPEC_SCALE[name];
  }
  if (name !== 'M_Glass') patch(m, { lightmapped: !!lmTex, boxProject: !exterior });
  if (exterior) { m.envMapIntensity = 1.6 / ROOMS[room].exposure.eye; if (gardenEnv) m.envMap = gardenEnv; }   // = EXT_ENV in the kitchen
  m.userData.base = name; m.userData.exterior = exterior; m.userData.room = room;
  COPIES[key] = m;
  return m;
}
const copiesOf = (name, room) => Object.values(COPIES).filter((m) => m.userData.base === name && (!room || m.userData.room === room));

// ------------------------------------------------------------------ lightmaps
function loadLightmaps(urls) {
  const out = {};
  for (const [path, url] of Object.entries(urls)) {
    const g = path.split('/').pop().replace('.webp', '');
    const t = texLoader.load(url, invalidate);
    t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.channel = 1;
    // no mipmaps: lower mip levels blend neighbouring lightmap islands into thin faces (cornices, stair edges)
    t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter;
    out[g] = t;
  }
  return out;
}
const LMTEX = { kitchen: loadLightmaps(LM), xmas: loadLightmaps(XLM), laundry: loadLightmaps(LLM), master: loadLightmaps(MLM) };   // queued now, with everything else
const HAVE_LM = Object.keys(LM).length > 0;
if (!HAVE_LM) {
  scene.add(new THREE.HemisphereLight('#ffffff', '#b8a58c', 2.2));
  const d = new THREE.DirectionalLight('#fff6ea', 1.6); d.position.set(-6, 9, 3); scene.add(d);
}

// ------------------------------------------------------------------ environment (garden)
const bgTex = texLoader.load(tex('garden_bg.webp'), invalidate);
bgTex.mapping = THREE.EquirectangularReflectionMapping; bgTex.colorSpace = THREE.SRGBColorSpace;
const envSmall = texLoader.load(tex('garden_env.webp'), () => {
  const pm = new THREE.PMREMGenerator(renderer);
  envSmall.mapping = THREE.EquirectangularReflectionMapping;
  gardenEnv = pm.fromEquirectangular(envSmall).texture;
  for (const m of Object.values(COPIES)) if (m.userData.exterior) { m.envMap = gardenEnv; m.needsUpdate = true; }
  pm.dispose(); invalidate();
});
envSmall.colorSpace = THREE.SRGBColorSpace;
let gardenEnv = null;
let skybox = null;
const HDRI_ROT = (ROOMS.kitchen.meta.hdri_u !== undefined) ? ROOMS.kitchen.meta.hdri_u : 0.4265;
const EXPOSURE_EYE = ROOMS.kitchen.exposure.eye;
const viewExposure = (n) => {
  if (!HAVE_LM) return 1.0;
  const e = R.cfg.exposure;
  return n === 'dollhouse' ? e.doll : (e[n] || e.eye);   // a spot can have its own (kitchen deck, walk-in robe)
};
const EXT_ENV = 1.6 / EXPOSURE_EYE;
// self-lit bits of the bath / laundry, scaled to its exposure so they read as bright, not blown out
BASE.M_Frosted.emissiveIntensity = 0.85 / ROOMS.laundry.exposure.eye;
BASE.M_DownlightOn.emissiveIntensity = 2.2 / ROOMS.laundry.exposure.eye;
BASE.M_LaptopScreen.emissiveIntensity = 1.0 / ROOMS.master.exposure.eye;
BASE.M_Fairy.emissiveIntensity = 3.0 / ROOMS.kitchen.exposure.eye;   // fairy lights glow even at lunchtime

// ------------------------------------------------------------------ load both scenes
const gltfLoader = new GLTFLoader(manager);
gltfLoader.setMeshoptDecoder(MeshoptDecoder);
function setupRoom(key, gltf) {
  const cfg = ROOMS[key];
  const r = { key, cfg, root: gltf.scene, groups: { N: [], S: [], W: [], E: [], CEIL: [], ROOF: [] }, floorMeshes: [], probeEnv: null, markers: [], lm: LMTEX[key] };
  for (const node of r.root.children) {
    const n = node.name;
    const lmgroup = (node.userData && node.userData.lmgroup) || 'NOLM';
    const exterior = ((key === 'kitchen' || key === 'xmas') && (n.startsWith('EXT_') || n.startsWith('ROOF_') || n.startsWith('PROP_deckset'))) || (key === 'master' && (n.startsWith('ROOF_') || n.startsWith('OUT_')));
    if (n.startsWith('W_N_')) r.groups.N.push(node);
    else if (n.startsWith('W_S_')) r.groups.S.push(node);
    else if (n.startsWith('W_W_')) r.groups.W.push(node);
    else if (n.startsWith('W_E')) r.groups.E.push(node);
    else if (n.startsWith('LIV_')) r.groups.E.push(node);
    else if (n.startsWith('CEIL_') || n.startsWith('LIVX_') || n.startsWith('STUB_')) r.groups.CEIL.push(node);   // ceiling + glimpses through doors: not in the dollhouse
    if (n.startsWith('DOOR_')) (r.doorNodes = r.doorNodes || {})[n[5]] = node;
    else if (n.startsWith('ROOF_') || n.startsWith('OUT_')) r.groups.ROOF.push(node);   // outside: not in the dollhouse
    if (n.startsWith('FLOOR_') || n.startsWith('LIV_floor')) r.floorMeshes.push(node);
    node.traverse((o) => {
      if (!o.isMesh) return;
      let mname = o.material && o.material.name;
      // "__thin" primitives: surfaces too narrow for a clean lightmap -> lit by the reflection probe instead
      const thin = !!(mname && mname.endsWith('__thin'));
      if (thin) mname = mname.slice(0, -6);
      const lmTex = !thin && !PROBE_LIT.has(mname) && r.lm[lmgroup] && o.geometry.attributes.uv1 ? r.lm[lmgroup] : null;
      const m = materialFor(key, mname, lmgroup, lmTex, cfg.meta[lmgroup] || 1, exterior);
      if (m) o.material = m;
      else {   // Poly Haven props keep their own PBR materials
        const pm = o.material;
        if (!pm.userData.patched) { patch(pm, { lightmapped: false, boxProject: !exterior }); pm.userData.patched = true; pm.userData.exterior = exterior; pm.userData.base = 'PH'; pm.userData.room = key; COPIES['PH|' + pm.uuid] = pm; if (exterior && gardenEnv) pm.envMap = gardenEnv; }
        if (pm.map) pm.map.anisotropy = Math.min(8, maxAniso);
      }
      if (mname === 'M_Glass' || mname === 'M_GlassWare') o.renderOrder = 10;
    });
  }
  if (cfg.tweak) cfg.tweak();
  if (cfg.dome) { const d = skyDome(cfg); r.root.add(d); r.groups.ROOF.push(d); }
  if (cfg.door) { hangDoors(r, cfg.door); buildDoorArcs(r, cfg.door); }
  scene.add(r.root);
  r.dims = buildDims(cfg.dims, cfg.floorZ || 0);
  r.markers = cfg.spots.slice(1).map(([name, label], i) => {
    const el = document.createElement('button'); el.className = 'marker'; el.textContent = i + 1; el.title = label;
    el.onclick = () => setView(name); document.getElementById('app').appendChild(el);
    const p = cfg.views[name].pos.clone(); p.y = (cfg.floorZ || 0) + 0.02;
    return { el, p };
  });
  rooms[key] = r;
}
// painted sky for rooms that look out over modelled surroundings: pale at the horizon, blue overhead, muted ground below
function skyDome(cfg) {
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, toneMapped: false, fog: false,
    uniforms: { top: { value: new THREE.Color('#8fb4da') }, hor: { value: new THREE.Color('#e6edf2') }, gnd: { value: new THREE.Color('#7f8c69') } },
    vertexShader: 'varying vec3 vD; void main() { vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 hor; uniform vec3 gnd; varying vec3 vD;\n' +
      'void main() { float t = clamp(vD.y * 1.8, 0.0, 1.0); vec3 c = mix(hor, top, pow(t, 0.75));\n' +
      '  c = mix(c, gnd, smoothstep(0.0, -0.04, vD.y)); gl_FragColor = vec4(c, 1.0);\n  #include <colorspace_fragment>\n}',
  });
  const d = new THREE.Mesh(new THREE.SphereGeometry(280, 32, 16), m);
  d.position.copy(cfg.centerV); d.renderOrder = -1; d.frustumCulled = false; d.name = 'SKYDOME';
  return d;
}
const loadGLB = (url) => new Promise((res, rej) => gltfLoader.load(url, res, undefined, rej));
Promise.all([loadGLB(sceneUrl), loadGLB(laundryUrl), loadGLB(masterUrl), loadGLB(xmasUrl)]).then(async ([k, l, m, x]) => {
  setupRoom('kitchen', k);
  setupRoom('xmas', x);
  setupRoom('laundry', l);
  setupRoom('master', m);
  setDoor({});
  skybox = new GroundedSkybox(bgTex, 2.2, 90);
  skybox.position.y = -0.35 + 2.2;
  skybox.rotation.y = -(HDRI_ROT - 0.5) * Math.PI * 2 + Math.PI;
  skybox.visible = false;
  skybox.material.color.setScalar(1.7 / EXPOSURE_EYE);
  scene.add(skybox);
  R = rooms.kitchen;
  const h = readHash();
  applyState({ view: h.view }, false);
  await whenIdle();
  updateProbe('laundry'); updateProbe('master'); updateProbe('xmas'); updateProbe('kitchen');
  xmasOn = h.room === 'xmas';
  setRoom(h.room || 'kitchen', h.view);
  document.getElementById('loading').classList.add('done');
  invalidate();
});

// ------------------------------------------------------------------ reflection probes (box projected, one per room)
const cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
const cubeCam = new THREE.CubeCamera(0.05, 60, cubeRT);
const pmrem = new THREE.PMREMGenerator(renderer);
function updateProbe(key = R && R.key) {
  const r = rooms[key]; if (!r) return;
  const vis = new Map(); for (const k in rooms) vis.set(rooms[k].root, rooms[k].root.visible);
  for (const k in rooms) { rooms[k].root.visible = k === key; rooms[k].dims.root.visible = false; }
  const wallVis = saveVisibility(r); showAll(r, true);
  const bg = scene.background; scene.background = new THREE.Color(r.cfg.sky ? '#dfe6e2' : '#e9e7e3');
  const skyWas = skybox && skybox.visible; if (skybox) skybox.visible = r.cfg.sky;
  if (r.doorArcs) for (const g of Object.values(r.doorArcs)) g.visible = false;
  setBox(r.cfg); cubeCam.position.copy(r.cfg.probePos);
  for (let pass = 0; pass < 2; pass++) {
    cubeCam.update(renderer, scene);
    const rt = pmrem.fromCubemap(cubeRT.texture);
    if (r.probeEnv) r.probeEnv.dispose();
    r.probeEnv = rt;
    for (const m of Object.values(COPIES)) if (m.userData.room === key && !m.userData.exterior) { m.envMap = rt.texture; m.needsUpdate = true; }
  }
  scene.background = bg; restoreVisibility(r, wallVis); if (skybox) skybox.visible = skyWas;
  updateDoor();
  for (const [o, v] of vis) o.visible = v;
  if (R) { setBox(R.cfg); updateDimVisibility(); }
  if (R && R.cfg.sky && state.view === 'deck') setGlassFor(true);
  invalidate();
}
let probeTimer = null;
const scheduleProbe = () => { clearTimeout(probeTimer); probeTimer = setTimeout(() => updateProbe(), 60); };

// ------------------------------------------------------------------ visibility helpers / cutaway
const WALL_NORMALS = { N: new THREE.Vector3(0, 0, -1), S: new THREE.Vector3(0, 0, 1), W: new THREE.Vector3(-1, 0, 0), E: new THREE.Vector3(1, 0, 0) };
function saveVisibility(r) { const v = new Map(); for (const k in r.groups) for (const o of r.groups[k]) v.set(o, o.visible); return v; }
function restoreVisibility(r, v) { for (const [o, vis] of v) o.visible = vis; }
function showAll(r, eye) { for (const k in r.groups) for (const o of r.groups[k]) o.visible = true; if (!eye) { for (const o of r.groups.CEIL) o.visible = false; for (const o of r.groups.ROOF) o.visible = false; } }
function updateCutaway() {
  if (mode !== 'doll' || !R) return;
  const d = camera.position.clone().sub(R.cfg.centerV); d.y = 0; d.normalize();
  for (const k of ['N', 'S', 'W', 'E']) {
    const hide = d.dot(WALL_NORMALS[k]) > 0.18;
    for (const o of R.groups[k]) o.visible = !hide;
  }
  for (const o of R.groups.CEIL) o.visible = false;
  for (const o of R.groups.ROOF) o.visible = false;
}

// ------------------------------------------------------------------ cameras: dollhouse orbit + eye-level look-around
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.dampingFactor = 0.08;
controls.minDistance = 7; controls.maxDistance = 24;
controls.minPolarAngle = 0.12 * Math.PI; controls.maxPolarAngle = 0.43 * Math.PI;
controls.enablePan = false;
controls.target.copy(ROOMS.kitchen.views.dollhouse.target);
controls.addEventListener('change', () => { updateCutaway(); invalidate(); });
controls.autoRotate = true; controls.autoRotateSpeed = 0.6;
controls.addEventListener('start', () => { controls.autoRotate = false; });
for (const ev of ['pointermove', 'pointerdown', 'keydown', 'wheel']) window.addEventListener(ev, () => { controls.autoRotate = false; }, { once: true, passive: true });

let mode = 'doll';
let eye = { yaw: 0, pitch: 0 };
let tween = null;

function lookAngles(pos, target) {
  const d = target.clone().sub(pos).normalize();
  return { yaw: Math.atan2(-d.x, -d.z), pitch: Math.asin(d.y) };
}
function applyEye() {
  camera.quaternion.setFromEuler(new THREE.Euler(eye.pitch, eye.yaw, 0, 'YXZ'));
}
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

const IS_TOUCH = matchMedia('(pointer: coarse)').matches;
const IS_SMALL = () => Math.min(window.innerWidth, window.innerHeight) < 600 || window.innerWidth < 720;
// a portrait / narrow screen needs the dollhouse camera further back to fit the whole room
function dollFit() { return Math.max(1, Math.min(2.3, Math.pow(1.5 / Math.max(0.3, camera.aspect), 0.8))); }
function dollView() {
  const v = R.cfg.views.dollhouse, k = dollFit();
  controls.maxDistance = R.cfg.orbit.max * k;
  return { pos: v.target.clone().add(v.pos.clone().sub(v.target).multiplyScalar(k)), target: v.target, fov: v.fov };
}
function setView(name, instant = false) {
  if (!R) return;
  const v = name === 'dollhouse' ? dollView() : R.cfg.views[name]; if (!v) return;
  if (IS_SMALL() && !instant) document.getElementById('views').classList.add('min');
  state.view = name; writeHash();
  document.querySelectorAll('#viewlist button').forEach((b) => b.classList.toggle('active', b.dataset.view === name));
  document.getElementById('hint').style.opacity = name === 'dollhouse' ? 0 : 1;
  const fromPos = camera.position.clone(), fromQ = camera.quaternion.clone(), fromFov = camera.fov;
  let toQ;
  if (name === 'dollhouse') {
    const m = new THREE.Matrix4().lookAt(v.pos, v.target, new THREE.Vector3(0, 1, 0));
    toQ = new THREE.Quaternion().setFromRotationMatrix(m);
  } else {
    eye = lookAngles(v.pos, v.target);
    toQ = new THREE.Quaternion().setFromEuler(new THREE.Euler(eye.pitch, eye.yaw, 0, 'YXZ'));
  }
  controls.enabled = false;
  if (name !== 'dollhouse') { mode = 'eye'; showAll(R, true); scene.background = DOLL_BG; if (skybox) skybox.visible = R.cfg.sky; }
  if (instant) {
    camera.position.copy(v.pos); camera.quaternion.copy(toQ); camera.fov = v.fov; camera.updateProjectionMatrix();
    finishView(name, v); return;
  }
  const dur = 1500, t0 = performance.now(); const fromExp = renderer.toneMappingExposure;
  tween = (now) => {
    const t = Math.min(1, (now - t0) / dur), k = ease(t);
    camera.position.lerpVectors(fromPos, v.pos, k);
    camera.quaternion.slerpQuaternions(fromQ, toQ, k);
    camera.fov = fromFov + (v.fov - fromFov) * k; camera.updateProjectionMatrix();
    renderer.toneMappingExposure = fromExp + (viewExposure(name) - fromExp) * k;
    if (name === 'dollhouse' && camera.position.y > 3.6) { mode = 'doll'; scene.background = DOLL_BG; if (skybox) skybox.visible = false; updateCutaway(); }
    if (t >= 1) { tween = null; finishView(name, v); }
  };
}
function setGlassFor(outside) {
  if (!R || !R.cfg.sky) return;
  for (const m of copiesOf('M_Glass', R.key)) {
    m.envMap = outside ? gardenEnv : (R.probeEnv && R.probeEnv.texture); m.envMapIntensity = outside ? 0.22 : 1.0; m.needsUpdate = true;
  }
}
function finishView(name, v) {
  renderer.toneMappingExposure = viewExposure(name);
  setGlassFor(name === 'deck');
  if (name === 'dollhouse') {
    mode = 'doll'; controls.target.copy(v.target); controls.enabled = true; controls.update();
    if (skybox) skybox.visible = false; scene.background = DOLL_BG; updateCutaway();
  } else {
    mode = 'eye'; showAll(R, true); if (skybox) skybox.visible = R.cfg.sky;
  }
  invalidate();
}

// ------------------------------------------------------------------ room switching + menu
const viewlist = document.getElementById('viewlist');
function setRoom(key, view) {
  if (!rooms[key]) key = 'kitchen';
  tween = null;
  R = rooms[key]; state.room = key;
  for (const k in rooms) rooms[k].root.visible = k === key;
  setBox(R.cfg);
  const o = R.cfg.orbit;
  controls.minDistance = o.min; controls.maxDistance = o.max;
  controls.minPolarAngle = o.minPolar * Math.PI; controls.maxPolarAngle = o.maxPolar * Math.PI;
  document.querySelector('#title .t1').innerHTML = R.cfg.title;
  document.querySelector('#title .t2').innerHTML = R.cfg.sub;
  document.querySelectorAll('#rooms button').forEach((b) => b.classList.toggle('active', b.dataset.room === (R.cfg.variantOf || key)));
  document.getElementById('xmasctl').classList.toggle('on', key === 'kitchen' || key === 'xmas');
  document.querySelectorAll('#xmas-mode button').forEach((b) => b.classList.toggle('active', (b.dataset.v === '1') === (key === 'xmas')));
  viewlist.innerHTML = '';
  R.cfg.spots.forEach(([name, label], i) => {
    const b = document.createElement('button'); b.dataset.view = name;
    b.innerHTML = `<span class="ic">${i === 0 ? '⌂' : i}</span>${label}`;
    b.addEventListener('click', () => setView(name));
    viewlist.appendChild(b);
  });
  for (const k in rooms) for (const m of rooms[k].markers) m.el.style.display = 'none';
  document.getElementById('doorctl').classList.toggle('on', !!R.cfg.door);
  setView(R.cfg.views[view] ? view : 'dollhouse', true);
  updateDimVisibility();
}
document.querySelectorAll('#rooms button').forEach((b) => b.addEventListener('click', (e) => {
  e.stopPropagation();
  const key = b.dataset.room === 'kitchen' && xmasOn ? 'xmas' : b.dataset.room;   // the kitchen remembers Christmas mode
  if (!R || key !== R.key) setRoom(key);
}));
// Everyday / Christmas: swap the kitchen for its Christmas version and keep the camera where it is, except at the two
// spots that move with the furniture (the dining table grows, the lounge slides)
let xmasOn = false;
function setXmas(on) {
  const key = on ? 'xmas' : 'kitchen';
  xmasOn = on;
  if (!R || R.key === key || !rooms[key]) return;
  const keep = { pos: camera.position.clone(), q: camera.quaternion.clone(), fov: camera.fov, target: controls.target.clone(), eye: { ...eye }, view: state.view };
  const wasDoll = mode === 'doll';
  setRoom(key, keep.view);
  if (wasDoll || !['dining', 'sofa'].includes(keep.view)) {
    camera.position.copy(keep.pos); camera.quaternion.copy(keep.q); camera.fov = keep.fov; camera.updateProjectionMatrix();
    eye = keep.eye;
    if (wasDoll) { controls.target.copy(keep.target); controls.update(); updateCutaway(); }
  }
  invalidate();
}
document.querySelectorAll('#xmas-mode button').forEach((b) => b.addEventListener('click', (e) => { e.stopPropagation(); setXmas(b.dataset.v === '1'); }));

// eye level: drag to look, wheel / pinch to zoom, double-click (mouse) or tap (touch) the floor to walk there
let dragging = false, lastX = 0, lastY = 0, pinchD = 0, tapStart = null;
const pts = new Map();
const setFov = (f) => { camera.fov = Math.max(30, Math.min(80, f)); camera.updateProjectionMatrix(); invalidate(); };
const pdist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
canvas.addEventListener('pointerdown', (e) => {
  if (mode !== 'eye' || tween) return;
  pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 1) { dragging = true; lastX = e.clientX; lastY = e.clientY; tapStart = { x: e.clientX, y: e.clientY, t: performance.now() }; }
  else if (pts.size === 2) { dragging = false; tapStart = null; pinchD = pdist(); }
  try { canvas.setPointerCapture(e.pointerId); } catch { /* pointer already gone */ }
});
canvas.addEventListener('pointermove', (e) => {
  if (!pts.has(e.pointerId)) return;
  pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 2) { const d = pdist(); if (pinchD > 0) setFov(camera.fov * pinchD / d); pinchD = d; return; }
  if (!dragging) return;
  if (tapStart && Math.hypot(e.clientX - tapStart.x, e.clientY - tapStart.y) > 8) tapStart = null;
  const s = (camera.fov / 60) * (e.pointerType === 'touch' ? 0.0055 : 0.0042);
  eye.yaw += (e.clientX - lastX) * s; eye.pitch += (e.clientY - lastY) * s;
  eye.pitch = Math.max(-1.2, Math.min(1.2, eye.pitch));
  lastX = e.clientX; lastY = e.clientY; applyEye(); invalidate(); fadeHint();
});
const endPointer = (e) => {
  if (!pts.has(e.pointerId)) return;
  pts.delete(e.pointerId);
  if (e.type === 'pointerup' && e.pointerType !== 'mouse' && tapStart && pts.size === 0 && performance.now() - tapStart.t < 350) walkTo(e.clientX, e.clientY);
  if (pts.size === 0) { dragging = false; tapStart = null; }
};
canvas.addEventListener('pointerup', endPointer);
canvas.addEventListener('pointercancel', endPointer);
canvas.addEventListener('wheel', (e) => {
  if (mode !== 'eye') return;
  e.preventDefault(); setFov(camera.fov + e.deltaY * 0.03);
}, { passive: false });
const ray = new THREE.Raycaster();
function walkTo(cx, cy) {
  if (mode !== 'eye' || tween || !R) return;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((cx - r.left) / r.width) * 2 - 1, -((cy - r.top) / r.height) * 2 + 1), camera);
  const hits = ray.intersectObjects(R.floorMeshes, true);
  if (!hits.length) return;
  const p = hits[0].point; const to = new THREE.Vector3(p.x, camera.position.y, p.z);
  const [x0, x1, y0, y1] = R.cfg.walk;
  to.x = Math.max(x0, Math.min(x1, to.x)); to.z = Math.min(-y0, Math.max(-y1, to.z));
  const from = camera.position.clone(), t0 = performance.now();
  tween = (now) => { const t = Math.min(1, (now - t0) / 900); camera.position.lerpVectors(from, to, ease(t)); if (t >= 1) tween = null; };
  document.querySelectorAll('#viewlist button').forEach((b) => b.classList.remove('active'));
}
canvas.addEventListener('dblclick', (e) => walkTo(e.clientX, e.clientY));
// touch-friendly wording, and the menu starts tucked away on small screens
if (IS_TOUCH) document.getElementById('hint').textContent = 'Drag to look around · pinch to zoom · tap the floor to walk there';
if (IS_SMALL()) document.getElementById('views').classList.add('min');
{ const vw = document.getElementById('views'), vb = document.getElementById('btn-vmin');
  const sync = () => { vb.textContent = vw.classList.contains('min') ? '+' : '–'; };
  new MutationObserver(sync).observe(vw, { attributes: true, attributeFilter: ['class'] }); sync(); }
let hintFaded = false;
function fadeHint() { if (hintFaded) return; hintFaded = true; setTimeout(() => (document.getElementById('hint').style.opacity = 0), 1500); }
window.addEventListener('keydown', (e) => {
  if (!R) return;
  const i = '0123456789'.indexOf(e.key);
  if (i >= 0 && i < R.cfg.spots.length) setView(R.cfg.spots[i][0]);
});

// ------------------------------------------------------------------ finishes
const state = { cab: 1, isl: -1, bench: 0, view: 'dollhouse', room: 'kitchen' };
const benchTex = {};
function getBenchTex(opt) {
  if (!opt.tex) return null;
  if (!benchTex[opt.key]) benchTex[opt.key] = loadTex(opt.tex, { size: opt.size || 1.6 });
  return benchTex[opt.key];
}
const cabTex = {};
function getCabTex(opt) {
  if (!opt.tex) return null;
  if (!cabTex[opt.key]) cabTex[opt.key] = loadTex(opt.tex, { size: 1.2, rot: Math.PI / 2 });
  return cabTex[opt.key];
}
function setCabinet(which, idx) {
  const opt = CABINETS[idx];
  const names = which === 'cab' ? ['M_Cab'] : ['M_Island'];
  for (const n of names) for (const m of copiesOf(n)) {
    m.map = getCabTex(opt); m.color.set(opt.tex ? '#ffffff' : opt.color); m.roughness = opt.rough ?? 0.42; m.needsUpdate = true;
  }
  if (which === 'cab') {
    for (const m of copiesOf('M_CabShadow')) { m.color.set(opt.color || '#888').multiplyScalar(0.42); }
  }
}
function setBench(idx) {
  const opt = BENCHTOPS[idx];
  for (const m of copiesOf('M_Bench')) {
    m.map = getBenchTex(opt); m.color.set(opt.tint || '#ffffff');
    m.roughness = opt.rough; m.metalness = opt.metal || 0; m.needsUpdate = true;
  }
}
function applyState(s, probe = true) {
  // finishes are fixed to the chosen defaults (soft grey cabinets, Carrara benchtop)
  Object.assign(state, s, { cab: 1, isl: -1, bench: 0 });
  setCabinet('cab', state.cab);
  setCabinet('isl', state.cab);
  setBench(state.bench);
  if (s.room && rooms[s.room] && R && s.room !== R.key) setRoom(s.room, s.view);
  writeHash(); if (probe) scheduleProbe(); invalidate();
}
const EMBEDDED = (() => { try { return window.self !== window.top; } catch { return true; } })();

// ------------------------------------------------------------------ auto-update (live site only)
// The site publishes version.json beside the page. When it names a different build from this one, the page
// reloads itself from a fresh URL (so no cached copy can be reused), keeping the current view in the hash.
// Checked on load, whenever the tab comes back into view, and every minute while it is on screen.
const BUILD = typeof __BUILD_ID__ !== 'undefined' ? __BUILD_ID__ : null;
const LIVE = !!BUILD && /^https?:$/.test(location.protocol) && !EMBEDDED;
try { if (/[?&]v=/.test(location.search)) history.replaceState(null, '', location.pathname + location.hash); } catch { /* sandboxed */ }
async function checkVersion() {
  if (!LIVE || document.hidden) return;
  try {
    const r = await fetch(`version.json?t=${Date.now()}`, { cache: 'no-store' });
    if (!r.ok) return;
    const { build } = await r.json();
    if (!build || build === BUILD) return;
    // don't loop if the new page hasn't reached this browser yet: one attempt per build every 2 minutes
    const last = JSON.parse(sessionStorage.getItem('reno3d-reload') || '{}');
    if (last.build === build && Date.now() - last.t < 120000) return;
    sessionStorage.setItem('reno3d-reload', JSON.stringify({ build, t: Date.now() }));
    location.replace(`${location.pathname}?v=${build}${location.hash}`);
  } catch { /* offline or blocked: keep showing this version */ }
}
if (LIVE) {
  checkVersion();
  document.addEventListener('visibilitychange', checkVersion);
  setInterval(checkVersion, 60000);
}

if (EMBEDDED) document.getElementById('btn-photo').style.display = 'none';
function readHash() {
  if (EMBEDDED) return {};
  const p = new URLSearchParams(location.hash.slice(1)); const s = {};
  const room = ROOMS[p.get('room')] ? p.get('room') : 'kitchen';
  s.room = room;
  if (p.has('view') && ROOMS[room].views[p.get('view')]) s.view = p.get('view');
  return s;
}
function writeHash() {
  if (EMBEDDED) return;
  const q = state.room === 'kitchen' ? { view: state.view } : { room: state.room, view: state.view };
  try { history.replaceState(null, '', '#' + new URLSearchParams(q).toString()); } catch { /* sandboxed */ }
}
document.getElementById('btn-photo').onclick = () => {
  renderer.render(scene, camera);
  const a = document.createElement('a');
  a.download = `our-new-${{ kitchen: 'kitchen', xmas: 'kitchen-christmas', laundry: 'bath-laundry', master: 'master-bedroom' }[state.room]}-${state.view}.png`;
  a.href = renderer.domElement.toDataURL('image/png'); a.click();
};
document.getElementById('btn-vmin').onclick = (e) => { e.stopPropagation(); document.getElementById('views').classList.toggle('min'); };
document.getElementById('chk-hq').onchange = (e) => { HQ = e.target.checked; setPixelRatio(); resize(); };

// ------------------------------------------------------------------ numbered floor markers in the dollhouse
const _v = new THREE.Vector3();
function placeMarkers() {
  if (!R) return;
  const show = mode === 'doll' && !tween;
  for (const m of R.markers) {
    if (!show) { m.el.style.display = 'none'; continue; }
    _v.copy(m.p).project(camera);
    m.el.style.display = 'flex';
    m.el.style.transform = `translate(${(_v.x * 0.5 + 0.5) * canvas.clientWidth}px, ${(-_v.y * 0.5 + 0.5) * canvas.clientHeight}px) translate(-50%, -50%)`;
  }
}
// ------------------------------------------------------------------ measurements overlay
const DIM_COLOR = '#1f5fbf';
const dimMat = new LineMaterial({ color: DIM_COLOR, linewidth: 2, depthTest: true, transparent: true, opacity: 0.95 });
function labelSprite(text) {
  const fs = 26, padX = 16, h = 44;
  const c = document.createElement('canvas'); const g = c.getContext('2d');
  g.font = `600 ${fs}px "Segoe UI", system-ui, sans-serif`;
  const w = Math.ceil(g.measureText(text).width) + padX * 2;
  c.width = w; c.height = h;
  g.font = `600 ${fs}px "Segoe UI", system-ui, sans-serif`;
  g.fillStyle = 'rgba(255,255,255,0.94)'; g.strokeStyle = DIM_COLOR; g.lineWidth = 3;
  const r = h / 2 - 2; g.beginPath(); g.roundRect(1.5, 1.5, w - 3, h - 3, r); g.fill(); g.stroke();
  g.fillStyle = DIM_COLOR; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, w / 2, h / 2 + 1);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, sizeAttenuation: false, depthTest: true, depthWrite: false, transparent: true, toneMapped: false }));
  sp.userData.aspect = w / h; sp.renderOrder = 20; sp.scale.set(0.001, 0.001, 1);
  return sp;
}
function buildDims(list, fz = 0) {
  const root = new THREE.Group(); root.visible = false; scene.add(root);
  const groups = {}, labels = [];
  for (const d of list) {
    const key = d.wall || 'ALL';
    if (!groups[key]) { groups[key] = { pos: [], group: new THREE.Group() }; root.add(groups[key].group); }
    const a = B(...d.a), b = B(...d.b);
    const dir = b.clone().sub(a).normalize();
    // tick direction: perpendicular, horizontal for horizontal dims, along x/z for vertical dims
    let tick = d.vert ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0).cross(dir).normalize();
    const ha = d.a[2] - fz;   // height above this room's floor
    if (!d.vert && ha > 0.3 && ha < 2.0) tick = new THREE.Vector3(0, 1, 0);
    const tl = 0.07;
    const P = groups[key].pos;
    P.push(...a.toArray(), ...b.toArray());
    for (const e of [a, b]) { P.push(...e.clone().addScaledVector(tick, -tl).toArray(), ...e.clone().addScaledVector(tick, tl).toArray()); }
    const sp = labelSprite(d.t);
    const mid = a.clone().add(b).multiplyScalar(0.5);
    mid.y += ha < 0.1 && !d.vert ? 0.16 : (ha > 2.5 && !d.vert ? -0.13 : 0.07);
    if (d.vert) mid.x += 0.02;
    sp.position.copy(mid); sp.userData.anchor = mid.clone(); sp.userData.key = key; groups[key].group.add(sp); labels.push(sp);
  }
  for (const k in groups) {
    const geo = new LineSegmentsGeometry(); geo.setPositions(groups[k].pos);
    const ln = new LineSegments2(geo, dimMat); ln.renderOrder = 19; groups[k].group.add(ln);
  }
  return { root, groups, labels };
}
let dimsOn = false;
const _p = new THREE.Vector3(), _toCam = new THREE.Vector3();
function sizeLabels() {
  // constant on-screen size, pulled slightly towards the camera so the surface they label doesn't clip them,
  // and greedy de-cluttering: a label that would overlap one already placed is hidden (list order = priority)
  const W = canvas.clientWidth, H = canvas.clientHeight, p11 = camera.projectionMatrix.elements[5];
  const PX = 20, sy = (PX * 2) / (p11 * H);
  const placed = [];
  for (const sp of R.dims.labels) {
    if (!R.dims.groups[sp.userData.key].group.visible) continue;
    const a = sp.userData.anchor;
    _toCam.copy(camera.position).sub(a); const dist = _toCam.length(); _toCam.normalize();
    sp.position.copy(a).addScaledVector(_toCam, Math.min(0.3, dist * 0.08));
    sp.scale.set(sy * sp.userData.aspect, sy, 1);
    sp.material.depthTest = false;   // all dims are inside the room: draw labels on top, de-cluttered below
    _p.copy(a).project(camera);
    let ok = _p.z < 1 && Math.abs(_p.x) < 0.9 && Math.abs(_p.y) < 0.92 && (mode !== 'eye' || dist < 7.5);
    if (ok) {
      const cx = (_p.x * 0.5 + 0.5) * W, cy = (-_p.y * 0.5 + 0.5) * H, hw = PX * sp.userData.aspect / 2 + 3, hh = PX / 2 + 2;
      for (const r of placed) if (Math.abs(r[0] - cx) < r[2] + hw && Math.abs(r[1] - cy) < r[3] + hh) { ok = false; break; }
      if (ok) placed.push([cx, cy, hw, hh]);
    }
    sp.visible = ok;
  }
}
function updateDimVisibility() {
  for (const k in rooms) rooms[k].dims.root.visible = dimsOn && rooms[k] === R;
  if (!dimsOn || !R) return;
  for (const k in R.dims.groups) {
    let vis = true;
    if (mode === 'doll' && k !== 'ALL') {
      const d = camera.position.clone().sub(R.cfg.centerV); d.y = 0; d.normalize();
      vis = d.dot(WALL_NORMALS[k]) <= 0.18;
    }
    R.dims.groups[k].group.visible = vis;
  }
}
function setDims(on) {
  dimsOn = on; document.getElementById('btn-dims').classList.toggle('on', on); updateDimVisibility(); invalidate();
}
document.getElementById('btn-dims').addEventListener('click', () => setDims(!dimsOn));
window.addEventListener('keydown', (e) => { if (e.key === 'm' || e.key === 'M') setDims(!dimsOn); });
// ------------------------------------------------------------------ laundry door: open / closed, which side it's hinged, swing arc
const doorState = { hinge: 'L', open: false, angle: 0, target: 0 };
const dash = { linewidth: 2.6, dashed: true, dashSize: 0.06, gapSize: 0.04, transparent: true, opacity: 0.95 };
const doorMat = new LineMaterial({ color: '#26241f', ...dash }), doorMatBlocked = new LineMaterial({ color: '#c0392b', ...dash });
function dashedLine(points, mat) {
  const g = new LineGeometry(); g.setPositions(points.flatMap((p) => p.toArray()));
  const l = new Line2(g, mat); l.computeLineDistances(); l.renderOrder = 5; return l;
}
// each leaf hangs on its own pivot on the hinge line (the GLB optimiser re-centres node origins, so don't rely on them)
function hangDoors(r, d) {
  r.root.updateMatrixWorld(true);
  for (const side of Object.keys(r.doorNodes || {})) {
    const pv = new THREE.Group(); pv.position.copy(B(d.hinges[side].x, d.y, 0));
    r.root.add(pv); pv.updateMatrixWorld(true); pv.attach(r.doorNodes[side]);
    r.doorNodes[side] = pv;
  }
}
// plan-style swing: dotted quarter circle on the floor plus the leaf at its open position; the part a door can't reach is red
function buildDoorArcs(r, d) {
  r.doorArcs = {};
  for (const side of ['L', 'R']) {
    const h = d.hinges[side], grp = new THREE.Group();
    const a0 = h.dir > 0 ? 0 : Math.PI, sweep = (deg) => -h.dir * deg * Math.PI / 180;   // opening turns the free end into the room
    const pt = (a, rr = d.width) => B(h.x + rr * Math.cos(a), d.y + rr * Math.sin(a), 0.006);
    const arc = (d0, d1) => Array.from({ length: 33 }, (_, i) => pt(a0 + sweep(d0 + (d1 - d0) * i / 32)));
    grp.add(dashedLine(arc(0, h.max), doorMat));
    if (h.max < 90) grp.add(dashedLine(arc(h.max, 90), doorMatBlocked));
    grp.add(dashedLine([pt(a0, 0), pt(a0 + sweep(h.max))], doorMat));
    grp.visible = false; r.root.add(grp); r.doorArcs[side] = grp;
  }
}
function updateDoor() {
  const r = rooms.laundry; if (!r || !r.doorNodes) return;
  const d = r.cfg.door;
  for (const side of ['L', 'R']) {
    const n = r.doorNodes[side];
    if (n) { n.visible = side === doorState.hinge; n.rotation.y = -d.hinges[side].dir * doorState.angle * Math.PI / 180; }
    if (r.doorArcs) r.doorArcs[side].visible = side === doorState.hinge;
  }
  document.querySelectorAll('#door-open button').forEach((b) => b.classList.toggle('active', (b.dataset.v === 'open') === doorState.open));
  document.querySelectorAll('#door-hinge button').forEach((b) => b.classList.toggle('active', b.dataset.v === doorState.hinge));
  const max = d.hinges[doorState.hinge].max;
  document.getElementById('door-note').textContent = max < 90 ? `Hinged this side it only opens about ${max}°: it hits the washer/dryer.` : '';
  invalidate();
}
function setDoor({ hinge, open } = {}) {
  const r = rooms.laundry; if (!r) return;
  if (hinge && hinge !== doorState.hinge) { doorState.hinge = hinge; doorState.angle = 0; }   // re-hung: swings again from closed
  if (open !== undefined) doorState.open = open;
  doorState.target = doorState.open ? r.cfg.door.hinges[doorState.hinge].max : 0;
  updateDoor();
}
let lastNow = 0;
function stepDoor(now) {   // swing at ~120 degrees a second
  const dt = Math.min(0.05, Math.max(0, (now - lastNow) / 1000)); lastNow = now;
  if (Math.abs(doorState.angle - doorState.target) < 0.01) return false;
  const v = 120 * dt;
  doorState.angle += Math.max(-v, Math.min(v, doorState.target - doorState.angle));
  updateDoor(); return true;
}
document.querySelectorAll('#door-open button').forEach((b) => b.addEventListener('click', () => setDoor({ open: b.dataset.v === 'open' })));
document.querySelectorAll('#door-hinge button').forEach((b) => b.addEventListener('click', () => setDoor({ hinge: b.dataset.v })));
// ------------------------------------------------------------------ render loop
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); dimMat.resolution.set(w, h); doorMat.resolution.set(w, h); doorMatBlocked.resolution.set(w, h); invalidate();
}
window.addEventListener('resize', resize); resize();
renderer.toneMappingExposure = ROOMS.kitchen.exposure.doll;
function loop(now) {
  requestAnimationFrame(loop);
  if (tween) { tween(now); needsRender = true; }
  if (stepDoor(now)) needsRender = true;
  if (mode === 'doll' && controls.enabled) controls.update();
  if (mode !== 'doll' || !controls.enabled) controls.autoRotate = false;
  if (!needsRender) return;
  needsRender = false;
  if (dimsOn && R) { updateDimVisibility(); sizeLabels(); }
  renderer.render(scene, camera);
  placeMarkers();
}
requestAnimationFrame(loop);
window.__app = { setView, setRoom, setXmas, applyState, state, renderer, scene, camera, updateProbe, invalidate, COPIES, setDims, checkVersion, BUILD, rooms, setDoor, doorState };
