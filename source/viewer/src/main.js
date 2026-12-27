import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GroundedSkybox } from 'three/examples/jsm/objects/GroundedSkybox.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { CABINETS, BENCHTOPS } from './palettes.js';   // only the defaults are used now
import { DIMS } from './dims.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';

import sceneUrl from './assets/scene.glb?url';
const TEX = import.meta.glob('./assets/tex/*.{webp,jpg,png}', { eager: true, query: '?url', import: 'default' });
const LM = import.meta.glob('./assets/lm/*.webp', { eager: true, query: '?url', import: 'default' });
const LMMETA = import.meta.glob('./assets/lm/meta.json', { eager: true, import: 'default' });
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

const ROOM_MIN = B(0, 9.02, 0), ROOM_MAX = B(8.15, 0, 3.0);  // three-space AABB (z flipped)
const BOX_MIN = new THREE.Vector3(Math.min(ROOM_MIN.x, ROOM_MAX.x), 0, Math.min(ROOM_MIN.z, ROOM_MAX.z));
const BOX_MAX = new THREE.Vector3(Math.max(ROOM_MIN.x, ROOM_MAX.x), 3.0, Math.max(ROOM_MIN.z, ROOM_MAX.z));
const PROBE_POS = B(4.1, 4.4, 1.35);

let needsRender = true;
const invalidate = () => { needsRender = true; };

// ------------------------------------------------------------------ loading UI
const ldFill = document.getElementById('ld-fill'), ldText = document.getElementById('ld-text');
const manager = new THREE.LoadingManager();
manager.onProgress = (url, a, b) => { ldFill.style.width = `${Math.round((a / b) * 100)}%`; ldText.textContent = `Loading ${a} of ${b}`; };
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
// 1) box-projected reflections so window/cabinet reflections line up with the room
// 2) lightmapped surfaces take diffuse light only from the baked lightmap (not the probe)
const boxUniforms = { uBoxMin: { value: BOX_MIN }, uBoxMax: { value: BOX_MAX }, uProbePos: { value: PROBE_POS } };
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

// ------------------------------------------------------------------ procedural tile texture (vertical stack 75 x 300)
function tileTextures() {
  const W = 1024, cols = 8, rows = 2;  // 0.6m x 0.6m
  const c = document.createElement('canvas'); c.width = c.height = W;
  const g = c.getContext('2d');
  g.fillStyle = '#d9d7d2'; g.fillRect(0, 0, W, W);
  const tw = W / cols, th = W / rows, gr = 3;
  for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
    const v = 243 + Math.round(Math.random() * 6 - 3);
    g.fillStyle = `rgb(${v},${v},${v - 2})`;
    g.fillRect(i * tw + gr, j * th + gr, tw - 2 * gr, th - 2 * gr);
  }
  const n = document.createElement('canvas'); n.width = n.height = W;
  const h = n.getContext('2d');
  h.fillStyle = 'rgb(128,128,255)'; h.fillRect(0, 0, W, W);
  for (let i = 0; i <= cols; i++) { h.fillStyle = 'rgb(90,128,230)'; h.fillRect(i * tw - gr, 0, gr, W); h.fillStyle = 'rgb(166,128,230)'; h.fillRect(i * tw, 0, gr, W); }
  for (let j = 0; j <= rows; j++) { h.fillStyle = 'rgb(128,166,230)'; h.fillRect(0, j * th - gr, W, gr); h.fillStyle = 'rgb(128,90,230)'; h.fillRect(0, j * th, W, gr); }
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace;
  const nrm = new THREE.CanvasTexture(n);
  for (const t of [map, nrm]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / 0.6, 1 / 0.6); t.anisotropy = Math.min(8, maxAniso); }
  return { map, nrm };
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
const tiles = tileTextures();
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
  M_Tile: std({ map: tiles.map, normalMap: tiles.nrm, roughness: 0.1, normalScale: new THREE.Vector2(0.5, 0.5) }),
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
};
BASE.M_Glass.envMapIntensity = 1.0;
// on baked (lightmapped) surfaces the probe only adds reflections: keep them subtle on matte paint & fabric
const SPEC_SCALE = { M_SeatFab: 0.5, M_Wall: 0.15, M_Ceiling: 0.15, M_WallCut: 0.15, M_Brick: 0.15, M_Trim: 0.4, M_Sofa: 0.5, M_Boucle: 0.5, M_ChairFab: 0.5, M_Rug: 0.5, M_Carpet: 0.4 };

