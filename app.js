// Atlante 3D dei punti — visore leggero.
// Dati: Acu361 (CC BY-SA 4.0) — vedi data/ATTRIBUTIONS.md. Codice: MIT.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';

// ---------------------------------------------------------------------------
// Costanti
// ---------------------------------------------------------------------------

// Colori dei 14 canali (da Acu361, site/src/palette.ts, MIT): scelti perché i canali vicini siano ben distinguibili.
const MERIDIANS = [
  { code: 'LU', color: '#d9648a' }, { code: 'LI', color: '#a63c8c' }, { code: 'ST', color: '#8b5a2e' },
  { code: 'SP', color: '#b5880f' }, { code: 'HT', color: '#d2453b' }, { code: 'SI', color: '#3d8fd6' },
  { code: 'BL', color: '#1f5e55' }, { code: 'KI', color: '#2c4fa8' }, { code: 'PC', color: '#3f4e5e' },
  { code: 'TE', color: '#e57a2e' }, { code: 'GB', color: '#6e4bb3' }, { code: 'LR', color: '#1e9aa0' },
  { code: 'GV', color: '#3e9a5e' }, { code: 'CV', color: '#7a8b2a' },
];
const MER = new Map(MERIDIANS.map((m) => [m.code, m]));

// Sigle alternative diffuse a livello internazionale, valide in ogni lingua.
// Ogni file di lingua può aggiungerne altre ("meridians.XX.aliases").
const BUILTIN_ALIASES = {
  TE: ['TW', 'SJ', 'TH', 'TB'], LR: ['LV', 'LIV'], GV: ['DU'], CV: ['REN'], HT: ['HE'], BL: ['UB'],
};

const SKIN_COLOR = 0xe6d8c6;
const GARMENT_COLOR = 0xa9a39b;
const SKIN_INSIDE_COLOR = 0xcfbca6;
// Zona coperta dal telo: i triangoli della pelle qui sotto non vengono disegnati (come in Acu361).
const COVERED = { x: [-35, 35], y: [720, 840], z: [-3, 115] };
const BODY_CENTER = new THREE.Vector3(0, 880, 0);
const BODY_HEIGHT = 1760;
const FOV = 30;
const POINT_PX = 4.2;      // raggio dei punti da vicino, in pixel sullo schermo
// Oltre questa dimensione (mm sul corpo) i punti smettono di crescere e si rimpiccioliscono con lo zoom,
// così da lontano non coprono il corpo.
const POINT_MAX_MM = 6;
const POINT_MIN_MM = 1.6;
const PICK_PX = 22;        // tolleranza del tocco, in pixel
const FOCUS_DIST = 520;    // distanza della camera quando si vola su un punto (mm)

const $ = (id) => document.getElementById(id);
const LS_LANG = 'atlante.lang';
const DEFAULT_LANG = 'it';
// icona "focus": mostra solo questo canale
const FOCUS_ICON = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="12" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="2.2" fill="currentColor"/><path d="M12 1.5v4M12 18.5v4M1.5 12h4M18.5 12h4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
// Canali collaterali: convenzione dei colori, dal più superficiale al più profondo.
// Quando se ne mostra almeno uno, il canale principale diventa nero.
// "internal": corrono dentro il corpo, quindi la pelle diventa semitrasparente da sola.
const COLL_TYPES = [
  { key: 'jing_jin', color: '#2f9e44', dark: '#1d6b2f', internal: false }, // tendino-muscolari (superficiali): verde, a fasce
  { key: 'luo_trans', color: '#1fa2e0', internal: true }, // luò trasversali: azzurro
  { key: 'luo_long', color: '#1f3fbf', internal: true },  // luò longitudinali: blu
  { key: 'jing_bie', color: '#d23c3c', internal: true },  // divergenti (profondi): rosso
];
const MAIN_DARK = '#1b1814';

// ---------------------------------------------------------------------------
// Stato
// ---------------------------------------------------------------------------
const S = {
  langs: [], lang: 'it', T: {},       // T = contenuto del file di lingua
  points: [],                         // 670 punti (con lato)
  codes: [],                          // 361 codici (uno per punto, lati raggruppati)
  byCode: new Map(), byId: new Map(),
  hidden: new Set(),                  // canali nascosti
  selected: null,                     // codice selezionato
  transparent: false,
  collData: null,                     // data/collaterals.json
  collOn: new Set(),                  // tipi di collaterali accesi (restano scelti cambiando canale)
  mainOn: true,                       // canale principale visibile (spento: restano solo i secondari)
  autoSkin: false,                    // pelle resa trasparente dai collaterali, non dall'utente
  darkMain: null,                     // canale disegnato in nero
  contacts: new Set(),                // punti di altri canali toccati dai collaterali accesi: visibili anche se il loro canale è nascosto
};

// ---------------------------------------------------------------------------
// Utilità
// ---------------------------------------------------------------------------
const norm = (s) => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[\s\-_.·']/g, '');
const t = (key, vars) => {
  let s = S.T.ui?.[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
  return s;
};
const merName = (code) => S.T.meridians?.[code]?.name || code;
const merAbbr = (code) => S.T.meridians?.[code]?.abbr || code;
const localCode = (c) => {
  const abbr = merAbbr(c.meridian);
  return abbr && abbr !== c.meridian ? `${abbr}${c.index}` : '';
};
// codice da mostrare nella lingua scelta: la sigla locale è il codice principale (C3),
// il codice WHO (HT3) resta come riferimento secondario; dove non c'è sigla locale si usa il WHO
const codeMain = (c) => localCode(c) || c.code;
const pointText = (code) => S.T.points?.[code] || {};
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));

async function fetchJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}
async function fetchBin(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.arrayBuffer();
}

// Lettore minimo di file GLB (una mesh, posizioni + normali + indici, senza compressione).
function parseGLB(buf) {
  const dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 0x46546c67) throw new Error('GLB non valido');
  const jsonLen = dv.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jsonLen)));
  const binStart = 20 + jsonLen + 8;
  const COMP = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array };
  const SIZE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const read = (i) => {
    const a = json.accessors[i], bv = json.bufferViews[a.bufferView], T = COMP[a.componentType];
    const off = binStart + (bv.byteOffset || 0) + (a.byteOffset || 0);
    return new T(buf.slice(off, off + a.count * SIZE[a.type] * T.BYTES_PER_ELEMENT));
  };
  const prim = json.meshes[0].primitives[0];
  return { position: read(prim.attributes.POSITION), normal: read(prim.attributes.NORMAL), index: read(prim.indices) };
}

