// Personnage dessiné sur un calque au-dessus de la ville.
// Repère local : x = est, y = haut, z = sud ; le héros est à l'origine.
// Le corps est une seule surface lisse, sculptée par fusion de volumes puis articulée.
import * as THREE from 'three';

const { lerp: mix, clamp } = THREE.MathUtils;
export const PIEDS = 1.085; // du centre du corps à la semelle
const BIND = 1.15; // bras écartés pendant la sculpture, en radians
const EP = [0.205, 0.45], L_BRAS = 0.29, L_AV = 0.27, HANCHE = [0.095, -0.13], L_CUISSE = 0.43, L_TIBIA = 0.43;

// ---------- Sculpture ----------
const COUL = { veste: [0.034, 0.060, 0.105], pantalon: [0.105, 0.108, 0.112], chaussure: [0.42, 0.40, 0.36], peau: [0.50, 0.27, 0.175], cheveux: [0.030, 0.018, 0.012] };
const vol = [];
const ell = (c, r, k, m) => vol.push({ t: 0, c, r, k, m });
const cone = (a, b, r1, r2, k, m) => vol.push({ t: 1, a, b, r1, r2, k, m, d: [b[0] - a[0], b[1] - a[1], b[2] - a[2]] });
function sculpter() { // passant ordinaire : veste, pantalon, chaussures claires, formes simples
  ell([0, 0.31, 0.0], [0.168, 0.20, 0.110], 0.05, 'veste');
  ell([0, 0.06, 0.0], [0.146, 0.20, 0.102], 0.08, 'veste');
  ell([0, -0.10, 0.0], [0.150, 0.11, 0.105], 0.04, 'pantalon');
  for (const s of [-1, 1]) {
    cone([s * 0.04, 0.50, 0.01], [s * 0.18, 0.465, 0.0], 0.055, 0.060, 0.06, 'veste');
    const ca = Math.sin(BIND) * s, sa = -Math.cos(BIND), E = [s * EP[0], EP[1], 0], pt = (l, z = 0) => [E[0] + ca * l, E[1] + sa * l, z];
    cone(E, pt(L_BRAS), 0.066, 0.052, 0.05, 'veste');
    cone(pt(L_BRAS), pt(L_BRAS + L_AV - 0.02), 0.052, 0.044, 0.03, 'veste');
    ell(pt(L_BRAS + L_AV + 0.045), [0.052, 0.038, 0.032], 0.012, 'peau');
    const x = s * HANCHE[0], g = HANCHE[1] - L_CUISSE, p = g - L_TIBIA;
    cone([x, HANCHE[1], 0], [x, g, 0], 0.090, 0.066, 0.05, 'pantalon');
    cone([x, g, 0], [x, p + 0.02, 0.004], 0.066, 0.055, 0.03, 'pantalon');
    cone([x, p - 0.018, 0.022], [x, p - 0.040, -0.120], 0.046, 0.038, 0.02, 'chaussure');
  }
  cone([0, 0.47, 0.012], [0, 0.585, 0.004], 0.088, 0.066, 0.05, 'veste'); // col
  cone([0, 0.56, 0.006], [0, 0.66, 0.0], 0.052, 0.050, 0.008, 'peau');
  ell([0, 0.735, -0.006], [0.078, 0.108, 0.092], 0.02, 'peau');
  ell([0, 0.775, 0.014], [0.088, 0.090, 0.098], 0.012, 'cheveux');
  ell([0, 0.715, 0.042], [0.076, 0.070, 0.062], 0.02, 'cheveux');
}
sculpter();
const proche = Object.fromEntries(Object.keys(COUL).map((k) => [k, 0])); // distance au volume le plus proche, par matière
function sdf(x, y, z) {
  let d = 1e3;
  for (const k in proche) proche[k] = 1;
  for (const v of vol) {
    let q;
    if (v.t === 0) {
      const a = (x - v.c[0]) / v.r[0], b = (y - v.c[1]) / v.r[1], c = (z - v.c[2]) / v.r[2];
      const k0 = Math.sqrt(a * a + b * b + c * c), e = a / v.r[0], f = b / v.r[1], g = c / v.r[2];
      q = k0 < 1e-4 ? -Math.min(...v.r) : (k0 * (k0 - 1)) / Math.sqrt(e * e + f * f + g * g);
    } else {
      const px = x - v.a[0], py = y - v.a[1], pz = z - v.a[2], [bx, by, bz] = v.d;
      const h = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz), 0, 1);
      q = Math.hypot(px - bx * h, py - by * h, pz - bz * h) - mix(v.r1, v.r2, h);
    }
    if (q < proche[v.m]) proche[v.m] = q;
    const h = Math.max(v.k - Math.abs(d - q), 0) / v.k;
    d = Math.min(d, q) - h * h * v.k * 0.25;
  }
  return d;
}

