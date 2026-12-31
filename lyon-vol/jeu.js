import { creerHeros } from './heros.js';
import { AMBIANCES, creerAmbiance } from './ambiances.js';
import { PORTEE } from './batiments.js';
import { allegerVille } from './allegement.js';
import { installerRealisme, shaderVille } from './realisme.js';
const C = window.Cesium;
const $ = (id) => document.getElementById(id);
const rad = Math.PI / 180;
const borne = (x, a, b) => Math.min(b, Math.max(a, x));
const mix = (a, b, k) => a + (b - a) * k;

// ---------- Réglages du vol ----------
const V = {
  croisiere: 28,      // m/s, environ 100 km/h
  boost: 111,         // m/s, environ 400 km/h
  lateral: 18, vertical: 20,
  inertie: 1.5,       // plus grand = plus réactif
  plancher: 22,       // mètres gardés au-dessus des toits et du sol
  plancherDecor: 5,   // idem sur la Presqu'île refaite : on peut voler dans les rues
  plafond: 2500,
  souris: 0.0021,
};
const URL_VILLE = 'https://data.grandlyon.com/files/grandlyon/2023/mesh/tileset.json';
// lon, lat, hauteur (ellipsoïde ; le sol lyonnais est vers 215 à 225 m), cap
const LIEUX = [
  { nom: 'Fourvière', lon: 4.8185, lat: 45.7627, h: 450, cap: 98 },
  { nom: 'Vieux Lyon', lon: 4.8272, lat: 45.7565, h: 320, cap: 2 },
  { nom: 'Bellecour', lon: 4.8322, lat: 45.7535, h: 330, cap: 358 },
  { nom: 'Part-Dieu', lon: 4.8475, lat: 45.7590, h: 390, cap: 75 },
  { nom: 'Gratte-Ciel', lon: 4.8795, lat: 45.7635, h: 340, cap: 2 },
  { nom: 'Confluence', lon: 4.8190, lat: 45.7340, h: 340, cap: 5 },
];
const REPERES = [
  ['Basilique de Fourvière', 4.8226, 45.7623], ['Vieux Lyon', 4.8272, 45.7610], ['Place Bellecour', 4.8320, 45.7578],
  ['Hôtel de Ville', 4.8357, 45.7676], ['Croix-Rousse', 4.8317, 45.7745], ['Part-Dieu', 4.8570, 45.7606],
  ["Parc de la Tête d'Or", 4.8525, 45.7775], ['Gratte-Ciel', 4.8795, 45.7685], ['Confluence', 4.8180, 45.7408],
  ['Perrache', 4.8260, 45.7490], ['Guillotière', 4.8425, 45.7550], ['Gerland', 4.8330, 45.7290],
  ['La Doua', 4.8700, 45.7825], ['Monplaisir', 4.8710, 45.7450], ['Vaise', 4.8050, 45.7800],
  ['Cusset', 4.9000, 45.7660], ['Charpennes', 4.8630, 45.7705], ['Brotteaux', 4.8590, 45.7665],
];

// ---------- Ville ----------
C.RequestScheduler.requestsByServer['data.grandlyon.com:443'] = 18;
const vue = new C.CesiumWidget($('ville'), {
  baseLayer: false,
  useDefaultRenderLoop: false,
  showRenderLoopErrors: false,
  msaaSamples: 1, // le MSAA divisait la fluidité par deux ; FXAA suffit
  contextOptions: { webgl: { powerPreference: 'high-performance', alpha: false } },
});
const scene = vue.scene;
scene.screenSpaceCameraController.enableInputs = false;
scene.screenSpaceCameraController.enableCollisionDetection = false;
scene.globe.showGroundAtmosphere = false;
scene.postProcessStages.fxaa.enabled = true;
scene.fog.enabled = true;
scene.globe.baseColor = C.Color.fromCssColorString('#a5b9c6');
scene.skyAtmosphere.saturationShift = -0.22;
scene.skyAtmosphere.hueShift = 0.02;
if (scene.sun) scene.sun.show = true;
vue.clock.currentTime = C.JulianDate.fromIso8601('2023-08-08T13:00:00Z');
vue.clock.shouldAnimate = false;