// La pelle è fatta di zone cucite insieme: lungo le cuciture ci sono vertici doppi con normali diverse,
// che danno macchie di luce. Qui i vertici nella stessa posizione (entro 0,05 mm) prendono la normale media.
function smoothSeams(position, normal) {
  const key = (i) => `${Math.round(position[i * 3] * 20)},${Math.round(position[i * 3 + 1] * 20)},${Math.round(position[i * 3 + 2] * 20)}`;
  const sums = new Map();
  const n = position.length / 3;
  for (let i = 0; i < n; i++) {
    const k = key(i);
    const a = sums.get(k) || [0, 0, 0];
    a[0] += normal[i * 3]; a[1] += normal[i * 3 + 1]; a[2] += normal[i * 3 + 2];
    sums.set(k, a);
  }
  for (let i = 0; i < n; i++) {
    const a = sums.get(key(i)), l = Math.hypot(a[0], a[1], a[2]) || 1;
    normal[i * 3] = a[0] / l; normal[i * 3 + 1] = a[1] / l; normal[i * 3 + 2] = a[2] / l;
  }
}

// 84 triangoli della pelle hanno il verso opposto agli altri: il disegno li scarta come "retro" e le normali
// dei vertici vicini ne escono storte, con macchie scure (spalla destra, petto, viso, polsi, caviglie).
// Qui si girano quei triangoli e si ricalcolano le normali dalle facce (pesate per area).
function fixWinding({ position: P, normal: N, index: I }) {
  const acc = new Float32Array(N.length);
  for (let t = 0; t < I.length; t += 3) {
    const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3;
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2];
    const vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    if (nx * (N[a] + N[b] + N[c]) + ny * (N[a + 1] + N[b + 1] + N[c + 1]) + nz * (N[a + 2] + N[b + 2] + N[c + 2]) < 0) {
      const tmp = I[t + 1]; I[t + 1] = I[t + 2]; I[t + 2] = tmp;
      nx = -nx; ny = -ny; nz = -nz;
    }
    for (const v of [a, b, c]) { acc[v] += nx; acc[v + 1] += ny; acc[v + 2] += nz; }
  }
  for (let i = 0; i < N.length; i += 3) {
    const l = Math.hypot(acc[i], acc[i + 1], acc[i + 2]);
    if (l > 0) { N[i] = acc[i] / l; N[i + 1] = acc[i + 1] / l; N[i + 2] = acc[i + 2] / l; }
  }
}

function makeGeometry({ position, normal, index }, dropCovered) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(position, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  let idx = index;
  if (dropCovered) {
    const inside = (i) => {
      const x = position[i * 3], y = position[i * 3 + 1], z = position[i * 3 + 2];
      return x > COVERED.x[0] && x < COVERED.x[1] && y > COVERED.y[0] && y < COVERED.y[1] && z > COVERED.z[0] && z < COVERED.z[1];
    };
    const keep = [];
    for (let i = 0; i < index.length; i += 3) {
      const a = index[i], b = index[i + 1], c = index[i + 2];
      if (!inside(a) && !inside(b) && !inside(c)) keep.push(a, b, c);
    }
    idx = new Uint32Array(keep);
  }
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeBoundingSphere();
  g.computeBoundingBox();
  return g;
}

// ---------------------------------------------------------------------------
// Scena
// ---------------------------------------------------------------------------
const canvas = $('scene');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, stencil: true, powerPreference: 'high-performance' });
} catch (e) {
  showFatal('webgl_error');
  throw e;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(FOV, 1, 10, 20000);
scene.add(camera);
scene.add(new THREE.HemisphereLight(0xfffaf2, 0x8a7d6e, 1.9));
const key = new THREE.DirectionalLight(0xffffff, 1.5);
key.position.set(-0.5, 0.8, 1);
camera.add(key);
const keyTarget = new THREE.Object3D(); keyTarget.position.set(0, 0, -1);
camera.add(keyTarget); key.target = keyTarget;

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.12;
controls.rotateSpeed = 0.8;
controls.minDistance = 120;
controls.maxDistance = 6000;
controls.target.copy(BODY_CENTER);

const skinMat = new THREE.MeshLambertMaterial({ color: SKIN_COLOR });
// Lato interno della pelle, in tinta carne uniforme. La pelle del modello ha fessure tra le zone del corpo,
// alcuni triangoli rovesciati e le orbite aperte: senza questo strato, attraverso quei buchi si vedrebbe
// l'interno del corpo (macchie) e i punti dall'altro lato del cranio.
const skinInsideMat = new THREE.MeshBasicMaterial({ color: SKIN_INSIDE_COLOR, side: THREE.BackSide });
// Il telo copre il bacino ma non deve nascondere i punti e i canali che stanno sotto:
// punti e linee marcano lo stencil, e il telo (disegnato per ultimo) non disegna sopra quei pixel.
const ON_TOP = {
  stencilWrite: true, stencilRef: 1,
  stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
};
const garmentMat = new THREE.MeshLambertMaterial({
  color: GARMENT_COLOR, side: THREE.DoubleSide, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc,
  stencilFail: THREE.KeepStencilOp, stencilZFail: THREE.KeepStencilOp, stencilZPass: THREE.KeepStencilOp,
});
let skinMesh, skinInside, garmentMesh, skinPos, skinNrm;

const domeGeo = new THREE.SphereGeometry(1, 16, 6, 0, Math.PI * 2, 0, Math.PI / 2); // calotta superiore
const pointMeshes = new Map(); // canale -> InstancedMesh
const lineMeshes = new Map();  // canale -> LineSegments2
const lineMats = [];
const highlight = new THREE.Group();
scene.add(highlight);
// anello attorno al punto selezionato: due corone sempre rivolte verso la camera
const ringGeo = new THREE.RingGeometry(2.15, 2.9, 40);
const ringInnerGeo = new THREE.RingGeometry(1.75, 2.15, 40);
const ringMat = new THREE.MeshBasicMaterial({ color: 0x1b1814, side: THREE.DoubleSide, ...ON_TOP });
const ringInnerMat = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, ...ON_TOP });

let dirty = true;
const requestRender = () => { dirty = true; };
controls.addEventListener('change', requestRender);

let pointRadius = 0;
function currentPointRadius() {
  const d = camera.position.distanceTo(controls.target);
  const mmPerPx = (2 * d * Math.tan(THREE.MathUtils.degToRad(FOV) / 2)) / Math.max(canvas.clientHeight, 1);
  return THREE.MathUtils.clamp(POINT_PX * mmPerPx, POINT_MIN_MM, POINT_MAX_MM);
}
const _m = new THREE.Matrix4(), _s = new THREE.Vector3(), _pos = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0);
// un canale si disegna se è in vista e il principale non è stato spento dal riquadro dei secondari
const mainShown = (m) => S.mainOn && !S.hidden.has(m);

