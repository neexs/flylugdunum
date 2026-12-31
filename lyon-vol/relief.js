// Travailleur : calcule une carte des hauteurs (toits, arbres et sol) à partir des
// tuiles légères du photomaillage, sans jamais bloquer l'affichage.
const BASE = 'https://data.grandlyon.com/files/grandlyon/2023/mesh/pyramid/';
const A = 6378137, E2 = 0.00669437999014, R = 6371000, PAS = 4, RAYON = 750;
const index = [], etat = new Map();
let actifs = 0, but = null;

const pret = fetch(BASE + 'tileset.json').then((r) => { if (!r.ok) throw Error(r.status); return r.json(); }).then((t) => {
  (function voir(n) {
    // Niveau « 585 m » : environ 15 000 triangles par tuile.
    if (n.geometricError < 10 && n.geometricError > 8) { index.push({ uri: n.content.uri ?? n.content.url, r: n.boundingVolume.region }); return; }
    n.children?.forEach(voir);
  })(t.root);
}).catch((e) => postMessage({ erreur: String(e) }));

onmessage = async ({ data }) => { await pret; but = data; planifier(); };

function planifier() {
  if (!but) return;
  const cl = Math.cos(but.lat), dist = (r) => {
    const x = Math.max(r[0] - but.lon, 0, but.lon - r[2]) * cl * R, y = Math.max(r[1] - but.lat, 0, but.lat - r[3]) * R;
    return Math.hypot(x, y);
  };
  for (const [uri, e] of etat) if (e.ok && dist(e.r) > RAYON * 4) { etat.delete(uri); postMessage({ oublier: uri }); }
  const voulues = index.filter((t) => !etat.has(t.uri)).map((t) => [dist(t.r), t]).filter(([d]) => d < RAYON).sort((a, b) => a[0] - b[0]);
  while (actifs < 2 && voulues.length) charger(voulues.shift()[1]);
}

async function charger(t) {
  actifs++;
  etat.set(t.uri, { r: t.r, ok: false });
  try {
    const rep = await fetch(BASE + t.uri);
    if (!rep.ok) throw Error(rep.status);
    const g = grille(await rep.arrayBuffer(), t.r);
    etat.get(t.uri).ok = true;
    postMessage({ uri: t.uri, r: t.r, ...g }, [g.z.buffer]);
  } catch (e) {
    console.warn('Relief', t.uri, e);
    setTimeout(() => etat.delete(t.uri), 5000);
  }
  actifs--;
  planifier();
}

function grille(buf, r) {
  const dv = new DataView(buf), u = (o) => dv.getUint32(o, true);
  const glb = 28 + u(12) + u(16) + u(20) + u(24), lj = u(glb + 12);
  const j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, glb + 20, lj)));
  const corps = glb + 20 + lj, c = j.extensions.CESIUM_RTC.center;
  const lon = (r[0] + r[2]) / 2, lat = (r[1] + r[3]) / 2;
  const sl = Math.sin(lon), cl = Math.cos(lon), sp = Math.sin(lat), cp = Math.cos(lat), N = A / Math.sqrt(1 - E2 * sp * sp);
  const o = [c[0] - N * cp * cl, c[1] - N * cp * sl, c[2] - N * (1 - E2) * sp];
  const l = (r[2] - r[0]) * N * cp, h = (r[3] - r[1]) * R;
  const nx = Math.ceil(l / PAS) + 1, ny = Math.ceil(h / PAS) + 1, z = new Float32Array(nx * ny).fill(NaN);
  for (const m of Object.values(j.meshes)) for (const p of m.primitives) {
    const ai = j.accessors[p.indices], ap = j.accessors[p.attributes.POSITION];
    const oi = corps + j.bufferViews[ai.bufferView].byteOffset + ai.byteOffset;
    const op = corps + j.bufferViews[ap.bufferView].byteOffset + ap.byteOffset, st = ap.byteStride || 12;
    const X = new Float32Array(ap.count), Y = new Float32Array(ap.count), Z = new Float32Array(ap.count);
    for (let i = 0; i < ap.count; i++) {
      const q = op + i * st, x = o[0] + dv.getFloat32(q, true), y = o[1] + dv.getFloat32(q + 4, true), w = o[2] + dv.getFloat32(q + 8, true);
      X[i] = (-sl * x + cl * y + l / 2) / PAS;
      Y[i] = (-sp * cl * x - sp * sl * y + cp * w + h / 2) / PAS;
      Z[i] = cp * cl * x + cp * sl * y + sp * w;
    }
    const poser = (x, y, v) => { if (x >= 0 && y >= 0 && x < nx && y < ny) { const k = y * nx + x; if (!(z[k] >= v)) z[k] = v; } };
    for (let i = 0; i < ai.count; i += 3) {
      const a = dv.getUint16(oi + i * 2, true), b = dv.getUint16(oi + i * 2 + 2, true), d = dv.getUint16(oi + i * 2 + 4, true);
      for (const k of [a, b, d]) poser(Math.floor(X[k]), Math.floor(Y[k]), Z[k]);
      const det = (Y[b] - Y[d]) * (X[a] - X[d]) + (X[d] - X[b]) * (Y[a] - Y[d]);
      if (Math.abs(det) < 1e-6) continue;
      const x1 = Math.max(0, Math.floor(Math.min(X[a], X[b], X[d]))), x2 = Math.min(nx - 1, Math.floor(Math.max(X[a], X[b], X[d])));
      const y1 = Math.max(0, Math.floor(Math.min(Y[a], Y[b], Y[d]))), y2 = Math.min(ny - 1, Math.floor(Math.max(Y[a], Y[b], Y[d])));
      for (let y = y1; y <= y2; y++) for (let x = x1; x <= x2; x++) {
        const px = x + 0.5 - X[d], py = y + 0.5 - Y[d];
        const wa = ((Y[b] - Y[d]) * px + (X[d] - X[b]) * py) / det, wb = ((Y[d] - Y[a]) * px + (X[a] - X[d]) * py) / det;
        if (wa >= 0 && wb >= 0 && wa + wb <= 1) poser(x, y, wa * Z[a] + wb * Z[b] + (1 - wa - wb) * Z[d]);
      }
    }
  }
  return { z, nx, ny };
}
