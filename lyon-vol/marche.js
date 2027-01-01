// Carte de marche de la Presqu'île : hauteur du sol et murs (outils/creer_marche.py). Coordonnées locales en mètres, est et nord.
const C = window.Cesium, ENU = C.Transforms.eastNorthUpToFixedFrame(C.Cartesian3.fromDegrees(4.835, 45.762, 215)), INV = C.Matrix4.inverseTransformation(ENU, new C.Matrix4());
const X0 = -1620, Y0 = -3406;
const FINES = [['bellecour', -495, -680, 40, -245], ['republique', -45, -245, 150, 400]]; // 40 cm
export const versLocal = (lon, lat) => { const p = C.Matrix4.multiplyByPoint(INV, C.Cartesian3.fromRadians(lon, lat, 220), new C.Cartesian3()); return [p.x, p.y]; };
export const versGlobe = (x, y, z) => { const c = C.Cartographic.fromCartesian(C.Matrix4.multiplyByPoint(ENU, new C.Cartesian3(x, y, z), new C.Cartesian3())); return [c.longitude, c.latitude, c.height]; };
async function lire(nom) {
  const im = await createImageBitmap(await (await fetch(`batiments/${nom}.png`)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
  const d = g.getImageData(0, 0, im.width, im.height).data, n = im.width * im.height, z = new Uint16Array(n), b = new Uint8Array(n);
  for (let i = 0; i < n; i++) { z[i] = d[i * 4] * 256 + d[i * 4 + 1]; b[i] = d[i * 4 + 2]; }
  return { l: im.width, h: im.height, z, b };
}
const lisse = (m, u, v) => { // u, v en cases ; valeur au centre de chaque case
  u = Math.min(Math.max(u - 0.5, 0), m.l - 1.001); v = Math.min(Math.max(v - 0.5, 0), m.h - 1.001); const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * m.l + i;
  return ((m.z[k] * (1 - a) + m.z[k + 1] * a) * (1 - b) + (m.z[k + m.l] * (1 - a) + m.z[k + m.l + 1] * a) * b) / 1000 - 20;
};
export function creerMarche() {
  let g = null; const fines = [];
  const pret = Promise.all([lire('marche').then((m) => { g = m; }), ...FINES.map(async ([n, ...r]) => { fines.push({ r, m: await lire(`marche_${n}`) }); })]).then(() => true);
  const dedans = (x, y) => !!g && x > X0 + 1 && y > Y0 + 1 && x < X0 + g.l - 1 && y < Y0 + g.h - 1;
  const connu = (x, y) => dedans(x, y) && (g.b[((y - Y0) | 0) * g.l + ((x - X0) | 0)] & 16) > 0;
  const mur = (x, y) => { if (!dedans(x, y)) return false; const u = (x - X0) * 2 | 0, v = (y - Y0) * 2 | 0; return (g.b[(v >> 1) * g.l + (u >> 1)] >> ((v & 1) * 2 + (u & 1)) & 1) === 1; };
  const sol = (x, y) => { for (const { r, m } of fines) if (x > r[0] && x < r[2] && y > r[1] && y < r[3]) return lisse(m, (x - r[0]) * 2.5, (r[3] - y) * 2.5); return lisse(g, x - X0, y - Y0); };
  const libre = (x, y, r = 0.35) => { for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, u = x + Math.cos(a) * r, v = y + Math.sin(a) * r; if (!connu(u, v) || mur(u, v)) return false; } return connu(x, y) && !mur(x, y); };
  // Point praticable le plus proche, avec assez de place autour pour ne pas arriver dans une courette.
  const proche = (x, y, max = 60) => {
    if (!g) return null;
    const large = (u, v) => { let n = 0; for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; let d = 0; while (d < 12 && libre(u + Math.cos(a) * (d + 1), v + Math.sin(a) * (d + 1), 0.1)) d++; n += d; } return n > 55; };
    for (let r = 0; r <= max; r += r < 6 ? 0.7 : 1.5) for (let k = 0, n = Math.max(1, Math.ceil(r * 3)); k < n; k++) { const a = k / n * 2 * Math.PI, u = x + Math.cos(a) * r, v = y + Math.sin(a) * r; if (libre(u, v, 0.8) && large(u, v)) return [u, v]; }
    return null;
  };
  return { pret, connu, mur, sol, libre, proche, get chargee() { return !!g && fines.length === FINES.length; } };
}
