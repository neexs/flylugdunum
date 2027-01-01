import { creerHeros, PIEDS } from './heros.js';
import { creerMarche, versLocal, versGlobe } from './marche.js';
import { champAdresse } from './adresse.js';
import { creerAccueil } from './accueil.js';
import { suivi } from './leger.js';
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
  plancherDecor: 2.2, // idem sur la Presqu'île refaite : on peut voler dans les rues, à hauteur de passant
  plafond: 2500,
  souris: 0.0021,
};
const URL_VILLE = 'https://data.grandlyon.com/files/grandlyon/2023/mesh/tileset.json';
// lon, lat, hauteur (ellipsoïde ; le sol lyonnais est vers 215 à 225 m), cap
const LIEUX = [
  { nom: 'Fourvière', lon: 4.8185, lat: 45.7627, h: 450, cap: 98 },
  { nom: 'Vieux Lyon', lon: 4.8272, lat: 45.7565, h: 320, cap: 2 },
  { nom: 'Bellecour', lon: 4.8322, lat: 45.7535, h: 330, cap: 358, pied: [4.83262, 45.75806, 285] },
  { nom: 'Rue de la République', lon: 4.8351, lat: 45.7592, h: 262, cap: 3, pied: [4.83585, 45.7618, 3] },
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
let but = null, menuAdresse = null, garde = V.plancher, avisFin = 0, repereA = null;
const heros = creerHeros($('heros'));
const j = { lon: 0, lat: 0, h: 0, v: [0, 0, 0], cap: 0, tang: 0, roulis: 0, allure: 0, boost: 0, sol: 220, solConnu: false, camCap: 0, camTang: 0, dist: 6 };
let choix = 0, mode = 'vol', depart = null, panneau = false, enJeu = false, infos = false, temps = 0;
const touches = new Set();
let dx = 0, dy = 0, glisse = false;

function aller(i) {
  const l = LIEUX[i];
  choix = i;
  Object.assign(j, { lon: l.lon * rad, lat: l.lat * rad, h: l.h, v: [0, 0, 0], cap: l.cap * rad, tang: -0.12, roulis: 0, solConnu: false, camCap: l.cap * rad, camTang: -0.12 });
  mode = 'vol'; but = null; depart = null; garde = V.plancher; montrerCible(null); menuAdresse?.vider();
  [...$('lieux').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
}
LIEUX.forEach((l, i) => {
  const b = document.createElement('button');
  b.textContent = l.nom;
  b.onclick = () => { aller(i); majModes(); };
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
function pause() { if (panneau) return; enJeu = false; touches.clear(); glisse = false; $('menu').classList.remove('cache'); majModes(); }
function majModes() { // le mode en cours propose de reprendre
  const jeu = temps > 0 && dejaJoue && !depart;
  for (const [id, m, nom] of [['jouer', 'vol', 'Voler'], ['marcher', 'marche', 'Marcher']]) { const ici = jeu && (mode === m || (m === 'vol' && mode === 'trajet')); $(id).classList.toggle('actuel', ici); $(id).querySelector('strong').textContent = ici ? 'Reprendre' : nom; }
}
let dejaJoue = false;
function jouer(voulu) {
  const neuf = !dejaJoue; enJeu = dejaJoue = true; $('menu').classList.add('cache'); document.activeElement?.blur(); vent.demarrer(); capturer();
  if (depart) { const d = depart; depart = null; teleporter(d, voulu === 'marche'); }
  else if (voulu === 'marche') { if (mode !== 'marche' && mode !== 'atterrit') marcherDepuisMenu(); }
  else if (mode === 'marche' || mode === 'atterrit') decoller();
  if (neuf) aviser(voulu === 'marche' ? 'V pour t’envoler, T pour aller à une adresse' : 'V pour marcher, T pour aller à une adresse', 6);
}
$('jouer').onclick = () => jouer('vol');
$('marcher').onclick = () => jouer('marche');
let etaitCapture = false;
document.addEventListener('pointerlockchange', () => {
  const c = !!document.pointerLockElement;
  if (etaitCapture && !c && enJeu && !panneau) pause();
  etaitCapture = c;
});
addEventListener('mousedown', () => { if (enJeu && !panneau) { glisse = true; if (!document.pointerLockElement) capturer(); } });
addEventListener('mouseup', () => { glisse = false; });
let sx = null, sy = null;
addEventListener('mousemove', (e) => {
  const capture = !!document.pointerLockElement;
  // Hors capture, on compare les positions : movementX n'est pas fiable partout.
  const mx = capture ? e.movementX : sx === null ? 0 : e.clientX - sx, my = capture ? e.movementY : sy === null ? 0 : e.clientY - sy;
  sx = e.clientX; sy = e.clientY;
  if (enJeu && !panneau && (capture || glisse)) { dx += borne(mx, -300, 300); dy += borne(my, -300, 300); }
});
addEventListener('keydown', (e) => {
  if (!enJeu) return;
  if (panneau) { if (e.code === 'Escape') fermerPanneau(); return; }
  if (e.code === 'Escape') return pause();
  if (e.code === 'KeyT' && !e.repeat) { e.preventDefault(); return ouvrirPanneau(); }
  if (e.code === 'KeyV' && !e.repeat) changerMode();
  if (e.code === 'KeyF' && !e.repeat) infos = !infos;
  if (e.code === 'KeyL' && !e.repeat) { choixManuel = true; changerAmbiance(ambiance.indice + 1); }
  if (e.code === 'KeyB' && !e.repeat) rendu.batiments.actif = !rendu.batiments.actif;
  if (e.code === 'KeyR' && !e.repeat) rendu.actif = !rendu.actif;
  const n = /^(?:Digit|Numpad)([1-7])$/.exec(e.code);
  if (n) { const pied = mode === 'marche'; aller(n[1] - 1); if (pied) marcherDepuisMenu(); }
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
let dernierRelief = -1;
function voler(dt) {
  const c = enJeu && !panneau ? lireCommandes() : { av: 0, lat: 0, vert: 0, boost: 0, rx: 0, ry: 0 };
  const capAvant = j.cap;
  if (mode === 'trajet' && (c.av || c.lat || c.vert || c.boost > 0.1)) { mode = 'vol'; but = null; montrerCible(null); aviser('Trajet interrompu, tu reprends les commandes', 3); }
  j.cap += dx * V.souris + c.rx * 1.5 * dt;
  j.tang = borne(j.tang - dy * V.souris + c.ry * 1.1 * dt, -1.35, 1.2);
  dx = dy = 0;

  const cp = Math.cos(j.tang), sp = Math.sin(j.tang), sc = Math.sin(j.cap), cc = Math.cos(j.cap);
  let vmax = mix(V.croisiere, V.boost, c.boost);
  if (c.av > 0) vmax *= 1 + Math.max(0, -sp) * 0.55 - Math.max(0, sp) * 0.2; // piquer accélère, grimper ralentit
  const av = c.av > 0 ? c.av * vmax : c.av * V.croisiere * 0.6;
  const cible = [sc * cp * av + cc * c.lat * V.lateral, cc * cp * av - sc * c.lat * V.lateral, sp * av + c.vert * V.vertical];
  if (mode === 'trajet') piloter(cible, dt);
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
  const ras = rendu.decorIci(j.lon, j.lat) ? 2 : 5;
  if (j.solConnu && j.h < j.sol + ras) { j.h = j.sol + ras; j.v[2] = Math.max(0, j.v[2]); }

  const vit = Math.hypot(...j.v);
  j.allure += (borne(vit / 24, 0, 1) - j.allure) * (1 - Math.exp(-4 * dt));
  j.boost += (borne((vit - 40) / 55, 0, 1) - j.boost) * (1 - Math.exp(-3 * dt));
  const virage = dt > 0 ? (j.cap - capAvant) / dt : 0;
  const roulis = borne(virage * 0.55 + c.lat * 0.35, -1.05, 1.05) * (0.25 + 0.75 * j.allure);
  j.roulis += (roulis - j.roulis) * (1 - Math.exp(-4.5 * dt));
  return vit;
}

// ---------- Modes : vol, marche, atterrissage et trajet vers une adresse ----------
const carte = creerMarche(), m = { x: 0, y: 0, z: 0, vz: 0, corps: 0, pas: 0, course: 0, phase: 0, pied: 0, recul: 4.3, pose: null };
carte.pret.catch((e) => console.warn('Carte de marche indisponible', e));
const ZONE = "On marche dans la Presqu'île, entre Perrache et les Cordeliers.";
function aviser(t, duree = 4) { $('avis').textContent = t; $('avis').classList.add('vu'); avisFin = temps + duree; }
function montrerCible(a) { repereA = a; $('cible').hidden = !a; if (a) $('cible').firstElementChild.textContent = a.nom; }
const distance = (lon, lat) => { const x = (lon * rad - j.lon) * Math.cos(j.lat) * R, y = (lat * rad - j.lat) * R; return [Math.hypot(x, y), Math.atan2(x, y)]; };
function poserA(x, y, cap) { // debout à cet endroit, sans transition
  mode = 'marche'; but = null; Object.assign(m, { x, y, z: carte.sol(x, y), vz: 0, pas: 0, pied: 1, recul: 4.3 }); j.v = [0, 0, 0]; j.allure = j.boost = j.roulis = 0;
  if (cap !== undefined) { j.cap = j.camCap = m.corps = cap; j.tang = j.camTang = -0.06; }
  versJoueur();
}
function versJoueur() { [j.lon, j.lat, j.h] = versGlobe(m.x, m.y, m.z + PIEDS); }
function changerMode() {
  if (mode === 'marche' || mode === 'atterrit') return decoller();
  const [x, y] = versLocal(j.lon, j.lat), p = carte.proche(x, y, 90);
  if (!p) return aviser(carte.chargee ? ZONE : 'Les rues finissent de charger, réessaie dans un instant.');
  atterrir(p);
}
function atterrir(p) {
  const [x, y] = versLocal(j.lon, j.lat), c = C.Cartesian3.fromRadians(j.lon, j.lat, j.h), z0 = C.Matrix4.multiplyByPoint(rendu.enuInverse, c, c).z - PIEDS, z1 = carte.sol(...p);
  mode = 'atterrit'; but = null; montrerCible(null); m.pose = { a: [x, y, z0], b: [...p, z1], t: 0, d: borne(Math.hypot(p[0] - x, p[1] - y, z1 - z0) / 45, 0.7, 2.8) }; m.corps = j.cap;
}
function decoller() { mode = 'vol'; j.v = [0, 0, 9]; j.h += 0.2; garde = 0; aviser('V pour te reposer', 2.5); }
function marcherDepuisMenu() {
  const l = LIEUX[choix]; const go = () => {
    const [x, y] = versLocal(j.lon, j.lat), ici = !l.pied && carte.proche(x, y, 40);
    if (ici) return poserA(...ici, j.cap);
    const d = l.pied ?? LIEUX.find((q) => q.pied).pied, p = carte.proche(...versLocal(d[0] * rad, d[1] * rad), 60);
    if (p) { poserA(...p, d[2] * rad); if (!l.pied) aviser(ZONE + ' Te voici à Bellecour.', 6); }
  };
  carte.chargee ? go() : carte.pret.then(go);
}
function marcher(dt) {
  const c = enJeu && !panneau ? lireCommandes() : { av: 0, lat: 0, vert: 0, boost: 0, rx: 0, ry: 0 };
  j.cap += dx * V.souris + c.rx * 2 * dt; j.tang = borne(j.tang - dy * V.souris + c.ry * 1.3 * dt, -1.1, 0.75); dx = dy = 0;
  const f = Math.hypot(c.av, c.lat), v = f > 0.05 ? mix(1.9, 6.2, c.boost) * Math.min(1, f) : 0, sc = Math.sin(j.cap), cc = Math.cos(j.cap), k = 1 - Math.exp(-9 * dt);
  const vx = f ? ((sc * c.av + cc * c.lat) / f) * v : 0, vy = f ? ((cc * c.av - sc * c.lat) / f) * v : 0;
  j.v[0] += (vx - j.v[0]) * k; j.v[1] += (vy - j.v[1]) * k;
  const n = Math.max(1, Math.ceil(Math.hypot(j.v[0], j.v[1]) * dt / 0.15)); // petits pas : on ne traverse jamais un mur
  for (let i = 0; i < n; i++) {
    const a = m.x + j.v[0] * dt / n, b = m.y + j.v[1] * dt / n, peut = (x, y) => carte.libre(x, y) && carte.sol(x, y) - m.z < 0.55;
    if (peut(a, b)) { m.x = a; m.y = b; } else if (peut(a, m.y)) { m.x = a; j.v[1] *= 0.6; } else if (peut(m.x, b)) { m.y = b; j.v[0] *= 0.6; } else { j.v[0] = j.v[1] = 0; break; }
  }
  const s = carte.sol(m.x, m.y), sol = m.z <= s + 0.02;
  if (sol && c.vert > 0.5) m.vz = 3.9;
  if (m.vz > 0 || m.z > s + 0.35) { m.vz -= 9.8 * dt; m.z = Math.max(s, m.z + m.vz * dt); if (m.z === s) m.vz = 0; } else { m.vz = 0; m.z += (s - m.z) * (1 - Math.exp(-16 * dt)); }
  const vit = Math.hypot(j.v[0], j.v[1]);
  if (vit > 0.25) { const d = Math.atan2(j.v[0], j.v[1]) - m.corps; m.corps += Math.atan2(Math.sin(d), Math.cos(d)) * (1 - Math.exp(-11 * dt)); }
  m.pas += (borne(vit / 1.6, 0, 1) - m.pas) * (1 - Math.exp(-10 * dt)); m.course += (borne((vit - 2.4) / 3, 0, 1) - m.course) * (1 - Math.exp(-7 * dt)); m.phase += vit * dt * Math.PI / mix(0.74, 1.35, m.course);
  if (temps - dernierRelief > 1) { dernierRelief = temps; travailleur.postMessage({ lon: j.lon, lat: j.lat }); }
  versJoueur(); return vit;
}
function sePoser(dt) {
  const p = m.pose; j.cap += dx * V.souris; j.tang = borne(j.tang - dy * V.souris, -1.1, 0.75); dx = dy = 0;
  p.t = Math.min(1, p.t + dt / p.d); const q = Math.min(1, p.t * 1.5), e = q * q * (3 - 2 * q), g = p.t * p.t * (3 - 2 * p.t); // d'abord au-dessus de la rue, puis vers le sol
  m.x = mix(p.a[0], p.b[0], e); m.y = mix(p.a[1], p.b[1], e); m.z = mix(p.a[2], p.b[2], g); m.corps = j.cap; const fr = 1 - Math.exp(-4 * dt); if (p.t > 0.4) j.tang += (-0.05 - j.tang) * (1 - Math.exp(-3.5 * dt)); j.allure -= j.allure * fr; j.boost -= j.boost * fr; j.roulis -= j.roulis * fr; j.v = [0, 0, 0]; versJoueur();
  if (p.t === 1) { mode = 'marche'; m.vz = m.pas = 0; if (!p.muet) aviser('V pour t’envoler', 2.5); }
  return Math.abs(p.b[2] - p.a[2]) / p.d * (1 - p.t);
}
function hauteurA(lon, lat) { // sol ou toits à cette adresse, si on les connaît déjà
  for (const { r, z, nx, ny } of relief.values()) { if (lon < r[0] || lon > r[2] || lat < r[1] || lat > r[3]) continue; const v = z[Math.floor((lat - r[1]) / (r[3] - r[1]) * (ny - 1)) * nx + Math.floor((lon - r[0]) / (r[2] - r[0]) * (nx - 1))]; if (v === v) return v; }
}
function partir(a) { // s'envole jusqu'à l'adresse
  const pied = mode === 'marche' || mode === 'atterrit'; if (pied) decoller();
  mode = 'trajet'; but = { ...a, pied }; montrerCible(a); aviser(`En route vers ${a.nom}. Une touche de direction reprend la main.`, 5);
}
function piloter(cible, dt) {
  const [d, az] = distance(but.lon, but.lat), e = Math.atan2(Math.sin(az - j.cap), Math.cos(az - j.cap)), toit = hauteurA(but.lon * rad, but.lat * rad) ?? j.sol;
  const haut = Math.max(toit + (but.pied ? 12 : 30), j.solConnu && d > 60 ? j.sol + 25 : 0) + borne(d * 0.22, 0, 210);
  if (d > 25) j.cap += e * (1 - Math.exp(-2.2 * dt));
  const v = borne(d * 0.5, 0, 125) * Math.max(0, Math.cos(e)) ** 2 * borne((j.h - haut + 90) / 70, 0.12, 1), vz = borne((haut - j.h) * 0.7, -45, 42);
  cible[0] = Math.sin(az) * v; cible[1] = Math.cos(az) * v; cible[2] = vz;
  j.tang += (borne(Math.atan2(vz, v + 25) * 0.55 - (d < 260 ? 0.34 : 0.1), -0.6, 0.45) - j.tang) * (1 - Math.exp(-1.8 * dt));
  if (d < 10 && Math.hypot(j.v[0], j.v[1]) < 12 && Math.abs(haut - j.h) < 12) {
    const b = but; but = null; mode = 'vol'; const p = b.pied && carte.proche(...versLocal(b.lon * rad, b.lat * rad), 60);
    if (p) { atterrir(p); m.pose.muet = true; montrerCible(b); } aviser(b.pied && !p ? `${b.nom}, tu y es. ${ZONE}` : `${b.nom}, tu y es.`, 5); setTimeout(() => { if (!but) montrerCible(null); }, 9000);
  }
}
async function teleporter(a, pied = mode === 'marche') {
  $('voile').classList.add('ferme'); await new Promise((ok) => setTimeout(ok, 380)); but = null;
  const lo = a.lon * rad, la = a.lat * rad; if (pied) await carte.pret.catch(() => {});
  const ici = versLocal(lo, la), p = pied && carte.proche(...ici, 60);
  if (p) { const d = Math.atan2(ici[0] - p[0], ici[1] - p[1]); poserA(...p, d); }
  else { // on arrive un peu au sud, au-dessus des toits, l'adresse devant soi
    const reculer = 95 / R; travailleur.postMessage({ lon: lo, lat: la }); let z; for (let i = 0; i < 25 && (z = hauteurA(lo, la)) === undefined; i++) await new Promise((ok) => setTimeout(ok, 160));
    mode = 'vol'; garde = V.plancher; Object.assign(j, { lon: lo, lat: la - reculer, h: (z ?? 300) + 62, v: [0, 0, 0], cap: 0, camCap: 0, tang: -0.42, camTang: -0.42, roulis: 0, solConnu: false });
  }
  montrerCible(a); aviser(pied && !p ? `${a.nom}. ${ZONE}` : a.nom, 5); setTimeout(() => { if (!but) montrerCible(null); }, 12000);
  await new Promise((ok) => setTimeout(ok, 450)); $('voile').classList.remove('ferme');
}
// Panneau d'adresse, ouvert en jeu avec T
let trouvee = null;
const choisirTrouvee = (a) => { trouvee = a; $('y-voler').disabled = $('teleporter').disabled = !a; if (a) $('y-voler').focus(); };
const jeuAdresse = champAdresse($('adresse-jeu'), choisirTrouvee);
menuAdresse = champAdresse($('adresse-menu'), (a) => { depart = a; majModes(); if (a) [...$('lieux').children].forEach((b) => b.setAttribute('aria-pressed', false)); });
function ouvrirPanneau() { panneau = true; touches.clear(); glisse = false; document.exitPointerLock?.(); jeuAdresse.vider(); choisirTrouvee(null); $('aller').hidden = false; jeuAdresse.champ.focus(); }
function fermerPanneau() { $('aller').hidden = true; capturer(); setTimeout(() => { panneau = false; }, 60); }
$('aller').onsubmit = (e) => { e.preventDefault(); if (!trouvee) return; const a = trouvee; fermerPanneau(); partir(a); };
$('teleporter').onclick = () => { const a = trouvee; if (!a) return; fermerPanneau(); teleporter(a); };
$('fermer-aller').onclick = fermerPanneau;
function suivreCible() {
  const c = $('cible'); if (c.hidden) return;
  const a = repereA;
  const z = hauteurA(a.lon * rad, a.lat * rad) ?? j.sol, p = C.SceneTransforms.worldToWindowCoordinates(scene, C.Cartesian3.fromRadians(a.lon * rad, a.lat * rad, z + 6), repereEcran);
  const vu = p && p.x > 0 && p.y > 40 && p.x < innerWidth && p.y < innerHeight; c.style.visibility = vu ? '' : 'hidden'; if (vu) c.style.transform = `translate(${p.x | 0}px,${p.y | 0}px)`;
}
const repereEcran = new C.Cartesian2();

// ---------- Caméra ----------
const repere = new C.Matrix4(), rot = new C.Matrix3(), centre = new C.Cartesian3();
const versMonde = (e) => C.Matrix3.multiplyByVector(rot, new C.Cartesian3(e[0], e[1], e[2]), new C.Cartesian3());
let fov = 70;
function placerCamera(dt) {
  const suit = 1 - Math.exp(-9 * dt);
  j.camCap += (j.cap - j.camCap) * suit;
  j.camTang += (j.tang - j.camTang) * suit;
  const apied = mode === 'marche' || (mode === 'atterrit' && m.pose.t > 0.5); m.pied += ((apied ? 1 : 0) - m.pied) * (1 - Math.exp(-5 * dt));
  j.dist += (mix(mix(6.2, 7.4, j.boost), 4.3, m.pied) - j.dist) * (1 - Math.exp(-2.5 * dt));
  fov += (mix(mix(70, 98, j.boost), 64, m.pied) - fov) * (1 - Math.exp(-2.5 * dt));
  const { camCap: a, camTang: p } = j, r = j.roulis * 0.22;
  const dir = [Math.sin(a) * Math.cos(p), Math.cos(a) * Math.cos(p), Math.sin(p)];
  const droite = [Math.cos(a), -Math.sin(a), 0];
  const haut0 = [-Math.sin(a) * Math.sin(p), -Math.cos(a) * Math.sin(p), Math.cos(p)];
  const haut = haut0.map((x, i) => x * Math.cos(r) + droite[i] * Math.sin(r));
  const tremble = j.boost * 0.018;
  const place = (q) => dir.map((x, i) => -x * q + haut0[i] * (mix(1.25, 0.36, m.pied) + Math.sin(temps * 31) * tremble) + droite[i] * (Math.sin(temps * 23) * tremble + 0.5 * m.pied * Math.min(1, q / 2)) + (i === 2 ? 0.34 * m.pied : 0));
  let q = j.dist;
  if (mode === 'marche') { // la caméra ne traverse ni les murs ni le sol
    let ok = 0.5; for (let d = 0.5; d <= j.dist; d += 0.12) { const e = place(d); if (carte.mur(m.x + e[0], m.y + e[1]) || carte.mur(m.x + e[0] * 1.12, m.y + e[1] * 1.12) || m.z + PIEDS + e[2] < carte.sol(m.x + e[0], m.y + e[1]) + 0.25) break; ok = d; }
    m.recul += (Math.min(ok, j.dist) - m.recul) * (ok < m.recul ? 1 - Math.exp(-25 * dt) : 1 - Math.exp(-3 * dt)); q = Math.min(m.recul, j.dist);
  } else m.recul = j.dist;
  const pos = place(q);
  $('heros').style.opacity = mode === 'marche' ? borne((q - 0.9) / 0.7, 0, 1) : 1; // dans un recoin, le personnage s'efface

  C.Cartesian3.fromRadians(j.lon, j.lat, j.h, undefined, centre);
  C.Transforms.eastNorthUpToFixedFrame(centre, undefined, repere);
  C.Matrix4.getMatrix3(repere, rot);
  const cam = scene.camera;
  cam.frustum.fov = fov * rad;
  cam.frustum.near = mode === 'marche' ? 0.25 : 1;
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
  $('vit').textContent = Math.round(vit * 3.6); $('hauteur').hidden = mode === 'marche';
  if (avisFin && temps > avisFin) { $('avis').classList.remove('vu'); avisFin = 0; }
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
  const vit = mode === 'marche' ? marcher(dt) : mode === 'atterrit' ? sePoser(dt) : voler(dt);
  const cam = placerCamera(dt);
  const lumiere = ambiance.avancer(dt);
  rendu.ambiance(lumiere); heros.ambiance(lumiere);
  rendu.maj(temps);
  vue.render();
  heros.dessiner({ t: temps, cap: m.pied > 0.5 ? m.corps : j.cap, tangage: j.tang * j.allure, roulis: j.roulis, allure: j.allure, boost: j.boost, pied: m.pied, phase: m.phase, pas: mode === 'marche' ? m.pas : 0, course: m.course, ...cam });
  suivreCible();
  vent.regler(vit);
  hud(t, vit, brut);
}
requestAnimationFrame(boucle);
// Écran de chargement : la façade s'efface quand le décor et la ville sont là
let decorFini = 0; rendu.batiments.fini.then(() => { decorFini = performance.now(); });
const accueil = creerAccueil($('chargement'), () => ({ part: 0.06 + 0.72 * (suivi.demandes ? suivi.faits / suivi.demandes : 0) + 0.16 * (decorFini ? 1 : 0) + 0.06 * (villePrete ? 1 : 0), fini: !!decorFini && (villePrete || performance.now() - decorFini > 5000 || !ville) }));
accueil.pret.then(() => { $('jouer').focus({ preventScroll: true }); });
window.vol = { m, carte, teleporter, partir, changerMode, poserA, accueil, get mode() { return mode; }, ambianceHeure, get allege() { return allege; }, changerAmbiance, ambiance, heros, j, relief, V, touches, aller, scene, rendu, get ville() { return ville; }, get ips() { return ips; }, get erreurs() { return nbErreursTuiles; } };