function maillage() { // « surface nets » : un sommet par cellule traversée, d'où des formes arrondies
  const P = 0.015, m = [-0.8, -1.13, -0.21], n = [108, 138, 29];
  const [nx, ny, nz] = n, D = new Float32Array(nx * ny * nz), id = (i, j, k) => i + nx * (j + ny * k);
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const x = m[0] + i * P, y = m[1] + j * P;
    // Zones sûrement vides : à côté des jambes, au-dessus des épaules.
    D[id(i, j, k)] = (Math.abs(x) > 0.27 && (y < 0.1 || y > 0.6)) ? 1 : sdf(x, y, m[2] + k * P);
  }
  const V = new Int32Array(D.length).fill(-1), pos = [], ind = [];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let s = [0, 0, 0], c = 0;
    const val = (q) => D[id(i + (q & 1), j + ((q >> 1) & 1), k + (q >> 2))];
    for (let a = 0; a < 8; a++) for (const b of [1, 2, 4]) if (!(a & b)) {
      const u = val(a), w = val(a | b);
      if (u < 0 === w < 0) continue;
      const t = u / (u - w);
      s[0] += (a & 1) + (b === 1 ? t : 0); s[1] += ((a >> 1) & 1) + (b === 2 ? t : 0); s[2] += (a >> 2) + (b === 4 ? t : 0); c++;
    }
    if (!c) continue;
    V[id(i, j, k)] = pos.length / 3;
    pos.push(m[0] + (i + s[0] / c) * P, m[1] + (j + s[1] / c) * P, m[2] + (k + s[2] / c) * P);
  }
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const a = D[id(i, j, k)] < 0;
    const face = (b, q) => { if (a !== b && q.every((x) => x >= 0)) ind.push(...(a ? [q[0], q[1], q[2], q[0], q[2], q[3]] : [q[0], q[2], q[1], q[0], q[3], q[2]])); };
    face(D[id(i + 1, j, k)] < 0, [V[id(i, j - 1, k - 1)], V[id(i, j, k - 1)], V[id(i, j, k)], V[id(i, j - 1, k)]]);
    face(D[id(i, j + 1, k)] < 0, [V[id(i - 1, j, k - 1)], V[id(i - 1, j, k)], V[id(i, j, k)], V[id(i, j, k - 1)]]);
    face(D[id(i, j, k + 1)] < 0, [V[id(i - 1, j - 1, k)], V[id(i, j - 1, k)], V[id(i, j, k)], V[id(i - 1, j, k)]]);
  }
  const N = pos.length / 3, nor = new Float32Array(N * 3), col = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) {
    let x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
    const e = 0.006, g = new THREE.Vector3(sdf(x + e, y, z) - sdf(x - e, y, z), sdf(x, y + e, z) - sdf(x, y - e, z), sdf(x, y, z + e) - sdf(x, y, z - e)).normalize();
    g.toArray(nor, i * 3);
    sdf(x, y, z);
    // Matières fondues sur un centimètre, pour des bords nets sans dentelure.
    const c = [0, 0, 0], mini = Math.min(...Object.values(proche));
    let tot = 0, occ = 0;
    const ajout = (k, w) => { tot += w; for (let q = 0; q < 3; q++) c[q] += COUL[k][q] * w; };
    for (const k in proche) ajout(k, Math.max(0, 1 - (proche[k] - mini) / 0.009));
    for (let q = 0; q < 3; q++) c[q] /= tot;
    for (const s of [0.02, 0.05, 0.1]) occ += Math.max(0, s - sdf(x + g.x * s, y + g.y * s, z + g.z * s)) / s;
    const ao = clamp(1 - occ * 0.42, 0.25, 1);
    for (let k = 0; k < 3; k++) col[i * 3 + k] = c[k] * ao;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setIndex(ind);
  return geo;
}