function updatePointScale(force) {
  const r = currentPointRadius();
  if (!force && Math.abs(r - pointRadius) / r < 0.02) return;
  pointRadius = r;
  for (const [code, mesh] of pointMeshes) {
    mesh.userData.points.forEach((p, i) => {
      const k = p.code === S.selected ? 1.7 : 1;
      // di un canale nascosto si vedono solo i punti toccati dai collaterali
      _s.setScalar(mainShown(p.meridian) || S.contacts.has(p.code) ? r * k : 0);
      // mezza sfera appoggiata sulla pelle e orientata verso l'esterno: da fuori sembra un pallino,
      // dall'interno (orbite, fessure) non spunta nulla
      if (!p.q) p.q = new THREE.Quaternion().setFromUnitVectors(_up, pointNormal(p));
      _pos.copy(p.v).addScaledVector(pointNormal(p), r * k * 0.15);
      _m.compose(_pos, p.q, _s);
      mesh.setMatrixAt(i, _m);
    });
    mesh.instanceMatrix.needsUpdate = true;
  }
  highlight.children.forEach((h) => {
    h.scale.setScalar(r);
    h.position.copy(h.userData.p.v).addScaledVector(pointNormal(h.userData.p), r * 1.1);
  });
}

function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / Math.max(h, 1);
  camera.updateProjectionMatrix();
  for (const m of lineMats) m.resolution.set(w, h);
  requestRender();
}
window.addEventListener('resize', resize);

// animazione della camera
let tween = null;
function flyTo(target, position, dur = 750) {
  tween = {
    t0: performance.now(), dur,
    p0: camera.position.clone(), p1: position.clone(),
    q0: controls.target.clone(), q1: target.clone(),
  };
  requestRender();
}
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const _d0 = new THREE.Vector3(), _d1 = new THREE.Vector3();
function stepTween(now) {
  const k = Math.min(1, (now - tween.t0) / tween.dur), e = ease(k);
  controls.target.lerpVectors(tween.q0, tween.q1, e);
  // la camera gira attorno al bersaglio invece di attraversare il corpo
  _d0.copy(tween.p0).sub(tween.q0); _d1.copy(tween.p1).sub(tween.q1);
  const l0 = _d0.length(), l1 = _d1.length();
  const dir = _d0.normalize().lerp(_d1.normalize(), e);
  if (dir.lengthSq() < 1e-6) dir.set(0, 0, 1);
  camera.position.copy(controls.target).addScaledVector(dir.normalize(), l0 + (l1 - l0) * e);
  camera.lookAt(controls.target);
  if (k >= 1) tween = null;
  dirty = true;
}

function loop(now) {
  requestAnimationFrame(loop);
  if (tween) stepTween(now);
  controls.update();
  if (!dirty) return;
  dirty = false;
  updatePointScale(false);
  for (const h of highlight.children) h.quaternion.copy(camera.quaternion);
  renderer.render(scene, camera);
}

// viste predefinite
function viewDistance() {
  const tanH = Math.tan(THREE.MathUtils.degToRad(FOV) / 2);
  const byH = (BODY_HEIGHT * 1.08) / 2 / tanH;
  const byW = 900 / 2 / (tanH * camera.aspect);
  return Math.max(byH, byW);
}
function goView(name, animate = true) {
  const d = viewDistance();
  const dir = { front: [0, 0, 1], back: [0, 0, -1], left: [1, 0, 0], right: [-1, 0, 0] }[name] || [0, 0, 1];
  const pos = BODY_CENTER.clone().add(new THREE.Vector3(...dir).multiplyScalar(d));
  if (animate) flyTo(BODY_CENTER, pos);
  else { camera.position.copy(pos); controls.target.copy(BODY_CENTER); controls.update(); requestRender(); }
}

// normale della pelle nel punto (vertice più vicino)
function normalAt(v) {
  let best = Infinity, bi = 0;
  for (let i = 0; i < skinPos.length; i += 3) {
    const dx = skinPos[i] - v.x, dy = skinPos[i + 1] - v.y, dz = skinPos[i + 2] - v.z;
    const d = dx * dx + dy * dy + dz * dz;
    if (d < best) { best = d; bi = i; }
  }
  return new THREE.Vector3(skinNrm[bi], skinNrm[bi + 1], skinNrm[bi + 2]).normalize();
}
function pointNormal(p) { return p.n || (p.n = normalAt(p.v)); }

function flyToPoint(p) {
  const n = pointNormal(p).clone();
  // evita di guardare esattamente dall'alto o dal basso
  if (Math.abs(n.y) > 0.8) {
    const h = new THREE.Vector3(p.v.x, 0, p.v.z);
    if (h.lengthSq() < 1) h.set(0, 0, 1);
    n.lerp(h.normalize(), 0.5).normalize();
  }
  flyTo(p.v, p.v.clone().addScaledVector(n, FOCUS_DIST));
}

// ---------------------------------------------------------------------------
// Costruzione di punti e canali
// ---------------------------------------------------------------------------
function buildPoints(data, tones) {
  for (const raw of data.points) {
    const p = { ...raw, v: new THREE.Vector3(...raw.pos) };
    S.points.push(p);
    S.byId.set(p.id, p);
    if (!S.byCode.has(p.code)) {
      const c = { code: p.code, meridian: p.meridian, index: p.index, name_pinyin: p.name_pinyin, name_zh: p.name_zh, sides: [] };
      c.pinyin = tones?.[p.code] || p.name_pinyin; // con i segni dei toni (data/pinyin.json)
      S.byCode.set(p.code, c);
      S.codes.push(c);
    }
    S.byCode.get(p.code).sides.push(p);
  }
  for (const m of MERIDIANS) {
    const pts = S.points.filter((p) => p.meridian === m.code);
    const mesh = new THREE.InstancedMesh(domeGeo, new THREE.MeshLambertMaterial({ color: m.color, emissive: m.color, emissiveIntensity: 0.25, ...ON_TOP }), pts.length);
    mesh.userData.points = pts;
    mesh.frustumCulled = false;
    mesh.renderOrder = 2;
    pointMeshes.set(m.code, mesh);
    scene.add(mesh);
  }
}