// all instantiated copies per base name (lightmap variants), so colour swaps hit every copy
const COPIES = {};
function materialFor(name, lmgroup, lmTex, lmScale, exterior) {
  const base = BASE[name];
  if (!base) return null;
  const key = `${name}|${lmTex ? lmgroup : ''}|${exterior ? 'x' : ''}`;
  if (COPIES[key]) return COPIES[key];
  const m = base.clone();
  if (lmTex) {
    m.lightMap = lmTex; m.lightMapIntensity = Math.PI * lmScale;
    if (SPEC_SCALE[name] !== undefined) m.envMapIntensity = SPEC_SCALE[name];
  }
  if (name !== 'M_Glass') patch(m, { lightmapped: !!lmTex, boxProject: !exterior });
  if (exterior) { m.envMapIntensity = EXT_ENV; if (gardenEnv) m.envMap = gardenEnv; }
  m.userData.base = name; m.userData.exterior = exterior;
  COPIES[key] = m;
  return m;
}
const PROBE_LIT = new Set(['M_Carpet']);   // lightmapped groups, but lit by the reflection probe instead
const copiesOf = (name) => Object.values(COPIES).filter((m) => m.userData.base === name);

// ------------------------------------------------------------------ lightmaps
const lmMeta = Object.values(LMMETA)[0] || {};
const LMTEX = {};
for (const [path, url] of Object.entries(LM)) {
  const g = path.split('/').pop().replace('.webp', '');
  const t = texLoader.load(url, invalidate);
  t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.channel = 1;
  // no mipmaps: lower mip levels blend neighbouring lightmap islands into thin faces (cornices, stair edges)
  t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter;
  LMTEX[g] = t;
}
const HAVE_LM = Object.keys(LMTEX).length > 0;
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
const HDRI_ROT = (lmMeta.hdri_u !== undefined) ? lmMeta.hdri_u : 0.4265;
const EXPOSURE_EYE = HAVE_LM ? 4.3 : 1.0;
const EXPOSURE_DOLL = HAVE_LM ? 3.4 : 1.0;
const EXPOSURE_DECK = HAVE_LM ? 2.3 : 1.0;
const viewExposure = (n) => n === 'dollhouse' ? EXPOSURE_DOLL : (n === 'deck' ? EXPOSURE_DECK : EXPOSURE_EYE);
const EXT_ENV = 1.6 / EXPOSURE_EYE;