const rendu = installerRealisme(scene);
let attente = false, allege = null;
let villePrete = false, ville = null, nbErreursTuiles = 0;
async function chargerVille() {
  ville = await C.Cesium3DTileset.fromUrl(URL_VILLE, {
    maximumScreenSpaceError: 16,
    cacheBytes: 800 * 1048576,
    maximumCacheOverflowBytes: 700 * 1048576,
    skipLevelOfDetail: true,
    dynamicScreenSpaceError: true,
    customShader: shaderVille,
  });
  // Près de la Presqu'île, la ville reste sommaire le temps que le décor refait arrive : il en cache l'essentiel.
  const nouveau = rendu.batiments;
  if (rendu.presDuDecor(j.lon, j.lat)) { attente = true; ville.maximumScreenSpaceError = 96; }
  nouveau.fini.then(() => {
    if (nouveau.couvert) allege = allegerVille(ville, { enuInverse: rendu.enuInverse, couvert: nouveau.couvert, portee: PORTEE - 200, actif: () => nouveau.pret && nouveau.actif, camera: rendu.camera });
    if (attente) { attente = false; ville.maximumScreenSpaceError = 16; }
  });
  ville.tileFailed.addEventListener((e) => { nbErreursTuiles++; if (nbErreursTuiles < 4) console.warn('Tuile en erreur', e.url, e.message); });
  ville.initialTilesLoaded.addEventListener(() => { villePrete = true; });
  ville.shadows = C.ShadowMode.DISABLED;
  ville.environmentMapManager.enabled = false;
  scene.primitives.add(ville);
}

// ---------- État ----------
const heros = creerHeros($('heros'));
const j = { lon: 0, lat: 0, h: 0, v: [0, 0, 0], cap: 0, tang: 0, roulis: 0, allure: 0, boost: 0, sol: 220, solConnu: false, camCap: 0, camTang: 0, dist: 6 };
let choix = 0, enJeu = false, infos = false, temps = 0;
const touches = new Set();
let dx = 0, dy = 0, glisse = false;