function buildLines(data) {
  for (const m of MERIDIANS) {
    const entry = data.meridians[m.code];
    if (!entry) continue;
    const pos = [];
    for (const segs of Object.values(entry.lines)) {
      for (const seg of segs) {
        const P = seg.points;
        for (let i = 0; i + 1 < P.length; i++) pos.push(...P[i], ...P[i + 1]);
      }
    }
    const geo = new LineSegmentsGeometry();
    geo.setPositions(pos);
    const mat = new LineMaterial({ color: m.color, linewidth: 2.2, worldUnits: false, ...ON_TOP });
    lineMats.push(mat);
    const line = new LineSegments2(geo, mat);
    line.renderOrder = 1;
    lineMeshes.set(m.code, line);
    scene.add(line);
  }
}

function applyVisibility() {
  for (const m of MERIDIANS) {
    if (lineMeshes.get(m.code)) lineMeshes.get(m.code).visible = mainShown(m.code);
  }
  renderMeridianList();
  updateCollaterals(); // aggiorna anche i punti (vedi refreshPoints)
  requestRender();
}

function refreshPoints() {
  for (const [code, mesh] of pointMeshes) {
    mesh.visible = mainShown(code) || mesh.userData.points.some((p) => S.contacts.has(p.code));
  }
  updatePointScale(true);
}

function setTransparent(on) {
  S.transparent = on;
  for (const m of [skinMat, garmentMat]) {
    m.transparent = on; m.opacity = on ? 0.38 : 1; m.depthWrite = !on; m.needsUpdate = true;
  }
  skinInside.visible = !on;
  $('skinBtn').setAttribute('aria-pressed', String(on));
  requestRender();
}

// ---------------------------------------------------------------------------
// Selezione via tocco / clic
// ---------------------------------------------------------------------------
const raycaster = new THREE.Raycaster();
const _v = new THREE.Vector3(), _dir = new THREE.Vector3(), _tgt = new THREE.Vector3();
function occluded(p) {
  // bersaglio appena fuori dalla pelle: da fuori la pelle sotto il punto non conta,
  // da dentro (attraverso orbite o fessure) la pelle nasconde il punto
  _tgt.copy(p.v).addScaledVector(pointNormal(p), 4);
  _dir.copy(_tgt).sub(camera.position);
  const dist = _dir.length();
  raycaster.set(camera.position, _dir.normalize());
  raycaster.near = 0; raycaster.far = dist - 1;
  // il telo non nasconde i punti; il lato interno sì (orbite, fessure)
  return raycaster.intersectObjects(S.transparent ? [skinMesh] : [skinMesh, skinInside], false).length > 0;
}
function pickAt(clientX, clientY, radius = PICK_PX) {
  const rect = canvas.getBoundingClientRect();
  const x = clientX - rect.left, y = clientY - rect.top, w = rect.width, h = rect.height;
  const cands = [];
  for (const p of S.points) {
    if (!mainShown(p.meridian) && !S.contacts.has(p.code)) continue;
    _v.copy(p.v).project(camera);
    if (_v.z > 1 || _v.z < -1) continue;
    const sx = (_v.x + 1) / 2 * w, sy = (1 - _v.y) / 2 * h;
    const d2 = (sx - x) ** 2 + (sy - y) ** 2;
    if (d2 <= radius * radius) cands.push([d2, p]);
  }
  cands.sort((a, b) => a[0] - b[0]);
  let fallback = null;
  for (const [, p] of cands.slice(0, 10)) {
    if (!occluded(p)) return p;
    if (S.transparent && !fallback) fallback = p;
  }
  return fallback;
}

let down = null;
canvas.addEventListener('pointerdown', (e) => {
  down = { x: e.clientX, y: e.clientY, t: performance.now() };
  tween = null;
  closeSearch(true);
  closePanels();
});
canvas.addEventListener('pointerup', (e) => {
  if (!down) return;
  const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
  const quick = performance.now() - down.t < 600;
  down = null;
  if (moved > 7 || !quick) return;
  const p = pickAt(e.clientX, e.clientY, e.pointerType === 'mouse' ? 14 : PICK_PX);
  if (p) select(p.code, { side: p, fly: false });
});

// suggerimento al passaggio del mouse (solo con il mouse)
let hoverTimer = 0;
const tip = $('tooltip');
canvas.addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'mouse' || e.buttons) { tip.hidden = true; return; }
  const now = performance.now();
  if (now - hoverTimer < 70) return;
  hoverTimer = now;
  const p = pickAt(e.clientX, e.clientY, 12);
  if (!p) { tip.hidden = true; canvas.style.cursor = ''; return; }
  const c = S.byCode.get(p.code);
  tip.textContent = `${codeMain(c)} — ${pointText(p.code).name || c.pinyin}`;
  tip.style.left = e.clientX + 'px'; tip.style.top = e.clientY + 'px';
  tip.hidden = false; canvas.style.cursor = 'pointer';
});
canvas.addEventListener('pointerleave', () => { tip.hidden = true; });

// ---------------------------------------------------------------------------
// Punto selezionato
// ---------------------------------------------------------------------------
function select(code, { side = null, fly = true, reveal = true } = {}) {
  const c = S.byCode.get(code);
  if (!c) return;
  S.selected = code;
  // un punto toccato dai collaterali si apre senza mostrare tutto il suo canale: si resta sul canale in vista
  if (reveal && S.hidden.has(c.meridian) && !S.contacts.has(code)) { S.hidden.delete(c.meridian); applyVisibility(); }

  // anello attorno a tutti i lati del punto
  highlight.clear();
  for (const p of c.sides) {
    for (const [g, mat] of [[ringGeo, ringMat], [ringInnerGeo, ringInnerMat]]) {
      const ring = new THREE.Mesh(g, mat);
      ring.userData.p = p; ring.renderOrder = 3;
      highlight.add(ring);
    }
  }
  updatePointScale(true);

  if (fly) {
    // il lato più rivolto verso la camera
    let best = side, bestDot = -Infinity;
    if (!best) for (const p of c.sides) {
      const d = pointNormal(p).dot(_v.copy(camera.position).sub(p.v).normalize());
      if (d > bestDot) { bestDot = d; best = p; }
    }
    flyToPoint(best);
  }
  history.replaceState(null, '', '#' + code);
  renderCard();
  requestRender();
}

function deselect() {
  S.selected = null;
  highlight.clear();
  updatePointScale(true);
  $('card').hidden = true;
  document.body.classList.remove('has-card');
  history.replaceState(null, '', location.pathname + location.search);
  requestRender();
}

function neighbours(c) {
  const list = S.codes.filter((x) => x.meridian === c.meridian).sort((a, b) => a.index - b.index);
  const i = list.indexOf(c);
  return [list[i - 1] || null, list[i + 1] || null];
}