function articuler(geo, mat) {
  const os = [], seg = [];
  const creer = (parent, p, a, b) => { const o = new THREE.Bone(); o.position.set(...p); parent?.add(o); os.push(o); seg.push([a, b]); return o; };
  const V = (...a) => new THREE.Vector3(...a);
  const racine = creer(null, [0, 0, 0], V(0, -0.05, 0), V(0, 0.8, 0));
  const membre = (s, bras) => {
    const [x, y] = bras ? EP : HANCHE, l1 = bras ? L_BRAS : L_CUISSE, l2 = bras ? L_AV + 0.09 : L_TIBIA + 0.05, a = bras ? BIND * s : 0;
    const dir = V(Math.sin(a), -Math.cos(a), 0), A = V(s * x, y, 0), B = A.clone().addScaledVector(dir, l1), E = B.clone().addScaledVector(dir, l2);
    const haut = creer(racine, [s * x, y, 0], A.clone().addScaledVector(dir, bras ? 0.03 : 0.02), B);
    haut.rotation.z = a;
    const bas = creer(haut, [0, -l1, 0], B, E);
    return { haut, bas };
  };
  const r = { racine, brasG: membre(-1, true), brasD: membre(1, true), jambeG: membre(-1, false), jambeD: membre(1, false) };
  const pos = geo.attributes.position, si = new Uint16Array(pos.count * 4), sw = new Float32Array(pos.count * 4), p = V(), q = V(), li = new THREE.Line3();
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i);
    const w = seg.map(([a, b], k) => {
      if (k && a.x * p.x < 0 && Math.abs(p.x) > 0.004) return [k, 0]; // jamais le membre opposé
      li.set(a, b).closestPointToPoint(p, true, q);
      const d = Math.max(q.distanceTo(p) - (k ? 0 : 0.085), 0.004);
      return [k, d ** -5];
    }).sort((a, b) => b[1] - a[1]).slice(0, 4), t = w.reduce((s, x) => s + x[1], 0);
    w.forEach(([k, x], n) => { si[i * 4 + n] = k; sw[i * 4 + n] = x / t; });
  }
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4));
  geo.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  const mesh = new THREE.SkinnedMesh(geo, mat);
  mesh.frustumCulled = false;
  mesh.add(racine);
  mesh.updateMatrixWorld(true);
  mesh.bind(new THREE.Skeleton(os));
  return { mesh, ...r };
}