// ------------------------------------------------------------------ load scene
const groups = { N: [], S: [], W: [], E: [], CEIL: [], ROOF: [], FLOOR: [], EXTERIOR: [] };
const floorMeshes = [];
const gltfLoader = new GLTFLoader(manager);
gltfLoader.setMeshoptDecoder(MeshoptDecoder);
gltfLoader.load(sceneUrl, (gltf) => {
  const root = gltf.scene;
  for (const node of root.children) {
    const n = node.name;
    let lmgroup = (node.userData && node.userData.lmgroup) || 'NOLM';
    const exterior = n.startsWith('EXT_') || n.startsWith('ROOF_') || n.startsWith('PROP_deckset');
    if (n.startsWith('W_N_')) groups.N.push(node);
    else if (n.startsWith('W_S_')) groups.S.push(node);
    else if (n.startsWith('W_W_')) groups.W.push(node);
    else if (n.startsWith('W_E')) groups.E.push(node);
    else if (n.startsWith('LIV_')) groups.E.push(node);
    else if (n.startsWith('CEIL_')) groups.CEIL.push(node);
    else if (n.startsWith('ROOF_')) groups.ROOF.push(node);
    if (n.startsWith('FLOOR_') || n.startsWith('LIV_floor')) floorMeshes.push(node);
    node.traverse((o) => {
      if (!o.isMesh) return;
      let mname = o.material && o.material.name;
      // "__thin" primitives: surfaces too narrow for a clean lightmap -> lit by the reflection probe instead
      const thin = !!(mname && mname.endsWith('__thin'));
      if (thin) mname = mname.slice(0, -6);
      // the stair carpet's lightmap islands are too small to bake cleanly (they streak): light it from the probe
      const lmTex = !thin && !PROBE_LIT.has(mname) && LMTEX[lmgroup] && o.geometry.attributes.uv1 ? LMTEX[lmgroup] : null;
      const m = materialFor(mname, lmgroup, lmTex, lmMeta[lmgroup] || 1, exterior);
      if (m) o.material = m;
      else {   // Poly Haven props keep their own PBR materials
        const pm = o.material;
        if (!pm.userData.patched) { patch(pm, { lightmapped: false, boxProject: !exterior }); pm.userData.patched = true; pm.userData.exterior = exterior; pm.userData.base = 'PH'; COPIES['PH|' + pm.uuid] = pm; if (exterior && gardenEnv) pm.envMap = gardenEnv; }
        if (pm.map) pm.map.anisotropy = Math.min(8, maxAniso);
      }
      if (mname === 'M_Glass') o.renderOrder = 10;
    });
  }
  scene.add(root);
  skybox = new GroundedSkybox(bgTex, 2.2, 90);
  skybox.position.y = -0.35 + 2.2;
  skybox.rotation.y = -(HDRI_ROT - 0.5) * Math.PI * 2 + Math.PI;
  skybox.visible = false;
  skybox.material.color.setScalar(1.7 / EXPOSURE_EYE);
  scene.add(skybox);
  applyState(readHash());
  updateProbe();
  setView(state.view || 'dollhouse', true);
  document.getElementById('loading').classList.add('done');
  invalidate();
});

// ------------------------------------------------------------------ reflection probe (box projected)
const cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
const cubeCam = new THREE.CubeCamera(0.05, 60, cubeRT);
cubeCam.position.copy(PROBE_POS);
const pmrem = new THREE.PMREMGenerator(renderer);
let probeEnv = null;
function updateProbe() {
  const vis = saveVisibility(); showAll(true);
  const dimsWas = dimRoot.visible; dimRoot.visible = false;
  const bg = scene.background; scene.background = new THREE.Color('#dfe6e2');
  if (skybox) skybox.visible = true;
  for (let pass = 0; pass < 2; pass++) {
    cubeCam.update(renderer, scene);
    const rt = pmrem.fromCubemap(cubeRT.texture);
    if (probeEnv) probeEnv.dispose();
    probeEnv = rt;
    for (const m of Object.values(COPIES)) if (!m.userData.exterior) { m.envMap = probeEnv.texture; m.needsUpdate = true; }
  }
  scene.background = bg; restoreVisibility(vis); dimRoot.visible = dimsWas;
  if (state.view === 'deck') setGlassFor(true);
  invalidate();
}
let probeTimer = null;
const scheduleProbe = () => { clearTimeout(probeTimer); probeTimer = setTimeout(updateProbe, 60); };

// ------------------------------------------------------------------ visibility helpers / cutaway
const WALL_NORMALS = { N: new THREE.Vector3(0, 0, -1), S: new THREE.Vector3(0, 0, 1), W: new THREE.Vector3(-1, 0, 0), E: new THREE.Vector3(1, 0, 0) };
function saveVisibility() { const v = new Map(); for (const k in groups) for (const o of groups[k]) v.set(o, o.visible); v.set('sky', skybox && skybox.visible); return v; }
function restoreVisibility(v) { for (const [o, vis] of v) { if (o === 'sky') { if (skybox) skybox.visible = vis; } else o.visible = vis; } }
function showAll(eye) { for (const k in groups) for (const o of groups[k]) o.visible = true; if (!eye) { for (const o of groups.CEIL) o.visible = false; for (const o of groups.ROOF) o.visible = false; } }
const roomCenter = B(4.1, 4.5, 0);
function updateCutaway() {
  if (mode !== 'doll') return;
  const d = camera.position.clone().sub(roomCenter); d.y = 0; d.normalize();
  for (const k of ['N', 'S', 'W', 'E']) {
    const hide = d.dot(WALL_NORMALS[k]) > 0.18;
    for (const o of groups[k]) o.visible = !hide;
  }
  for (const o of groups.CEIL) o.visible = false;
  for (const o of groups.ROOF) o.visible = false;
}