function renderCard() {
  const c = S.byCode.get(S.selected);
  if (!c) return;
  const color = MER.get(c.meridian).color;
  const txt = pointText(c.code);
  $('cardBar').style.background = color;
  // sigla, pinyin e cinese sulla stessa riga: «R27 Shūfǔ 俞府»
  $('cardCode').innerHTML = `${esc(codeMain(c))}<span class="py">${esc(c.pinyin)}</span><span class="zh" lang="zh">${esc(c.name_zh)}</span>`;
  $('cardLocalName').textContent = txt.name || '';
  $('cardMeridian').innerHTML = `<i style="background:${color}"></i>${esc(merName(c.meridian))}`;
  $('cardMeridian').title = t('only_this');
  $('cardSide').textContent = c.sides.length > 1 ? t('bilateral') : t('midline');
  const parts = [];
  for (const [k, label] of [['location', 'location'], ['notes', 'notes']]) {
    if (txt[k]) parts.push(`<h3>${esc(t(label))}</h3><p>${richText(txt[k])}</p>`);
  }
  if (txt.location && S.T.ui?.location_note) parts.push(`<p class="source">${esc(t('location_note'))}</p>`);
  if (!txt.location) parts.push(`<p class="source">${esc(t('location_missing'))}</p>`);
  $('cardText').innerHTML = parts.join('');
  const [prev, next] = neighbours(c);
  $('prevBtn').textContent = prev ? `◀ ${codeMain(prev)}` : '◀';
  $('nextBtn').textContent = next ? `${codeMain(next)} ▶` : '▶';
  $('prevBtn').title = t('previous'); $('nextBtn').title = t('next');
  $('prevBtn').disabled = !prev; $('nextBtn').disabled = !next;
  $('prevBtn').onclick = () => prev && select(prev.code);
  $('nextBtn').onclick = () => next && select(next.code);
  $('card').hidden = false;
  document.body.classList.add('has-card');
}

// Testi dei punti: {ST36} diventa un rimando cliccabile, scritto con la sigla della lingua scelta (S36).
function richText(str) {
  return esc(str).replace(/\{([A-Z]{2}\d+)\}/g, (m, code) => {
    const c = S.byCode.get(code);
    return c ? `<button type="button" class="ref" data-code="${c.code}">${esc(codeMain(c))}</button>` : esc(code);
  });
}
$('cardText').addEventListener('click', (e) => {
  const b = e.target.closest('.ref');
  if (b) select(b.dataset.code);
});

$('cardClose').addEventListener('click', deselect);
$('cardMeridian').addEventListener('click', () => {
  const c = S.byCode.get(S.selected);
  if (c) showOnly(c.meridian, false);
});

// ---------------------------------------------------------------------------
// Pannello canali e viste
// ---------------------------------------------------------------------------
function renderMeridianList() {
  const ul = $('meridianList');
  ul.innerHTML = '';
  for (const m of MERIDIANS) {
    const li = document.createElement('li');
    li.className = S.hidden.has(m.code) ? 'off' : '';
    li.innerHTML = `<span class="sw" style="background:${m.color}"></span><span>${esc(merName(m.code))}</span>
      <span class="abbr">${esc(merAbbr(m.code))}</span><button class="only" type="button" title="${esc(t('only_this'))}" aria-label="${esc(t('only_this'))}">${FOCUS_ICON}</button>`;
    li.addEventListener('click', (e) => {
      if (e.target.closest('.only')) { closePanels(); showOnly(m.code, true); return; }
      if (S.hidden.has(m.code)) S.hidden.delete(m.code); else S.hidden.add(m.code);
      applyVisibility();
    });
    ul.appendChild(li);
  }
}
function showOnly(code, fly) {
  S.hidden = new Set(MERIDIANS.map((m) => m.code).filter((c) => c !== code));
  applyVisibility();
  if (fly) {
    // davanti o dietro, a seconda di dove corre il canale
    const pts = S.points.filter((p) => p.meridian === code);
    const z = pts.reduce((s, p) => s + p.v.z, 0) / pts.length;
    goView(z < -40 ? 'back' : 'front');
  }
}
$('allBtn').addEventListener('click', () => { S.hidden.clear(); applyVisibility(); });
$('noneBtn').addEventListener('click', () => { S.hidden = new Set(MERIDIANS.map((m) => m.code)); applyVisibility(); });

function togglePanel(id) {
  const el = $(id), willOpen = el.hidden;
  closePanels();
  el.hidden = !willOpen;
  $(id === 'meridiansPanel' ? 'meridiansBtn' : 'viewsBtn').classList.toggle('active', willOpen);
}
function closePanels() {
  $('meridiansPanel').hidden = true; $('viewsPanel').hidden = true;
  $('meridiansBtn').classList.remove('active'); $('viewsBtn').classList.remove('active');
}
$('meridiansBtn').addEventListener('click', () => togglePanel('meridiansPanel'));
$('viewsBtn').addEventListener('click', () => togglePanel('viewsPanel'));
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => { goView(b.dataset.view); closePanels(); }));
$('skinBtn').addEventListener('click', () => { S.autoSkin = false; setTransparent(!S.transparent); });
// reset: tutti i canali, nessun punto selezionato, vista di fronte
$('resetBtn').addEventListener('click', () => {
  closePanels();
  closeSearch(true);
  S.hidden.clear();
  S.collOn.clear(); // anche i canali secondari tornano spenti
  S.mainOn = true;
  applyVisibility();
  if (S.selected) deselect();
  goView('front');
});
$('infoBtn').addEventListener('click', () => $('credits').showModal());

// ---------------------------------------------------------------------------
// Canali secondari (collaterali): valgono per tutti i canali in vista; il riquadro è sempre presente
// ---------------------------------------------------------------------------
const collMeshes = new Map(); // "LU:luo_long" -> LineSegments2 (o gruppo fasce + nodi per i jīng jīn)
const knotGeo = new THREE.SphereGeometry(3.2, 14, 10);

const visibleMeridians = () => MERIDIANS.filter((m) => !S.hidden.has(m.code)).map((m) => m.code);
const MULTI_DETAIL = 4; // con più canali in vista, i punti d'origine e d'arrivo si elencano fino a 4 canali

