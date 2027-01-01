// Écran de chargement : une façade lyonnaise un soir de 8 décembre. Les lumignons s'allument à mesure que la ville arrive.
const VERRES = ['#ffb545', '#ffb545', '#ffb545', '#e2553a', '#5b93d8', '#62b07c'];
export function creerAccueil(ecran, avancement) {
  const cv = ecran.querySelector('canvas'), g = cv.getContext('2d'), texte = ecran.querySelector('#part'), barre = ecran.querySelector('[role=progressbar]'), passer = ecran.querySelector('#passer');
  const calme = matchMedia('(prefers-reduced-motion: reduce)').matches, debut = performance.now();
  let fond, bougies = [], vu = 0, fini, termine = false, W = 0, H = 0, R = 1, dernier = 0, fin = 0;
  const pret = new Promise((ok) => { fini = ok; });
  const lueur = Object.fromEntries([...new Set(VERRES)].map((c) => { const k = document.createElement('canvas'); k.width = k.height = 128; const q = k.getContext('2d'), d = q.createRadialGradient(64, 64, 0, 64, 64, 64); d.addColorStop(0, c + 'cc'); d.addColorStop(0.25, c + '55'); d.addColorStop(1, c + '00'); q.fillStyle = d; q.fillRect(0, 0, 128, 128); return [c, k]; }));
  function fenetre(q, x, y, l, h, ouverte) {
    const c = Math.max(6, l * 0.11);
    q.fillStyle = '#6d5a5c'; q.fillRect(x - c, y - c * 1.3, l + 2 * c, h + c * 1.3); q.fillStyle = '#7d686a'; q.fillRect(x - c * 1.5, y - c * 2, l + 3 * c, c * 0.8); // encadrement de pierre
    const d = q.createLinearGradient(0, y, 0, y + h); d.addColorStop(0, '#0d1730'); d.addColorStop(1, '#1a2746'); q.fillStyle = d; q.fillRect(x, y, l, h);
    q.fillStyle = '#4a4450'; const t = Math.max(2, l * 0.035); q.fillRect(x + l / 2 - t, y, 2 * t, h); for (const v of [0.42, 0.68]) q.fillRect(x, y + h * v, l, t); q.fillRect(x, y, t * 1.4, h); q.fillRect(x + l - t * 1.4, y, t * 1.4, h);
    // Jalousie remontée à sa hauteur du moment, sous son lambrequin de tôle découpée
    const j = h * ouverte; q.fillStyle = '#56606a'; q.fillRect(x, y, l, j); q.fillStyle = '#3f4852'; for (let k = 4; k < j; k += 5) q.fillRect(x, y + k, l, 1.5);
    q.fillStyle = '#8b8079'; const b = h * 0.085, n = 7; q.beginPath(); q.moveTo(x - 2, y - 2); q.lineTo(x + l + 2, y - 2); q.lineTo(x + l + 2, y + b); for (let k = n; k > 0; k--) q.arc(x + l * (k - 0.5) / n, y + b, l / n / 2, 0, Math.PI); q.closePath(); q.fill();
    q.fillStyle = '#1a2240'; for (let k = 0; k < n; k++) { q.beginPath(); q.arc(x + l * (k + 0.5) / n, y + b * 0.72, l / n * 0.19, 0, 7); q.fill(); }
    q.fillStyle = '#87716f'; q.fillRect(x - c * 1.7, y + h, l + c * 3.4, c * 0.95); q.fillStyle = '#3a2f3c'; q.fillRect(x - c * 1.5, y + h + c * 0.95, l + c * 3, c * 0.45); // appui et son ombre
  }
  function dessinerFond() {
    R = Math.min(devicePixelRatio || 1, 1.5); W = innerWidth; H = innerHeight; cv.width = W * R; cv.height = H * R;
    fond = document.createElement('canvas'); fond.width = cv.width; fond.height = cv.height; const q = fond.getContext('2d'); q.scale(R, R);
    const d = q.createLinearGradient(0, 0, 0, H); d.addColorStop(0, '#4b3644'); d.addColorStop(1, '#5d4144'); q.fillStyle = d; q.fillRect(0, 0, W, H); // enduit rose éteint par la nuit
    let s = 7; const alea = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 900; i++) { q.fillStyle = `rgba(${alea() > 0.5 ? '255,220,200' : '20,10,30'},${alea() * 0.035})`; const t = 20 + alea() * 90; q.fillRect(alea() * W - 40, alea() * H - 40, t, t * (0.3 + alea())); }
    const rangs = H < 560 ? 2 : 3, etage = H / rangs, h = etage * 0.56, l = h * 0.46, n = Math.max(3, Math.round(W / (l * 2.15))), pas = W / n; bougies = [];
    for (let r = 0; r < rangs; r++) {
      const y = etage * r + etage * 0.2; q.fillStyle = '#705a5b'; q.fillRect(0, etage * (r + 1) - etage * 0.045, W, etage * 0.03); q.fillStyle = '#33273a'; q.fillRect(0, etage * (r + 1) - etage * 0.015, W, 3);
      for (let i = 0; i < n; i++) { const x = pas * (i + 0.5) - l / 2; fenetre(q, x, y, l, h, 0.1 + 0.32 * alea()); for (let k = 0; k < 4; k++) bougies.push({ x: x + l * (0.06 + 0.293 * k), y: y + h, t: l * 0.15, c: VERRES[alea() * VERRES.length | 0], o: alea(), f: alea() * 9 }); }
    }
    bougies.sort((a, b) => a.o - b.o);
    for (const b of bougies) { q.fillStyle = b.c + '3a'; verre(q, b); q.fill(); }
  }
  function verre(q, b) { q.beginPath(); q.moveTo(b.x - b.t * 0.42, b.y - b.t * 1.15); q.lineTo(b.x + b.t * 0.42, b.y - b.t * 1.15); q.lineTo(b.x + b.t * 0.32, b.y); q.lineTo(b.x - b.t * 0.32, b.y); q.closePath(); }
  function image(t) {
    if (termine) return;
    requestAnimationFrame(image);
    if (t - dernier < 70) return; dernier = t;
    if (innerWidth !== W || innerHeight !== H) dessinerFond();
    const a = avancement(), cible = a.fini ? 1 : Math.min(0.97, a.part); vu += (cible - vu) * (a.fini ? 0.28 : 0.10); if (a.fini && vu > 0.992) vu = 1;
    const n = Math.floor(vu * bougies.length + 1e-6); g.setTransform(R, 0, 0, R, 0, 0); g.globalCompositeOperation = 'source-over'; g.drawImage(fond, 0, 0, W, H);
    for (let i = 0; i < n; i++) { const b = bougies[i]; g.fillStyle = b.c; g.globalAlpha = 0.9; verre(g, b); g.fill(); }
    g.globalCompositeOperation = 'lighter';
    for (let i = 0; i < n; i++) { const b = bougies[i], v = calme ? 1 : 0.86 + 0.14 * Math.sin(t / 130 + b.f * 7) * Math.sin(t / 210 + b.f * 3), r = b.t * 5.2; g.globalAlpha = 0.5 * v; g.drawImage(lueur[b.c], b.x - r, b.y - b.t * 0.7 - r, 2 * r, 2 * r); g.globalAlpha = 0.95; g.fillStyle = '#fff2cf'; g.beginPath(); g.ellipse(b.x, b.y - b.t * 0.72, b.t * 0.10, b.t * 0.26 * v, 0, 0, 7); g.fill(); }
    g.globalAlpha = 1; const p = Math.round(vu * 100); texte.textContent = `${p} %`; barre.setAttribute('aria-valuenow', p);
    if (t - debut > 12000) passer.hidden = false;
    if (vu === 1 && !fin) fin = t;
    if (fin && t - fin > 550) sortir();
  }
  function sortir() { if (termine) return; termine = true; ecran.classList.add('parti'); setTimeout(() => ecran.remove(), calme ? 50 : 1100); fini(); }
  passer.onclick = sortir; dessinerFond(); requestAnimationFrame(image);
  return { pret, sortir };
}