// ------------------------------------------------------------------ cameras: dollhouse orbit + eye-level look-around
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.dampingFactor = 0.08;
controls.minDistance = 7; controls.maxDistance = 24;
controls.minPolarAngle = 0.12 * Math.PI; controls.maxPolarAngle = 0.43 * Math.PI;
controls.enablePan = false;
controls.target.copy(B(4.0, 4.4, 0.4));
controls.addEventListener('change', () => { updateCutaway(); invalidate(); });
controls.autoRotate = true; controls.autoRotateSpeed = 0.6;
controls.addEventListener('start', () => { controls.autoRotate = false; });
for (const ev of ['pointermove', 'pointerdown', 'keydown', 'wheel']) window.addEventListener(ev, () => { controls.autoRotate = false; }, { once: true, passive: true });

const VIEWS = {
  dollhouse: { pos: B(-4.2, -5.6, 10.8), target: B(4.0, 4.4, 0.4), fov: 45 },
  enter: { pos: B(7.95, 4.92, 1.62), target: B(2.6, 3.4, 1.2), fov: 64 },
  sink: { pos: B(5.62, 1.02, 1.62), target: B(0.6, 5.0, 1.2), fov: 62 },
  stool: { pos: B(4.51, 2.86, 1.24), target: B(5.9, 0.0, 1.32), fov: 64 },
  dining: { pos: B(1.2, 4.05, 1.6), target: B(5.6, 0.9, 0.95), fov: 62 },
  sofa: { pos: B(5.86, 6.85, 1.12), target: B(1.6, 2.3, 1.0), fov: 64 },
  deck: { pos: B(-2.05, 5.7, 1.62), target: B(6.0, 3.0, 1.1), fov: 62 },
};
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
  const v = VIEWS.dollhouse, k = dollFit();
  controls.maxDistance = 24 * k;
  return { pos: v.target.clone().add(v.pos.clone().sub(v.target).multiplyScalar(k)), target: v.target, fov: v.fov };
}
function setView(name, instant = false) {
  const v = name === 'dollhouse' ? dollView() : VIEWS[name]; if (!v) return;
  if (IS_SMALL() && !instant) document.getElementById('views').classList.add('min');
  state.view = name; writeHash();
  document.querySelectorAll('#views button').forEach((b) => b.classList.toggle('active', b.dataset.view === name));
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
  if (name !== 'dollhouse') { mode = 'eye'; showAll(true); scene.background = DOLL_BG; if (skybox) skybox.visible = true; }
  if (instant) {
    camera.position.copy(v.pos); camera.quaternion.copy(toQ); camera.fov = v.fov; camera.updateProjectionMatrix();
    finishView(name, v); return;
  }
  const dur = 1500, t0 = performance.now(); const fromExp = renderer.toneMappingExposure;
  // swing through a point above the room when moving between eye-level spots
  const mid = fromPos.clone().lerp(v.pos, 0.5);
  const lift = (name === 'dollhouse' || mode === 'doll') ? 0 : 0.0;
  tween = (now) => {
    const t = Math.min(1, (now - t0) / dur), k = ease(t);
    camera.position.lerpVectors(fromPos, v.pos, k); camera.position.y += Math.sin(Math.PI * k) * lift;
    camera.quaternion.slerpQuaternions(fromQ, toQ, k);
    camera.fov = fromFov + (v.fov - fromFov) * k; camera.updateProjectionMatrix();
    renderer.toneMappingExposure = fromExp + (viewExposure(name) - fromExp) * k;
    if (name === 'dollhouse' && camera.position.y > 3.6) { mode = 'doll'; scene.background = DOLL_BG; if (skybox) skybox.visible = false; updateCutaway(); }
    if (t >= 1) { tween = null; finishView(name, v); }
  };
}
function setGlassFor(outside) {
  for (const m of copiesOf('M_Glass')) {
    m.envMap = outside ? gardenEnv : (probeEnv && probeEnv.texture); m.envMapIntensity = outside ? 0.22 : 1.0; m.needsUpdate = true;
  }
}
function finishView(name, v) {
  renderer.toneMappingExposure = viewExposure(name);
  setGlassFor(name === 'deck');
  if (name === 'dollhouse') {
    mode = 'doll'; controls.target.copy(v.target); controls.enabled = true; controls.update();
    if (skybox) skybox.visible = false; scene.background = DOLL_BG; updateCutaway();
  } else {
    mode = 'eye'; showAll(true); if (skybox) skybox.visible = true;
  }
  invalidate();
}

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
  if (mode !== 'eye' || tween) return;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((cx - r.left) / r.width) * 2 - 1, -((cy - r.top) / r.height) * 2 + 1), camera);
  const hits = ray.intersectObjects(floorMeshes, true);
  if (!hits.length) return;
  const p = hits[0].point; const to = new THREE.Vector3(p.x, camera.position.y, p.z);
  to.x = Math.max(0.35, Math.min(7.8, to.x)); to.z = Math.min(-0.35, Math.max(-8.7, to.z));
  const from = camera.position.clone(), t0 = performance.now();
  tween = (now) => { const t = Math.min(1, (now - t0) / 900); camera.position.lerpVectors(from, to, ease(t)); if (t >= 1) tween = null; };
  document.querySelectorAll('#views button').forEach((b) => b.classList.remove('active'));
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
document.querySelectorAll('#views button').forEach((b) => b.addEventListener('click', () => setView(b.dataset.view)));
window.addEventListener('keydown', (e) => {
  const keys = ['dollhouse', 'enter', 'sink', 'stool', 'dining', 'sofa', 'deck'];
  const i = '0123456'.indexOf(e.key); if (i >= 0) setView(keys[i]);
});