export function creerHeros(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' });
  renderer.setClearColor(0, 0);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 1, 0.1, 100);

  // Lumière d'ambiance tirée d'un ciel et d'une ville de toits simplifiés.
  const env = new THREE.Scene();
  env.add(new THREE.Mesh(new THREE.SphereGeometry(10, 32, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, vertexShader: 'varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec3 p; void main(){ float h = normalize(p).y; vec3 c = h > 0.0 ? mix(vec3(0.75,0.85,0.95), vec3(0.16,0.34,0.72), pow(h, 0.6)) : mix(vec3(0.5,0.45,0.4), vec3(0.24,0.18,0.15), min(1.0, -h * 3.0)); gl_FragColor = vec4(c, 1.0); }',
  })));
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(env).texture;
  const soleil = new THREE.DirectionalLight(0xfff0d6, 3.4);
  soleil.position.set(-1.66, 7.66, 6.2);
  soleil.castShadow = true; soleil.shadow.mapSize.set(1024, 1024); soleil.shadow.bias = -0.0008; soleil.shadow.normalBias = 0.03; soleil.shadow.radius = 3;
  Object.assign(soleil.shadow.camera, { left: -1.8, right: 1.8, top: 1.8, bottom: -1.8, near: 1, far: 20 });
  scene.add(soleil);

  const corps = new THREE.Group(); corps.rotation.order = 'YXZ';
  const buste = new THREE.Group(); corps.add(buste); scene.add(corps);
  const r = articuler(maillage(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82 }));
  buste.add(r.mesh);
  scene.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  // Ombre au sol, sous les pieds du marcheur
  const tache = document.createElement('canvas'); tache.width = tache.height = 64; { const g = tache.getContext('2d'), d = g.createRadialGradient(32, 32, 4, 32, 32, 32); d.addColorStop(0, 'rgba(8,10,16,.62)'); d.addColorStop(0.55, 'rgba(8,10,16,.26)'); d.addColorStop(1, 'rgba(8,10,16,0)'); g.fillStyle = d; g.fillRect(0, 0, 64, 64); }
  const ombre = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.95), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(tache), transparent: true, depthWrite: false })); ombre.rotation.x = -Math.PI / 2; ombre.position.y = -PIEDS + 0.012; scene.add(ombre);
  const { brasG, brasD, jambeG, jambeD } = r;

  return {
    taille(w, h, ratio) { renderer.setPixelRatio(ratio); renderer.setSize(w, h, false); camera.aspect = w / h; },
    ambiance(a) {
      const [e, n, h] = a.soleil;
      soleil.position.set(e * 10, Math.max(h, 0.15) * 10, -n * 10); // jamais éclairé par en dessous, même soleil couché
      soleil.color.setRGB(...a.heros.soleil); soleil.intensity = a.heros.force;
      scene.environmentIntensity = a.heros.ambiance; renderer.toneMappingExposure = a.heros.exposition;
    },
    // e : { t, cap, tangage, roulis, allure 0..1, boost 0..1, pied 0..1, phase (rad), course 0..1, pas 0..1, camPos[3], camDir[3], camHaut[3], fovy }
    dessiner(e) {
      const a = e.allure, s = Math.sin(e.t * 1.6), m = e.pied, ph = e.phase, am = e.pas * mix(0.42, 0.78, e.course), co = e.course * e.pas, v = (x, y) => mix(x, y, m); // v : du vol à la marche
      corps.position.y = v((1 - a) * s * 0.06, e.pas * (Math.abs(Math.cos(ph)) - 0.9) * mix(0.022, 0.05, e.course));
      corps.rotation.set(v(e.tangage, 0), -e.cap, v(-e.roulis, 0));
      buste.rotation.x = v(-a * 1.42, -0.14 * co);
      const bras = (b, sg, haut, bas, cote) => { b.haut.rotation.set(v(haut, Math.sin(ph) * sg * am * 0.85), 0, v(cote, Math.sign(cote) * 0.13)); b.bas.rotation.x = v(bas, mix(0.16, 1.25, co) + Math.max(0, Math.sin(ph) * sg) * am * 0.5); };
      bras(brasD, 1, mix(0.1, 2.75, e.boost), mix(0.32, 0.08, Math.max(a, e.boost)), mix(0.27 + s * 0.03, 0.12, Math.max(a * 0.6, e.boost)));
      bras(brasG, -1, mix(0.1, -0.2, a), mix(0.32, 0.12, a), -mix(0.27 + s * 0.03, 0.2, a));
      const jambe = (j, sg, haut, bas, cote) => { const q = Math.sin(ph) * sg; j.haut.rotation.set(v(haut, q * am + 0.06 * e.pas), 0, v(cote, 0)); j.bas.rotation.x = v(bas, -0.05 - e.pas * mix(0.55, 1.35, e.course) * Math.max(0, Math.cos(ph) * sg) - 0.18 * Math.max(0, -q) * e.pas); };
      jambe(jambeG, 1, mix(0.16, -0.02, a), mix(-0.30, -0.08, a), -0.02);
      jambe(jambeD, -1, mix(0.02, 0.03, a), mix(-0.10, -0.2, a), 0.02);
      ombre.material.opacity = m;  ombre.visible = m > 0.02;
      camera.position.fromArray(e.camPos); camera.up.fromArray(e.camHaut);
      camera.lookAt(e.camPos[0] + e.camDir[0], e.camPos[1] + e.camDir[1], e.camPos[2] + e.camDir[2]);
      camera.fov = (e.fovy * 180) / Math.PI; camera.updateProjectionMatrix();
      renderer.render(scene, camera);
    },
  };
}