// jīng jīn: fasce sulla pelle (ogni campione ha bordo sinistro, centro e bordo destro) e nodi (結) alle articolazioni
function bandMesh(d, type) {
  const pos = [], idx = [];
  for (const bands of Object.values(d.bands)) {
    for (const band of bands) {
      const base = pos.length / 3;
      for (const smp of band) pos.push(...smp);
      for (let i = 0; i + 1 < band.length; i++) {
        const a = base + i * 3, b = a + 3;
        idx.push(a, a + 1, b, a + 1, b + 1, b, a + 1, a + 2, b + 1, a + 2, b + 2, b + 1);
      }
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx);
  const band = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
    color: type.color, transparent: true, opacity: 0.45, depthWrite: false, side: THREE.DoubleSide,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, ...ON_TOP,
  }));
  band.renderOrder = 1;
  const knots = Object.values(d.knots).flat();
  const km = new THREE.InstancedMesh(knotGeo, new THREE.MeshLambertMaterial({ color: type.dark, ...ON_TOP }), knots.length);
  knots.forEach((p, i) => km.setMatrixAt(i, new THREE.Matrix4().makeTranslation(p[0], p[1], p[2])));
  km.frustumCulled = false;
  km.renderOrder = 2;
  const g = new THREE.Group();
  g.add(band, km);
  return g;
}

function collMesh(code, type) {
  const k = `${code}:${type.key}`;
  if (collMeshes.has(k)) return collMeshes.get(k);
  const d = S.collData.meridians[code][type.key];
  if (d.bands) {
    const g = bandMesh(d, type);
    collMeshes.set(k, g);
    scene.add(g);
    return g;
  }
  const pos = [];
  for (const lines of Object.values(d.lines)) {
    for (const P of lines) for (let i = 0; i + 1 < P.length; i++) pos.push(...P[i], ...P[i + 1]);
  }
  const geo = new LineSegmentsGeometry();
  geo.setPositions(pos);
  const mat = new LineMaterial({ color: type.color, linewidth: 3, worldUnits: false, ...ON_TOP });
  mat.resolution.set(window.innerWidth, window.innerHeight);
  lineMats.push(mat);
  const mesh = new LineSegments2(geo, mat);
  mesh.renderOrder = 1;
  collMeshes.set(k, mesh);
  scene.add(mesh);
  return mesh;
}

function updateCollaterals() {
  const vis = visibleMeridians();
  const data = S.collData?.meridians || {};
  const chans = vis.filter((c) => data[c]);
  const avail = COLL_TYPES.filter((ct) => chans.some((c) => data[c][ct.key]));
  const on = avail.filter((ct) => S.collOn.has(ct.key));
  for (const mesh of collMeshes.values()) mesh.visible = false;
  const contacts = new Set();
  for (const ct of on) {
    for (const c of chans) {
      const d = data[c][ct.key];
      if (!d) continue;
      collMesh(c, ct).visible = true;
      // senza il principale restano visibili anche i suoi punti da cui i secondari partono o arrivano
      for (const x of S.mainOn ? contactsOf(d, c) : anchorsOf(d)) contacts.add(x);
    }
  }
  S.contacts = contacts;
  refreshPoints();
  // il principale diventa nero solo se è uno: con più canali ognuno tiene il suo colore, per riconoscerli
  setMainDark(on.length && vis.length === 1 ? vis[0] : null);
  autoSkin(on.some((ct) => ct.internal));
  renderCollPanel(chans, avail, on);
  requestRender();
}

// il canale principale diventa nero, così i collaterali colorati si distinguono
function setMainDark(code) {
  if (S.darkMain === code) return;
  S.darkMain = code;
  for (const m of MERIDIANS) {
    const c = m.code === code ? MAIN_DARK : m.color;
    lineMeshes.get(m.code)?.material.color.set(c);
    const pm = pointMeshes.get(m.code)?.material;
    if (pm) { pm.color.set(c); pm.emissive.set(c); }
  }
}

// i collaterali interni si vedono solo attraverso la pelle: la rende semitrasparente,
// e la riporta com'era quando si spengono (se nel frattempo l'utente non l'ha cambiata a mano)
function autoSkin(need) {
  if (need && !S.transparent) { S.autoSkin = true; setTransparent(true); }
  else if (!need && S.autoSkin) { S.autoSkin = false; setTransparent(false); }
}

// punti di altri canali toccati da un collaterale (compreso il punto d'arrivo del luò trasversale)
function contactsOf(d, code) {
  return anchorsOf(d).filter((c) => S.byCode.get(c)?.meridian !== code);
}
// tutti i punti citati da un collaterale: partenza, arrivo, contatti
function anchorsOf(d) {
  return [...new Set([...[].concat(d.from || []), ...(d.to ? [d.to] : []), ...(d.contacts || [])])];
}

function renderCollPanel(chans, avail, on) {
  $('collPanel').hidden = !avail.length;
  document.body.classList.toggle('has-coll', avail.length > 0);
  if (!avail.length) return;
  const data = S.collData.meridians;
  const single = chans.length === 1 ? data[chans[0]] : null;
  const ref = (code) => {
    const c = S.byCode.get(code);
    return c ? `<button type="button" class="ref" data-code="${c.code}">${esc(codeMain(c))}</button>` : esc(code);
  };
  const route = (d) => {
    const from = [].concat(d.from).map(ref).join(' ');
    return d.to ? `${from} → ${ref(d.to)}` : from;
  };
  const rows = [];
  // prima casella: il canale principale (nero se è uno solo con i secondari accesi, altrimenti i colori dei canali in vista)
  const cols = chans.map((c) => MER.get(c).color);
  const mainSw = single ? (on.length ? MAIN_DARK : cols[0]) : `linear-gradient(90deg, ${cols.length > 1 ? cols.join(', ') : `${cols[0]}, ${cols[0]}`})`;
  rows.push(`<li class="main-row"><label><input type="checkbox" data-main style="accent-color:${MAIN_DARK}"${S.mainOn ? ' checked' : ''}>
      <span class="sw" style="background:${mainSw}"></span><span>${esc(t('main_channel'))}</span></label></li>`);
  for (const ct of avail) {
    const isOn = S.collOn.has(ct.key);
    rows.push(`<li><label><input type="checkbox" data-type="${ct.key}" style="accent-color:${ct.color}"${isOn ? ' checked' : ''}>
      <span class="sw" style="background:${ct.color}"></span><span>${esc(t(ct.key))}</span></label>
      ${single ? `<span class="pts">${route(single[ct.key])}</span>` : ''}</li>`);
    if (!isOn) continue;
    if (single) {
      const d = single[ct.key];
      const more = (d.contacts || []).filter((c) => c !== d.to);
      if (more.length) rows.push(`<li class="contacts">${esc(t('touches'))} ${more.map(ref).join(' ')}</li>`);
    } else if (chans.length <= MULTI_DETAIL) {
      // più canali: da dove parte e dove arriva quello di ciascuno (es. P7 → IC4 · IC6 → P9)
      const parts = chans.filter((c) => data[c][ct.key]).map((c) => `<span class="route">${route(data[c][ct.key])}</span>`);
      rows.push(`<li class="contacts">${parts.join(' ')}</li>`);
    }
  }
  $('collList').innerHTML = rows.join('');
  // testo classico di ogni tipo, solo con un canale (luò longitudinale e trasversale hanno lo stesso passo)
  // dopo un passo, quelli di altri testi con il loro titolo (il grande luò dello Stomaco, dal Sùwèn)
  const texts = new Map();
  for (const ct of single ? avail : []) {
    const d = single[ct.key];
    if (!d.text_zh) continue;
    const g = texts.get(d.text_zh) || { labels: [], extra: [] };
    g.labels.push(t(ct.key));
    g.extra.push(...(d.extra || []));
    texts.set(d.text_zh, g);
  }
  const block = (title, zh) => `<h4>${esc(title)}</h4><p lang="zh">${esc(zh)}</p>`;
  $('collTexts').innerHTML = [...texts].map(([zh, g]) => block(g.labels.join(' · '), zh)
    + g.extra.map((x) => block(`${t(x.label)} · ${t(x.cite)}`, x.text_zh)).join('')).join('');
  $('collText').hidden = !texts.size;
}
// il riquadro si chiude sul titolo, per lasciare spazio al corpo
$('collToggle').addEventListener('click', () => {
  const open = $('collPanel').classList.toggle('collapsed') === false;
  $('collToggle').setAttribute('aria-expanded', String(open));
});
$('collList').addEventListener('change', (e) => {
  if (e.target.dataset && 'main' in e.target.dataset) { S.mainOn = e.target.checked; applyVisibility(); return; }
  const k = e.target.dataset?.type;
  if (!k) return;
  if (e.target.checked) S.collOn.add(k); else S.collOn.delete(k);
  updateCollaterals();
});
// i punti citati (es. il punto yuán del canale accoppiato) si selezionano senza perdere il canale in vista
$('collList').addEventListener('click', (e) => {
  const b = e.target.closest('.ref');
  if (b) select(b.dataset.code, { reveal: false });
});

