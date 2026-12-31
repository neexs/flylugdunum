// Évite de télécharger les tuiles de l'ancienne ville entièrement cachées par le décor refait.
const C = window.Cesium, CASE = 2;
export function creerCache({ pixels, l, h, x0, y0, pas }) {
  // Table de sommes : nombre de cases non refaites dans n'importe quel rectangle.
  const k = CASE / pas, nx = Math.floor(l / k), ny = Math.floor(h / k), s = new Uint32Array((nx + 1) * (ny + 1));
  for (let y = 0; y < ny; y++) for (let x = 0, r = 0; x < nx; x++) {
    let trou = 0;
    for (let b = 0; b < k && !trou; b++) for (let a = 0; a < k; a++) if (pixels[4 * ((y * k + b) * l + x * k + a)] < 52) { trou = 1; break; }
    r += trou; s[(y + 1) * (nx + 1) + x + 1] = s[y * (nx + 1) + x + 1] + r;
  }
  return (xa, ya, xb, yb) => {
    const a = Math.floor((xa - x0) / CASE), b = Math.floor((ya - y0) / CASE), c = Math.ceil((xb - x0) / CASE), d = Math.ceil((yb - y0) / CASE), w = nx + 1;
    return a >= 0 && b >= 0 && c <= nx && d <= ny && s[d * w + c] - s[b * w + c] - s[d * w + a] + s[b * w + a] === 0;
  };
}
export function allegerVille(ville, { enuInverse, couvert, portee, actif, camera }) {
  const proto = Object.getPrototypeOf(ville.root), origine = proto.visibility, p = new C.Cartesian3(), etat = { evitees: 0 };
  if (typeof origine !== 'function') { console.warn('Allègement indisponible'); return etat; }
  const cadre = (r) => {
    let xa = 1e9, ya = 1e9, xb = -1e9, yb = -1e9;
    for (const lo of [r.west, r.east]) for (const la of [r.south, r.north]) { C.Matrix4.multiplyByPoint(enuInverse, C.Cartesian3.fromRadians(lo, la, 215, undefined, p), p); xa = Math.min(xa, p.x); xb = Math.max(xb, p.x); ya = Math.min(ya, p.y); yb = Math.max(yb, p.y); }
    return couvert(xa, ya, xb, yb) ? [xa, ya, xb, yb] : null;
  };
  proto.visibility = function (image, masque) {
    if (this.tileset === ville && actif()) {
      if (this.cadreCache === undefined) { const r = this.boundingVolume?.rectangle; this.cadreCache = r ? cadre(r) : null; }
      const q = this.cadreCache, c = camera();
      if (q && Math.hypot(Math.max(c.x - q[0], q[2] - c.x), Math.max(c.y - q[1], q[3] - c.y), c.z + 30) < portee) { if (!this.evitee) { this.evitee = true; etat.evitees++; } return C.CullingVolume.MASK_OUTSIDE; }
    }
    return origine.call(this, image, masque);
  };
  return etat;
}