// ------------------------------------------------------------------ finishes
const state = { cab: 1, isl: -1, bench: 0, view: 'dollhouse' };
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
function applyState(s) {
  // finishes are fixed to the chosen defaults (soft grey cabinets, Carrara benchtop)
  Object.assign(state, s, { cab: 1, isl: -1, bench: 0 });
  setCabinet('cab', state.cab);
  setCabinet('isl', state.cab);
  setBench(state.bench);
  writeHash(); scheduleProbe(); invalidate();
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
  if (p.has('view') && VIEWS[p.get('view')]) s.view = p.get('view');
  return s;
}
function writeHash() {
  if (EMBEDDED) return;
  try { history.replaceState(null, '', '#' + new URLSearchParams({ view: state.view }).toString()); } catch { /* sandboxed */ }
}
document.getElementById('btn-photo').onclick = () => {
  renderer.render(scene, camera);
  const a = document.createElement('a');
  a.download = `our-new-kitchen-${state.view}.png`;
  a.href = renderer.domElement.toDataURL('image/png'); a.click();
};
document.getElementById('btn-vmin').onclick = (e) => { e.stopPropagation(); document.getElementById('views').classList.toggle('min'); };
document.getElementById('chk-hq').onchange = (e) => { HQ = e.target.checked; setPixelRatio(); resize(); };