// ---------------------------------------------------------------------------
// Ricerca: compatta, si apre al tocco. Cerca per codice (ST18, st 18, E36…), nome o carattere.
// ---------------------------------------------------------------------------
const searchBox = $('search'), input = $('searchInput'), results = $('results');
let searchIndex = [], merAliases = new Map(), activeIdx = -1, shown = [];

function buildSearchIndex() {
  merAliases = new Map();
  for (const m of MERIDIANS) {
    const set = new Set([m.code, ...(BUILTIN_ALIASES[m.code] || []), merAbbr(m.code), ...(S.T.meridians?.[m.code]?.aliases || [])]);
    for (const a of set) if (a) {
      const k = norm(a);
      if (!merAliases.has(k)) merAliases.set(k, []);
      if (!merAliases.get(k).includes(m.code)) merAliases.get(k).push(m.code);
    }
  }
  searchIndex = S.codes.map((c) => ({
    c,
    pinyin: norm(c.pinyin), // senza toni: «shufu» trova Shūfǔ
    zh: c.name_zh,
    local: norm(pointText(c.code).name),
  }));
}

// codice scritto in qualsiasi forma (ST36, S36, E36…) -> punto
function resolveCode(str) {
  const m = norm(str).match(/^([a-z]+)(\d+)$/);
  if (!m) return null;
  for (const mc of merAliases.get(m[1]) || []) {
    const c = S.codes.find((x) => x.meridian === mc && String(x.index) === m[2]);
    if (c) return c;
  }
  return null;
}

function search(qRaw) {
  const q = norm(qRaw);
  if (!q) return [];
  const out = new Map(); // code -> score
  const add = (code, score) => { if ((out.get(code) ?? -1) < score) out.set(code, score); };
  const rows = [];

  const m = q.match(/^([a-z]+)(\d+)?$/);
  if (m) {
    const mers = merAliases.get(m[1]) || [];
    for (const mc of mers) {
      if (!m[2]) {
        rows.push({ type: 'meridian', code: mc, score: 100 });
        for (const c of S.codes) if (c.meridian === mc) add(c.code, 70 - c.index / 100);
      } else {
        for (const c of S.codes) {
          if (c.meridian !== mc) continue;
          const n = String(c.index);
          if (n === m[2]) add(c.code, 100);
          else if (n.startsWith(m[2])) add(c.code, 80 - c.index / 100);
        }
      }
    }
  }
  if (/^\d+$/.test(q)) for (const c of S.codes) if (String(c.index) === q) add(c.code, 50);
  if (q.length >= 2) {
    for (const e of searchIndex) {
      if (e.pinyin.startsWith(q) || e.local.startsWith(q)) add(e.c.code, 60);
      else if (e.pinyin.includes(q) || (e.local && e.local.includes(q))) add(e.c.code, 40);
    }
  }
  for (const e of searchIndex) if (e.zh.includes(qRaw.trim()) && /[㐀-鿿]/.test(qRaw)) add(e.c.code, 60);

  const pts = [...out.entries()].sort((a, b) => b[1] - a[1]).slice(0, 60)
    .map(([code, score]) => ({ type: 'point', code, score }));
  return [...rows, ...pts];
}