function aller(i) {
  const l = LIEUX[i];
  choix = i;
  Object.assign(j, { lon: l.lon * rad, lat: l.lat * rad, h: l.h, v: [0, 0, 0], cap: l.cap * rad, tang: -0.12, roulis: 0, solConnu: false, camCap: l.cap * rad, camTang: -0.12 });
  heros.reinit();
  [...$('lieux').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
}
LIEUX.forEach((l, i) => {
  const b = document.createElement('button');
  b.textContent = l.nom;
  b.onclick = () => aller(i);
  $('lieux').append(b);
});
aller(0);
chargerVille().catch((e) => {
  console.error(e);
  $('erreur').textContent = "La maquette de Lyon ne répond pas. Vérifie la connexion, puis recharge la page.";
});

const ambiance = creerAmbiance();
let messageFin = 0;
function changerAmbiance(i, direct) {
  ambiance.choisir(i, direct);
  if (!rendu.actif) rendu.actif = true;
  messageFin = temps + 3;
  [...$('ambiances').children].forEach((b, k) => b.setAttribute('aria-pressed', k === ambiance.indice));
}
AMBIANCES.forEach((a, i) => {
  const b = document.createElement('button');
  b.textContent = a.nom;
  b.onclick = () => { choixManuel = true; changerAmbiance(i); };
  $('ambiances').append(b);
});
// De 17 h à 7 h, à l'heure du joueur, le jeu passe au soir. Un choix fait à la main reste prioritaire.
let choixManuel = false;
const SOIR = AMBIANCES.findIndex((a) => a.nom === 'Soir de pluie'), ambianceHeure = (h = new Date().getHours()) => (h >= 17 || h < 7 ? SOIR : 0);
changerAmbiance(ambianceHeure(), true);
setInterval(() => { if (!choixManuel && ambianceHeure() !== ambiance.indice) changerAmbiance(ambianceHeure()); }, 30000);

// ---------- Commandes ----------
function capturer() {
  try { const p = document.body.requestPointerLock?.(); p?.catch?.(() => {}); } catch { /* le glisser reste possible */ }
}
function pause() { enJeu = false; touches.clear(); glisse = false; $('menu').classList.remove('cache'); $('jouer').textContent = 'Reprendre'; }
$('jouer').onclick = () => { enJeu = true; $('menu').classList.add('cache'); $('jouer').blur(); vent.demarrer(); capturer(); };
let etaitCapture = false;
document.addEventListener('pointerlockchange', () => {
  const c = !!document.pointerLockElement;
  if (etaitCapture && !c && enJeu) pause();
  etaitCapture = c;
});
addEventListener('mousedown', () => { if (enJeu) { glisse = true; if (!document.pointerLockElement) capturer(); } });
addEventListener('mouseup', () => { glisse = false; });
let sx = null, sy = null;
addEventListener('mousemove', (e) => {
  const capture = !!document.pointerLockElement;
  // Hors capture, on compare les positions : movementX n'est pas fiable partout.
  const mx = capture ? e.movementX : sx === null ? 0 : e.clientX - sx, my = capture ? e.movementY : sy === null ? 0 : e.clientY - sy;
  sx = e.clientX; sy = e.clientY;
  if (enJeu && (capture || glisse)) { dx += borne(mx, -300, 300); dy += borne(my, -300, 300); }
});
addEventListener('keydown', (e) => {
  if (!enJeu) return;
  if (e.code === 'Escape') return pause();
  if (e.code === 'KeyF' && !e.repeat) infos = !infos;
  if (e.code === 'KeyL' && !e.repeat) { choixManuel = true; changerAmbiance(ambiance.indice + 1); }
  if (e.code === 'KeyB' && !e.repeat) rendu.batiments.actif = !rendu.batiments.actif;
  if (e.code === 'KeyR' && !e.repeat) rendu.actif = !rendu.actif;
  const n = /^(?:Digit|Numpad)([1-6])$/.exec(e.code);
  if (n) aller(n[1] - 1);
  touches.add(e.code);
  if (/^(Space|Arrow|Digit)/.test(e.code)) e.preventDefault();
});
addEventListener('keyup', (e) => touches.delete(e.code));
addEventListener('blur', () => touches.clear());

const mort = (x) => (Math.abs(x) < 0.14 ? 0 : (x - Math.sign(x) * 0.14) / 0.86);
function lireCommandes() {
  const t = (...c) => (c.some((k) => touches.has(k)) ? 1 : 0);
  // e.code désigne la position physique : KeyW = Z et KeyA = Q sur un clavier AZERTY.
  const c = {
    av: t('KeyW') - t('KeyS'), lat: t('KeyD') - t('KeyA'), vert: t('Space') - t('KeyC'),
    boost: t('ShiftLeft', 'ShiftRight'), rx: t('ArrowRight') - t('ArrowLeft'), ry: t('ArrowUp') - t('ArrowDown'),
  };
  const m = [...(navigator.getGamepads?.() ?? [])].find((g) => g && g.mapping === 'standard');
  if (m) {
    c.av = borne(c.av - mort(m.axes[1]), -1, 1); c.lat = borne(c.lat + mort(m.axes[0]), -1, 1);
    c.rx = borne(c.rx + mort(m.axes[2]), -1, 1); c.ry = borne(c.ry - mort(m.axes[3]), -1, 1);
    c.boost = Math.max(c.boost, m.buttons[7].value);
    c.vert = borne(c.vert + m.buttons[0].value - m.buttons[1].value, -1, 1);
  }
  if (c.boost > 0.1 && c.av === 0) c.av = 1;
  return c;
}

// ---------- Vol ----------
const R = 6371000;
const relief = new Map(), travailleur = new Worker('relief.js');
travailleur.onmessage = ({ data: d }) => {
  if (d.erreur) console.error('Relief indisponible', d.erreur);
  else if (d.oublier) relief.delete(d.oublier);
  else relief.set(d.uri, d);
};
function hauteurVille(s) { // toits, arbres ou sol, s secondes plus loin sur la trajectoire
  const lat = j.lat + (j.v[1] * s) / R, lon = j.lon + (j.v[0] * s) / (R * Math.cos(j.lat));
  let m;
  for (const { r, z, nx, ny } of relief.values()) {
    if (lon < r[0] || lon > r[2] || lat < r[1] || lat > r[3]) continue;
    const x = Math.floor(((lon - r[0]) / (r[2] - r[0])) * (nx - 1)), y = Math.floor(((lat - r[1]) / (r[3] - r[1])) * (ny - 1));
    const v = z[y * nx + x];
    if (v === v && !(m >= v)) m = v;
  }
  return m;
}
let dernierRelief = -1, garde = V.plancher;
function voler(dt) {
  const c = enJeu ? lireCommandes() : { av: 0, lat: 0, vert: 0, boost: 0, rx: 0, ry: 0 };
  const capAvant = j.cap;
  j.cap += dx * V.souris + c.rx * 1.5 * dt;
  j.tang = borne(j.tang - dy * V.souris + c.ry * 1.1 * dt, -1.35, 1.2);
  dx = dy = 0;

  const cp = Math.cos(j.tang), sp = Math.sin(j.tang), sc = Math.sin(j.cap), cc = Math.cos(j.cap);
  let vmax = mix(V.croisiere, V.boost, c.boost);
  if (c.av > 0) vmax *= 1 + Math.max(0, -sp) * 0.55 - Math.max(0, sp) * 0.2; // piquer accélère, grimper ralentit
  const av = c.av > 0 ? c.av * vmax : c.av * V.croisiere * 0.6;
  const cible = [sc * cp * av + cc * c.lat * V.lateral, cc * cp * av - sc * c.lat * V.lateral, sp * av + c.vert * V.vertical];
  const k = 1 - Math.exp(-V.inertie * dt);
  for (let i = 0; i < 3; i++) j.v[i] += (cible[i] - j.v[i]) * k;

  // Garde de sécurité : on anticipe les toits et les tours jusqu'à 2,8 s devant.
  if (temps - dernierRelief > 0.4 || !dernierRelief) {
    dernierRelief = temps;
    travailleur.postMessage({ lon: j.lon + (j.v[0] * 3) / (R * Math.cos(j.lat)), lat: j.lat + (j.v[1] * 3) / R });
  }
  const ici = hauteurVille(0);
  if (ici !== undefined) { j.sol = ici; j.solConnu = true; }
  garde += ((rendu.decorIci(j.lon, j.lat) ? V.plancherDecor : V.plancher) - garde) * Math.min(1, dt * 1.5);
  for (let s = 0; s <= 2.8; s += 0.2) {
    const z = s ? hauteurVille(s) : ici;
    if (z === undefined) continue;
    const manque = z + garde - j.h;
    if (manque > 0) j.v[2] = Math.max(j.v[2], Math.min(manque / Math.max(s, 0.45), 150));
  }
  if (j.h > V.plafond) j.v[2] = Math.min(j.v[2], 0);

  j.lon += (j.v[0] * dt) / (R * Math.cos(j.lat));
  j.lat += (j.v[1] * dt) / R;
  j.h += j.v[2] * dt;
  if (j.solConnu && j.h < j.sol + 5) { j.h = j.sol + 5; j.v[2] = Math.max(0, j.v[2]); }

  const vit = Math.hypot(...j.v);
  j.allure += (borne(vit / 24, 0, 1) - j.allure) * (1 - Math.exp(-4 * dt));
  j.boost += (borne((vit - 40) / 55, 0, 1) - j.boost) * (1 - Math.exp(-3 * dt));
  const virage = dt > 0 ? (j.cap - capAvant) / dt : 0;
  const roulis = borne(virage * 0.55 + c.lat * 0.35, -1.05, 1.05) * (0.25 + 0.75 * j.allure);
  j.roulis += (roulis - j.roulis) * (1 - Math.exp(-4.5 * dt));
  return vit;
}

// ---------- Caméra ----------
const repere = new C.Matrix4(), rot = new C.Matrix3(), centre = new C.Cartesian3();
const versMonde = (e) => C.Matrix3.multiplyByVector(rot, new C.Cartesian3(e[0], e[1], e[2]), new C.Cartesian3());
let fov = 70;
function placerCamera(dt) {
  const suit = 1 - Math.exp(-9 * dt);
  j.camCap += (j.cap - j.camCap) * suit;
  j.camTang += (j.tang - j.camTang) * suit;
  j.dist += (mix(6.2, 7.4, j.boost) - j.dist) * (1 - Math.exp(-2.5 * dt));
  fov += (mix(70, 98, j.boost) - fov) * (1 - Math.exp(-2.5 * dt));
  const { camCap: a, camTang: p } = j, r = j.roulis * 0.22;
  const dir = [Math.sin(a) * Math.cos(p), Math.cos(a) * Math.cos(p), Math.sin(p)];
  const droite = [Math.cos(a), -Math.sin(a), 0];
  const haut0 = [-Math.sin(a) * Math.sin(p), -Math.cos(a) * Math.sin(p), Math.cos(p)];
  const haut = haut0.map((x, i) => x * Math.cos(r) + droite[i] * Math.sin(r));
  const tremble = j.boost * 0.018;
  const pos = dir.map((x, i) => -x * j.dist + haut0[i] * (1.25 + Math.sin(temps * 31) * tremble) + droite[i] * Math.sin(temps * 23) * tremble);

  C.Cartesian3.fromRadians(j.lon, j.lat, j.h, undefined, centre);
  C.Transforms.eastNorthUpToFixedFrame(centre, undefined, repere);
  C.Matrix4.getMatrix3(repere, rot);
  const cam = scene.camera;
  cam.frustum.fov = fov * rad;
  cam.frustum.near = 1;
  cam.setView({
    destination: C.Cartesian3.add(centre, versMonde(pos), new C.Cartesian3()),
    orientation: { direction: versMonde(dir), up: versMonde(haut) },
  });
  const y = (e) => [e[0], e[2], -e[1]]; // est-nord-haut vers Three.js
  return { camPos: y(pos), camDir: y(dir), camHaut: y(haut), fovy: cam.frustum.fovy };
}

// ---------- Son du vent ----------
const vent = {
  demarrer() {
    if (this.ctx) return this.ctx.resume();
    const ctx = (this.ctx = new AudioContext());
    const buf = ctx.createBuffer(1, ctx.sampleRate * 4, ctx.sampleRate), d = buf.getChannelData(0);
    let b = 0;
    for (let i = 0; i < d.length; i++) { b = 0.97 * b + 0.03 * (Math.random() * 2 - 1); d[i] = b * 5; }
    const src = ctx.createBufferSource();
    src.buffer = buf; src.loop = true;
    this.f = ctx.createBiquadFilter(); this.f.type = 'bandpass'; this.f.Q.value = 0.6;
    this.g = ctx.createGain(); this.g.gain.value = 0;
    src.connect(this.f).connect(this.g).connect(ctx.destination);
    src.start();
  },
  regler(vit) {
    if (!this.ctx) return;
    const x = borne(vit / 120, 0, 1.3), t = this.ctx.currentTime;
    this.g.gain.setTargetAtTime(enJeu ? 0.03 + 0.4 * x : 0, t, 0.15);
    this.f.frequency.setTargetAtTime(220 + 1100 * x, t, 0.15);
  },
};

// ---------- Affichage ----------
function plusProche() {
  let m = null, dm = Infinity;
  for (const [nom, lon, lat] of REPERES) {
    const d = Math.hypot((lon * rad - j.lon) * Math.cos(j.lat), lat * rad - j.lat) * R;
    if (d < dm) { dm = d; m = nom; }
  }
  return dm < 1500 ? m : '';
}
let dernierHud = 0, images = 0, ips = 0, pire = 0;
function hud(t, vit, dt) {
  images++; pire = Math.max(pire, dt);
  if (t - dernierHud < 250) return;
  ips = Math.round((images * 1000) / (t - dernierHud));
  $('vit').textContent = Math.round(vit * 3.6);
  $('alt').textContent = j.solConnu ? Math.max(0, Math.round(j.h - j.sol)) : '…';
  $('lieu').textContent = plusProche();
  $('etat').textContent = infos && ville
    ? `${ips} images/s, pire ${Math.round(pire * 1000)} ms, ${Math.round(ville.totalMemoryUsageInBytes / 1048576)} Mo, ${ville.statistics.numberOfPendingRequests} tuiles en attente, qualité ${ville.maximumScreenSpaceError}/${echelle}`
    : !villePrete ? 'Chargement de la ville…' : temps < messageFin ? ambiance.nom : '';
  adapterQualite();
  images = 0; pire = 0; dernierHud = t;
}
// Vise la fluidité : moins de détail lointain, puis moins de pixels si la machine peine.
let lent = 0, rapide = 0, echelle = 1, essai = null, bloque = 0;
function regler(sse, ech) {
  ville.maximumScreenSpaceError = sse;
  if (ech !== echelle) vue.resolutionScale = echelle = ech;
}
function adapterQualite() {
  if (!ville || attente || document.hidden || temps < 6 || temps < bloque) return;
  const sse = ville.maximumScreenSpaceError;
  lent = ips < 40 ? lent + 1 : 0;
  rapide = ips > 55 ? rapide + 1 : 0;
  if (essai && temps > essai.fin) {
    // Si réduire la qualité n'a rien apporté, le frein est ailleurs : on la rétablit.
    if (ips < essai.ips * 1.12) { regler(essai.sse, essai.ech); bloque = temps + 60; }
    essai = null; lent = 0;
  } else if (!essai && lent >= 8) {
    lent = 0;
    const suite = sse < 28 ? [28, echelle] : echelle > 0.7 ? [sse, 0.7] : null;
    if (suite) { essai = { ips, sse, ech: echelle, fin: temps + 5 }; regler(...suite); }
    else if (rendu.ombres) rendu.ombres = false;
    else if (rendu.ao) rendu.ao = false;
    else if (rendu.reflets) rendu.reflets = false;
  } else if (!essai && rapide >= 24) {
    rapide = 0;
    if (echelle < 1) regler(sse, 1); else if (sse > 12) regler(sse - 2, 1);
  }
}
let largeur = 0, hauteur = 0;
function taille() {
  if (innerWidth === largeur && innerHeight === hauteur) return;
  largeur = innerWidth; hauteur = innerHeight;
  vue.resize();
  heros.taille(largeur, hauteur, Math.min(devicePixelRatio, 1.5));
}
let avant = performance.now();
function boucle(t) {
  requestAnimationFrame(boucle);
  if (!innerWidth || !innerHeight) return;
  if (t - avant < 12.5) return; // environ 72 images/s au plus : inutile de faire chauffer le portable
  const brut = Math.max(0, (t - avant) / 1000), dt = Math.min(brut, 0.1);
  avant = t; temps += dt;
  taille();
  const vit = voler(dt);
  const cam = placerCamera(dt);
  const lumiere = ambiance.avancer(dt);
  rendu.ambiance(lumiere); heros.ambiance(lumiere);
  rendu.maj(temps);
  vue.render();
  heros.dessiner({ t: temps, cap: j.cap, tangage: j.tang * j.allure, roulis: j.roulis, allure: j.allure, boost: j.boost, vent: [-j.v[0], -j.v[2], j.v[1]], ...cam });
  vent.regler(vit);
  hud(t, vit, brut);
}
requestAnimationFrame(boucle);
window.vol = { ambianceHeure, get allege() { return allege; }, changerAmbiance, ambiance, heros, j, relief, V, touches, aller, scene, rendu, get ville() { return ville; }, get ips() { return ips; }, get erreurs() { return nbErreursTuiles; } };