// ------------------------------------------------------------------ numbered floor markers in the dollhouse
const MARKERS = ['enter', 'sink', 'stool', 'dining', 'sofa', 'deck'].map((name, i) => {
  const el = document.createElement('button'); el.className = 'marker'; el.textContent = i + 1;
  el.title = document.querySelector(`#views button[data-view="${name}"]`).textContent.trim().replace(/^\d/, '');
  el.onclick = () => setView(name); document.getElementById('app').appendChild(el);
  const p = VIEWS[name].pos.clone(); p.y = 0.02;
  return { el, p };
});
const _v = new THREE.Vector3();
function placeMarkers() {
  const show = mode === 'doll' && !tween;
  for (const m of MARKERS) {
    if (!show) { m.el.style.display = 'none'; continue; }
    _v.copy(m.p).project(camera);
    m.el.style.display = 'flex';
    m.el.style.transform = `translate(${(_v.x * 0.5 + 0.5) * canvas.clientWidth}px, ${(-_v.y * 0.5 + 0.5) * canvas.clientHeight}px) translate(-50%, -50%)`;
  }
}
// ------------------------------------------------------------------ measurements overlay
const DIM_COLOR = '#1f5fbf';
const dimMat = new LineMaterial({ color: DIM_COLOR, linewidth: 2, depthTest: true, transparent: true, opacity: 0.95 });
const dimRoot = new THREE.Group(); dimRoot.visible = false; scene.add(dimRoot);
const dimGroups = {};
const labels = [];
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
for (const d of DIMS) {
  const key = d.wall || 'ALL';
  if (!dimGroups[key]) { dimGroups[key] = { pos: [], group: new THREE.Group() }; dimRoot.add(dimGroups[key].group); }
  const a = B(...d.a), b = B(...d.b);
  const dir = b.clone().sub(a).normalize();
  // tick direction: perpendicular, horizontal for horizontal dims, along x/z for vertical dims
  let tick = d.vert ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0).cross(dir).normalize();
  if (!d.vert && d.a[2] > 0.3 && d.a[2] < 2.0) tick = new THREE.Vector3(0, 1, 0);
  const tl = 0.07;
  const P = dimGroups[key].pos;
  P.push(...a.toArray(), ...b.toArray());
  for (const e of [a, b]) { P.push(...e.clone().addScaledVector(tick, -tl).toArray(), ...e.clone().addScaledVector(tick, tl).toArray()); }
  const sp = labelSprite(d.t);
  const mid = a.clone().add(b).multiplyScalar(0.5);
  mid.y += d.a[2] < 0.1 && !d.vert ? 0.16 : (d.a[2] > 2.5 && !d.vert ? -0.13 : 0.07);
  if (d.vert) mid.x += 0.02;
  sp.position.copy(mid); sp.userData.anchor = mid.clone(); sp.userData.key = key; dimGroups[key].group.add(sp); labels.push(sp);
}
for (const k in dimGroups) {
  const geo = new LineSegmentsGeometry(); geo.setPositions(dimGroups[k].pos);
  const ln = new LineSegments2(geo, dimMat); ln.renderOrder = 19; dimGroups[k].group.add(ln);
}
let dimsOn = false;
const _p = new THREE.Vector3(), _toCam = new THREE.Vector3();
function sizeLabels() {
  // constant on-screen size, pulled slightly towards the camera so the surface they label doesn't clip them,
  // and greedy de-cluttering: a label that would overlap one already placed is hidden (list order = priority)
  const W = canvas.clientWidth, H = canvas.clientHeight, p11 = camera.projectionMatrix.elements[5];
  const PX = 20, sy = (PX * 2) / (p11 * H);
  const placed = [];
  for (const sp of labels) {
    const grpVisible = dimGroups[sp.userData.key].group.visible;
    if (!grpVisible) continue;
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
  dimRoot.visible = dimsOn;
  if (!dimsOn) return;
  for (const k in dimGroups) {
    let vis = true;
    if (mode === 'doll' && k !== 'ALL') {
      const d = camera.position.clone().sub(roomCenter); d.y = 0; d.normalize();
      vis = d.dot(WALL_NORMALS[k]) <= 0.18;
    }
    dimGroups[k].group.visible = vis;
  }
}
function setDims(on) {
  dimsOn = on; document.getElementById('btn-dims').classList.toggle('on', on); updateDimVisibility(); invalidate();
}
document.getElementById('btn-dims').addEventListener('click', () => setDims(!dimsOn));
window.addEventListener('keydown', (e) => { if (e.key === 'm' || e.key === 'M') setDims(!dimsOn); });
// ------------------------------------------------------------------ render loop
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); dimMat.resolution.set(w, h); invalidate();
}
window.addEventListener('resize', resize); resize();
renderer.toneMappingExposure = EXPOSURE_DOLL;
function loop(now) {
  requestAnimationFrame(loop);
  if (tween) { tween(now); needsRender = true; }
  if (mode === 'doll' && controls.enabled) controls.update();
  if (mode !== 'doll' || !controls.enabled) controls.autoRotate = false;
  if (!needsRender) return;
  needsRender = false;
  if (dimsOn) { updateDimVisibility(); sizeLabels(); }
  renderer.render(scene, camera);
  placeMarkers();
}
requestAnimationFrame(loop);
window.__app = { setView, applyState, state, renderer, scene, camera, updateProbe, invalidate, COPIES, setDims, checkVersion, BUILD };