function renderResults() {
  const q = input.value;
  shown = search(q);
  activeIdx = shown.length ? 0 : -1;
  if (!q.trim()) { results.hidden = true; return; }
  results.innerHTML = '';
  if (!shown.length) {
    results.innerHTML = `<li class="empty">${esc(t('no_results'))}</li>`;
  }
  shown.forEach((r, i) => {
    const li = document.createElement('li');
    li.setAttribute('role', 'option');
    if (r.type === 'meridian') {
      const n = S.codes.filter((c) => c.meridian === r.code).length;
      li.className = 'mer-row';
      li.innerHTML = `<span class="dot" style="background:${MER.get(r.code).color}"></span>
        <span class="txt"><span class="code">${esc(merName(r.code))} <span class="alt">${esc(merAbbr(r.code))}</span></span>
        <span class="sub">${esc(t('show_meridian'))} · ${esc(t('points_count', { n }))}</span></span>`;
    } else {
      const c = S.byCode.get(r.code), local = pointText(c.code).name;
      li.innerHTML = `<span class="dot" style="background:${MER.get(c.meridian).color}"></span>
        <span class="code">${esc(codeMain(c))}</span>
        <span class="txt"><span>${esc(c.pinyin)} <span lang="zh">${esc(c.name_zh)}</span></span>
        ${local ? `<span class="sub">${esc(local)}</span>` : ''}</span>`;
    }
    li.addEventListener('pointerdown', (e) => e.preventDefault()); // non perdere il focus prima del clic
    li.addEventListener('click', () => choose(i));
    results.appendChild(li);
  });
  markActive();
  results.hidden = false;
}
function markActive() {
  [...results.children].forEach((li, i) => li.classList.toggle('active', i === activeIdx));
  results.children[activeIdx]?.scrollIntoView({ block: 'nearest' });
}
function choose(i) {
  const r = shown[i];
  if (!r) return;
  closeSearch(true);
  if (r.type === 'meridian') showOnly(r.code, true);
  else select(r.code);
}
function openSearch() {
  searchBox.classList.add('open');
  input.tabIndex = 0; $('searchClear').tabIndex = 0;
  input.focus();
  closePanels();
  if (input.value) renderResults();
}
function closeSearch(clear) {
  if (clear) input.value = '';
  results.hidden = true;
  if (!input.value) {
    searchBox.classList.remove('open');
    input.tabIndex = -1; $('searchClear').tabIndex = -1;
    input.blur();
  }
}
$('searchBtn').addEventListener('click', () => (searchBox.classList.contains('open') ? input.focus() : openSearch()));
$('searchClear').addEventListener('click', () => { closeSearch(true); });
input.addEventListener('input', renderResults);
input.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); activeIdx = Math.min(activeIdx + 1, shown.length - 1); markActive(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); activeIdx = Math.max(activeIdx - 1, 0); markActive(); }
  else if (e.key === 'Enter') { e.preventDefault(); choose(Math.max(activeIdx, 0)); }
  else if (e.key === 'Escape') { closeSearch(true); }
});
input.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== input && !input.value) closeSearch(false); }, 150));
document.addEventListener('keydown', (e) => {
  if (e.target === input || e.target.tagName === 'SELECT') return;
  if (e.key === '/' || (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); openSearch(); }
  else if (e.key === 'Escape') { closePanels(); if (S.selected) deselect(); }
});

// ---------------------------------------------------------------------------
// Lingue
// ---------------------------------------------------------------------------
async function setLanguage(code) {
  const T = await fetchJSON(`lang/${code}.json`);
  S.lang = code; S.T = T;
  try { localStorage.setItem(LS_LANG, code); } catch { /* modalità privata */ }
  document.documentElement.lang = code;
  document.title = t('title');
  document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-title]').forEach((el) => { el.title = t(el.dataset.i18nTitle); el.setAttribute('aria-label', el.title); });
  document.querySelectorAll('[data-i18n-placeholder]').forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });
  document.querySelectorAll('[data-i18n-aria]').forEach((el) => { el.setAttribute('aria-label', t(el.dataset.i18nAria)); });
  document.querySelector('meta[name="description"]')?.setAttribute('content', t('description'));
  $('langSelect').value = code;
  $('langCode').textContent = code.toUpperCase();
  buildSearchIndex();
  renderMeridianList();
  updateCollaterals();
  if (S.selected) renderCard();
  if (input.value) renderResults();
}
function pickInitialLanguage() {
  // italiano di default; resta la lingua scelta l'ultima volta, se c'è
  const avail = S.langs.map((l) => l.code);
  let saved = null;
  try { saved = localStorage.getItem(LS_LANG); } catch { /* */ }
  if (saved && avail.includes(saved)) return saved;
  return avail.includes(DEFAULT_LANG) ? DEFAULT_LANG : avail[0];
}
$('langSelect').addEventListener('change', (e) => setLanguage(e.target.value));

// ---------------------------------------------------------------------------
// Avvio
// ---------------------------------------------------------------------------
function selectFromHash() {
  const h = decodeURIComponent(location.hash.slice(1)).toUpperCase();
  if (!h) return;
  const [code, side] = h.split('_');
  const c = S.byCode.get(code) || resolveCode(code);
  if (c) select(c.code, { side: c.sides.find((p) => p.side === side) || null });
}

async function main() {
  // prima la lingua (file piccoli), così anche il messaggio di caricamento è tradotto
  S.langs = (await fetchJSON('lang/index.json')).languages;
  const sel = $('langSelect');
  for (const l of S.langs) sel.add(new Option(l.name, l.code));
  await setLanguage(pickInitialLanguage());
  $('loadingText').textContent = t('loading');

  // i collaterali (facoltativi) arrivano dopo, senza ritardare la comparsa del corpo
  const collaterals = fetchJSON('data/collaterals.json').catch((e) => { console.warn(e); return null; });
  const [points, meridians, skinBuf, garmentBuf, pinyin] = await Promise.all([
    fetchJSON('data/points.json'),
    fetchJSON('data/meridians.json'),
    fetchBin('data/skin.glb'),
    fetchBin('data/garment.glb'),
    fetchJSON('data/pinyin.json').catch((e) => { console.warn(e); return null; }), // facoltativo
  ]);
  const skin = parseGLB(skinBuf);
  fixWinding(skin);
  smoothSeams(skin.position, skin.normal);
  skinPos = skin.position; skinNrm = skin.normal;
  skinMesh = new THREE.Mesh(makeGeometry(skin, true), skinMat);
  garmentMesh = new THREE.Mesh(makeGeometry(parseGLB(garmentBuf), false), garmentMat);
  garmentMesh.renderOrder = 10; // dopo punti e linee (vedi ON_TOP)
  skinInside = new THREE.Mesh(skinMesh.geometry, skinInsideMat);
  scene.add(skinMesh, skinInside, garmentMesh);

  buildPoints(points, pinyin?.names);
  buildLines(meridians);
  buildSearchIndex();
  collaterals.then((c) => { S.collData = c; updateCollaterals(); });

  resize();
  goView('front', false);
  updatePointScale(true);
  requestAnimationFrame(loop);
  $('loading').classList.add('done');
  selectFromHash();
  window.addEventListener('hashchange', selectFromHash);
}

// messaggio di errore nella lingua scelta (se il file di lingua non si carica: in inglese)
async function showFatal(key, detail = '') {
  const FALLBACK = { webgl_error: 'WebGL is not available in this browser.', error: 'Error' };
  try {
    if (!S.T.ui) {
      S.langs = (await fetchJSON('lang/index.json')).languages;
      S.T = await fetchJSON(`lang/${pickInitialLanguage()}.json`);
    }
  } catch { /* resta il testo di riserva */ }
  const msg = S.T.ui?.[key] ?? FALLBACK[key] ?? key;
  $('loadingText').textContent = detail ? `${msg}: ${detail}` : msg;
  document.querySelector('.spinner')?.remove();
}

main().catch((e) => {
  console.error(e);
  showFatal('error', e.message);
});
