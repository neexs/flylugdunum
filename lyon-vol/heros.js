// Personnage dessiné sur un calque au-dessus de la ville.
// Repère local : x = est, y = haut, z = sud ; le héros est à l'origine.
// Le corps est une seule surface lisse, sculptée par fusion de volumes puis articulée.
import * as THREE from 'three';

const { lerp: mix, clamp, smoothstep } = THREE.MathUtils;
const BIND = 1.15; // bras écartés pendant la sculpture, en radians
const EP = [0.205, 0.45], L_BRAS = 0.29, L_AV = 0.27, HANCHE = [0.095, -0.13], L_CUISSE = 0.43, L_TIBIA = 0.43;

// ---------- Sculpture ----------
const COUL = { combi: [0.030, 0.052, 0.085], clair: [0.17, 0.19, 0.21], peau: [0.50, 0.27, 0.175], cheveux: [0.022, 0.014, 0.010], or: [0.75, 0.42, 0.035] };
const vol = [];
const ell = (c, r, k, m) => vol.push({ t: 0, c, r, k, m });
const cone = (a, b, r1, r2, k, m) => vol.push({ t: 1, a, b, r1, r2, k, m, d: [b[0] - a[0], b[1] - a[1], b[2] - a[2]] });
function sculpter() {
  ell([0, 0.33, 0.0], [0.172, 0.19, 0.115], 0.03, 'combi');
  ell([0, 0.12, 0.0], [0.135, 0.2, 0.092], 0.06, 'combi');
  ell([0, -0.06, 0.006], [0.155, 0.115, 0.105], 0.05, 'combi');
  for (const s of [-1, 1]) {
    ell([s * 0.075, 0.375, -0.068], [0.082, 0.062, 0.05], 0.035, 'combi');  // pectoraux
    ell([s * 0.115, 0.30, 0.035], [0.075, 0.15, 0.07], 0.05, 'combi');      // dorsaux
    ell([s * 0.072, -0.105, 0.058], [0.083, 0.088, 0.075], 0.035, 'combi'); // fessiers
    cone([s * 0.03, 0.545, 0.018], [s * 0.18, 0.475, 0.008], 0.045, 0.052, 0.05, 'combi'); // trapèzes
    const ca = Math.sin(BIND) * s, sa = -Math.cos(BIND), E = [s * EP[0], EP[1], 0];
    const pt = (l, z = 0) => [E[0] + ca * l, E[1] + sa * l, z];
    ell(E, [0.075, 0.075, 0.072], 0.05, 'combi');
    cone(E, pt(L_BRAS), 0.057, 0.041, 0.03, 'combi');
    ell(pt(0.14, -0.016), [0.062, 0.05, 0.045], 0.03, 'combi');             // biceps
    cone(pt(L_BRAS), pt(L_BRAS + 0.12), 0.043, 0.045, 0.02, 'combi');
    cone(pt(L_BRAS + 0.11), pt(L_BRAS + L_AV - 0.02), 0.049, 0.034, 0.012, 'clair');
    ell(pt(L_BRAS + L_AV + 0.045), [0.05, 0.043, 0.043], 0.02, 'clair');    // poing
    cone(pt(L_BRAS + L_AV + 0.02, -0.03), pt(L_BRAS + L_AV + 0.065, -0.044), 0.016, 0.014, 0.012, 'clair');
    const x = s * HANCHE[0], g = HANCHE[1] - L_CUISSE, p = g - L_TIBIA;
    cone([x, HANCHE[1], 0], [x, g, -0.004], 0.092, 0.056, 0.04, 'combi');
    ell([x, HANCHE[1] - 0.16, -0.026], [0.07, 0.15, 0.062], 0.04, 'combi'); // quadriceps
    cone([x, g, -0.004], [x, g - 0.12, 0.004], 0.056, 0.055, 0.03, 'combi');
    cone([x, g - 0.09, 0.006], [x, p, 0.008], 0.062, 0.042, 0.012, 'clair');
    ell([x, g - 0.14, 0.03], [0.05, 0.11, 0.045], 0.03, 'clair');           // mollet
    cone([x, p - 0.02, 0.022], [x, p - 0.055, -0.135], 0.045, 0.035, 0.03, 'clair');
  }
  cone([0, 0.50, 0.012], [0, 0.65, -0.004], 0.056, 0.051, 0.025, 'peau');
  ell([0, 0.755, -0.01], [0.076, 0.103, 0.092], 0.02, 'peau');
  ell([0, 0.70, -0.045], [0.05, 0.05, 0.05], 0.03, 'peau');
  cone([0, 0.765, -0.095], [0, 0.735, -0.113], 0.009, 0.014, 0.014, 'peau');
  for (const s of [-1, 1]) ell([s * 0.078, 0.745, 0.0], [0.012, 0.028, 0.018], 0.008, 'peau');
  ell([0, 0.79, 0.014], [0.084, 0.088, 0.094], 0.012, 'cheveux');
  ell([0, 0.725, 0.045], [0.07, 0.07, 0.055], 0.02, 'cheveux');
}
sculpter();
const proche = { combi: 0, clair: 0, peau: 0, cheveux: 0 }; // distance au volume le plus proche, par matière
function sdf(x, y, z) {
  let d = 1e3;
  proche.combi = proche.clair = proche.peau = proche.cheveux = 1;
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
  const P = 0.0125, m = [-0.8, -1.13, -0.22], n = [129, 164, 36];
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
    const col0 = smoothstep(y, 0.558, 0.574), or = smoothstep(y, 0.03, 0.04) * (1 - smoothstep(y, 0.07, 0.08)) * (Math.abs(x) < 0.2 ? 1 : 0);
    for (const k in proche) {
      const w = Math.max(0, 1 - (proche[k] - mini) / 0.009);
      if (k === 'peau') { ajout('peau', w * col0); ajout('combi', w * (1 - col0)); }
      else if (k === 'combi') { ajout('combi', w * (1 - or)); ajout('or', w * or); }
      else ajout(k, w);
    }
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

// ---------- Cape : tissu simulé ----------
// Le tissu est plus large que son attache : il plisse tout seul.
const NX = 16, NY = 16, ATTACHE = 0.38, LARG = 0.42, LONG = 1.12;
function creerCape(scene) {
  const geo = new THREE.PlaneGeometry(1, 1, NX, NY);
  const mat = new THREE.MeshPhysicalMaterial({ color: 0x23272b, roughness: 0.95, sheen: 0.35, sheenRoughness: 0.7, sheenColor: new THREE.Color(0x7d8790), side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; scene.add(mesh);
  const n = (NX + 1) * (NY + 1), P = new Float32Array(n * 3), A = new Float32Array(n * 3), liens = [], raideurs = [];
  const id = (i, j) => j * (NX + 1) + i, larg = (j) => LARG * (1 + 0.95 * (j / NY));
  const lier = (a, b, l) => liens.push([a * 3, b * 3, l]);
  for (let j = 0; j <= NY; j++) for (let i = 0; i <= NX; i++) {
    if (i < NX) lier(id(i, j), id(i + 1, j), larg(j) / NX);
    if (j < NY) lier(id(i, j), id(i, j + 1), LONG / NY);
    // Raideur : le tissu ondule en grands plis au lieu de se chiffonner.
    if (i < NX - 3) raideurs.push([id(i, j) * 3, id(i + 4, j) * 3, (4 * larg(j) * 0.84) / NX]);
    if (i < NX && j < NY) { const l = Math.hypot(larg(j) / NX, LONG / NY); lier(id(i, j), id(i + 1, j + 1), l); lier(id(i + 1, j), id(i, j + 1), l); }
  }
  const NM = liens.length; liens.push(...raideurs); // au-delà de NM : distance minimale seulement
  const LA = Int32Array.from(liens, (l) => l[0]), LB = Int32Array.from(liens, (l) => l[1]), LL = Float32Array.from(liens, (l) => l[2]), NL = liens.length;
  const v = new THREE.Vector3(), inv = new THREE.Matrix4();
  let init = false, reste = 0;
  const poser = (i, j, M) => { const u = i / NX - 0.5; return v.set(u * mix(ATTACHE, larg(j) * 0.93, j / NY), 0.505 - 0.05 * Math.abs(u * 2) ** 2 - (j / NY) * LONG, 0.125 - 0.1 * (u * 2) ** 2 * (1 - j / NY) + 0.05 * (j / NY) + Math.cos(i * 1.57) * 0.016).applyMatrix4(M); };
  return {
    simuler(dt, t, M, vent) {
      if (!init || dt > 0.09) { for (let j = 0; j <= NY; j++) for (let i = 0; i <= NX; i++) poser(i, j, M).toArray(P, id(i, j) * 3); A.set(P); init = true; }
      inv.copy(M).invert();
      reste = Math.min(reste + dt, 0.034);
      const h = 1 / 90, force = Math.hypot(...vent), kv = force > 26 ? 26 / force : 1;
      for (; reste >= h; reste -= h, t += h) {
        for (let j = 1; j <= NY; j++) for (let i = 0; i <= NX; i++) {
          const k = id(i, j), g = k * 3;
          // Normale locale du tissu : le vent pousse les faces, il glisse le long des plis.
          const a = id(Math.min(i + 1, NX), j) * 3, b = id(Math.max(i - 1, 0), j) * 3, c = id(i, Math.min(j + 1, NY)) * 3, d = id(i, j - 1) * 3;
          const ux = P[a] - P[b], uy = P[a + 1] - P[b + 1], uz = P[a + 2] - P[b + 2], wx = P[c] - P[d], wy = P[c + 1] - P[d + 1], wz = P[c + 2] - P[d + 2];
          let X = uy * wz - uz * wy, Y = uz * wx - ux * wz, Z = ux * wy - uy * wx; const l = Math.sqrt(X * X + Y * Y + Z * Z) || 1; X /= l; Y /= l; Z /= l;
          const f = j / NY, tb = 1.2 + force * kv * 0.16;
          const vx = vent[0] * kv + Math.sin(t * 7.1 + f * 6 + i * 0.5) * tb, vy = vent[1] * kv + Math.sin(t * 9.7 - f * 8 + i * 0.8) * tb, vz = vent[2] * kv + (1 - Math.min(force * 0.1, 1)) * 0.5 + Math.sin(t * 6.3 + f * 7 - i * 0.6) * tb;
          const pr = (vx * X + vy * Y + vz * Z) * 3.6;
          const h2 = h * h, x = P[g], y = P[g + 1], z = P[g + 2];
          P[g] = x + clamp((x - A[g]) * 0.97, -0.14, 0.14) + (X * pr + vx * 1.1) * h2;
          P[g + 1] = y + clamp((y - A[g + 1]) * 0.97, -0.14, 0.14) + (Y * pr + vy * 1.1 - 9.8) * h2;
          P[g + 2] = z + clamp((z - A[g + 2]) * 0.97, -0.14, 0.14) + (Z * pr + vz * 1.1) * h2;
          A[g] = x; A[g + 1] = y; A[g + 2] = z;
        }
        for (let i = 0; i <= NX; i++) poser(i, 0, M).toArray(P, i * 3);
        for (let it = 0; it < 6; it++) for (let e = 0; e < NL; e++) {
          const a = LA[e], b = LB[e], l = LL[e];
          const dx = P[b] - P[a], dy = P[b + 1] - P[a + 1], dz = P[b + 2] - P[a + 2], d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6;
          if (e >= NM && d > l) continue;
          const fa = a <= NX * 3, fb = b <= NX * 3; if (fa && fb) continue;
          const k = ((d - l) / d) * (fa || fb ? 1 : 0.5);
          if (!fa) { P[a] += dx * k; P[a + 1] += dy * k; P[a + 2] += dz * k; }
          if (!fb) { P[b] -= dx * k; P[b + 1] -= dy * k; P[b + 2] -= dz * k; }
        }
        for (let k = NX + 1; k < n; k++) { // la cape reste dans le dos
          v.fromArray(P, k * 3).applyMatrix4(inv);
          if (v.y < 0.56 && v.y > -1.05 && Math.abs(v.x) < 0.26) {
            const dos = (v.y > -0.2 ? 0.135 : 0.1) * Math.sqrt(Math.max(0, 1 - (v.x / 0.27) ** 2)) + 0.012;
            if (v.z < dos) { v.z = dos; v.applyMatrix4(M).toArray(P, k * 3); }
          }
        }
      }
      geo.attributes.position.array.set(P); geo.attributes.position.needsUpdate = true; geo.computeVertexNormals();
    },
    reinit() { init = false; },
  };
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
  const r = articuler(maillage(), new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.52, clearcoat: 0.12, clearcoatRoughness: 0.5 }));
  buste.add(r.mesh);
  const cape = creerCape(scene);
  scene.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  const { brasG, brasD, jambeG, jambeD } = r;
  let tAvant = 0;

  return {
    taille(w, h, ratio) { renderer.setPixelRatio(ratio); renderer.setSize(w, h, false); camera.aspect = w / h; },
    reinit() { cape.reinit(); },
    ambiance(a) {
      const [e, n, h] = a.soleil;
      soleil.position.set(e * 10, h * 10, -n * 10);
      soleil.color.setRGB(...a.heros.soleil); soleil.intensity = a.heros.force;
      scene.environmentIntensity = a.heros.ambiance; renderer.toneMappingExposure = a.heros.exposition;
    },
    // e : { t, cap, tangage, roulis, allure 0..1, boost 0..1, vent[3], camPos[3], camDir[3], camHaut[3], fovy }
    dessiner(e) {
      const a = e.allure, s = Math.sin(e.t * 1.6), dt = clamp(e.t - tAvant, 0, 0.1); tAvant = e.t;
      corps.position.y = (1 - a) * s * 0.06;
      corps.rotation.set(e.tangage, -e.cap, -e.roulis);
      buste.rotation.x = -a * 1.42;
      brasD.haut.rotation.set(mix(0.1, 2.75, e.boost), 0, mix(0.27 + s * 0.03, 0.12, Math.max(a * 0.6, e.boost)));
      brasG.haut.rotation.set(mix(0.1, -0.2, a), 0, -mix(0.27 + s * 0.03, 0.2, a));
      brasD.bas.rotation.x = mix(0.32, 0.08, Math.max(a, e.boost));
      brasG.bas.rotation.x = mix(0.32, 0.12, a);
      jambeG.haut.rotation.set(mix(0.32, -0.02, a), 0, -0.02); jambeG.bas.rotation.x = mix(-0.6, -0.08, a);
      jambeD.haut.rotation.set(mix(0.05, 0.03, a), 0, 0.02); jambeD.bas.rotation.x = mix(-0.14, -0.2, a);
      scene.updateMatrixWorld(true);
      cape.simuler(dt, e.t, buste.matrixWorld, e.vent);
      camera.position.fromArray(e.camPos); camera.up.fromArray(e.camHaut);
      camera.lookAt(e.camPos[0] + e.camDir[0], e.camPos[1] + e.camDir[1], e.camPos[2] + e.camDir[2]);
      camera.fov = (e.fovy * 180) / Math.PI; camera.updateProjectionMatrix();
      renderer.render(scene, camera);
    },
  };
}
