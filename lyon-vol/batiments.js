// Bâtiments « propres » : murs plans de la maquette 2018, façades redessinées, toits en photo redressée.
// Le photomaillage est découpé à leur emplacement, et reprend la main au loin.
import { creerArbres, QUARTIERS } from './arbres.js';
import { lireModele } from './leger.js';
import { chargerLumiere } from './lumiere.js';
import { creerCache } from './allegement.js';
import { uniformesMatieres, GLSL_MATIERES } from './matieres.js';
const C = window.Cesium;
// Distance en mètres au-delà de laquelle le relevé 3D de 2023 reprend la main ; ?portee=1100 pour comparer.
export const PORTEE = Math.max(60, +(new URLSearchParams(location.search).get('portee') ?? 1100) || 1100);

export function creerBatiments(scene, enu, { commun, uniformes, shaderVille }) {
  const shader = new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: { ...uniformes(), ...uniformesMatieres(['enduit', 'pierre', 'ardoise', 'tuile']) },
    fragmentShaderText: commun + GLSL_MATIERES + `
float bande(float x, float demi, float px) { return clamp((demi - abs(x)) / px + 0.5, 0.0, 1.0); }
float cadre(vec2 p, vec2 demi, vec2 px) { return bande(p.x, demi.x, px.x) * bande(p.y, demi.y, px.y); }
vec3 lin(vec3 c) { return pow(max(c, 0.0), vec3(2.2)); }
vec3 vitre(vec3 v, vec3 n, float alea, vec2 q) {
  vec3 nn = normalize(n + (vec3(hach(vec2(alea, 1.0)), hach(vec2(alea, 2.0)), hach(vec2(alea, 3.0))) - 0.5) * 0.05);
  vec3 r = reflect(v, nn);
  // Le bas des vitres reflète la façade d'en face, le haut reflète le ciel.
  vec3 refl = mix(vec3(0.20, 0.17, 0.14) * uLum, lin(ciel(r)), smoothstep(-0.05, 0.22, r.z + 0.10));
  float fr = 0.10 + 0.90 * pow(1.0 - max(dot(-v, nn), 0.0), 5.0);
  vec3 dedans = vec3(0.018, 0.020, 0.024);
  if (alea > 0.62) dedans = mix(vec3(0.30, 0.28, 0.24), dedans, 0.35 + 0.65 * smoothstep(0.10, 0.34, abs(q.x))); // rideaux
  return mix(dedans, refl, clamp(fr, 0.0, 0.9));
}
// Intérieur de boutique : on suit le regard jusqu'au mur, au sol ou au plafond d'une pièce fictive.
vec3 boutique(vec2 q, vec2 dim, vec3 v, vec3 n, float a) {
  vec3 t = normalize(vec3(-n.y, n.x, 0.0)), d = vec3(dot(v, t), v.z, max(-dot(v, n), 0.05)); float prof = 3.2 + 2.0 * hach(vec2(a, 21.0));
  float tx = (d.x > 0.0 ? dim.x + 0.4 - q.x : -0.4 - q.x) / (abs(d.x) < 1e-3 ? 1e-3 : d.x), ty = (d.y > 0.0 ? dim.y + 0.25 - q.y : -0.05 - q.y) / (abs(d.y) < 1e-3 ? 1e-3 : d.y), tz = prof / d.z, k = min(tx, min(ty, tz));
  vec3 h = vec3(q, 0.0) + d * k; vec3 mur = mix(vec3(0.52, 0.46, 0.37), vec3(0.30, 0.33, 0.32), step(0.6, hach(vec2(a, 22.0)))), c;
  if (k == ty) c = d.y > 0.0 ? vec3(0.62, 0.60, 0.55) * (0.8 + 1.6 * smoothstep(0.16, 0.10, length(fract(h.xz * 0.8) - 0.5))) : vec3(0.16, 0.10, 0.06) * (0.8 + 0.4 * step(0.5, fract(h.x * 5.0)));
  else { // étagères garnies
    vec2 e = vec2(k == tz ? h.x : h.z + 3.0, h.y); vec2 r = vec2(e.x / 0.22, e.y / 0.42), id = floor(r), f = fract(r); float o = hach(id + a * 91.0);
    vec3 obj = 0.03 + 0.26 * vec3(hach(id + 3.0), hach(id + 5.0), hach(id + 8.0)); obj = mix(obj, vec3(dot(obj, vec3(0.33))), 0.62);
    c = mix(mur, obj, step(f.y, 0.25 + 0.55 * o) * step(0.10, f.x) * step(o, 0.86) * step(0.35, e.y) * step(e.y, 2.3)); c = mix(c, vec3(0.20, 0.14, 0.09), step(0.93, f.y) * step(e.y, 2.4));
  }
  float dev = smoothstep(0.75, 0.0, abs(h.z - 0.5)); // présentoirs près de la vitre
  return c * (0.42 + 0.45 * exp(-h.z * 0.18)) + 0.02 * dev;
}
vec3 feu = vec3(0.0); // lumière propre : fenêtres et vitrines
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe, v = normalize(uRot * pe);
  float dist = length(pe);
  if (dist > limite(p.xy, hach(gl_FragCoord.xy))) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC);
  if (dot(n, v) > 0.0) n = -n;
  vec4 f = fsInput.attributes.facade, info = fsInput.attributes.info;
  vec3 c = material.diffuse;
  int genre = int(info.x + 0.5);
  float ombre = 1.0;
  if (genre == 0 || genre == 1) {
    vec3 t = normalize(vec3(-n.y, n.x, 0.0));
    vec2 px = max(fwidth(f.xy), vec2(0.004));
    float u = f.x, h = f.y, W = floor(f.z * 50.0 + 0.5) / 50.0, H = floor(f.w * 50.0 + 0.5) / 50.0, gr = floor(info.z * 1000.0 + 0.5) / 1000.0;
    bool moderne = info.w > 1.5, shop = mod(info.w, 2.0) > 0.5;
    vec3 mur = c;
    // Enduit : nuances larges, grain fin, coulures verticales, pied de mur sali.
    float fin = 1.0 - smoothstep(20.0, 110.0, dist);
    mur *= 0.93 + 0.14 * bruit(vec2(u, h) * 0.45 + gr * 91.0);
    mur *= 1.0 - 0.10 * bruit(vec2(u * 1.1 + gr * 40.0, h * 0.22)) * smoothstep(0.3, 1.0, h / max(H, 1.0));
    mur *= 1.0 + fin * 0.16 * (bruit(vec2(u, h) * 16.0) - 0.5);
    mur *= mix(0.72, 1.0, smoothstep(0.0, 1.8, h + bruit(vec2(u * 1.3, 2.0)) - 0.5));
    float coule = bruit(vec2(u * 3.1 + gr * 77.0, h * 0.16)); mur *= 1.0 - 0.20 * smoothstep(0.55, 0.9, coule) * smoothstep(H - 9.0, H, h);
    mur = mix(mur, dot(mur, vec3(0.33)) * vec3(1.05, 1.0, 0.93), 0.22);
    if (genre == 1) {
      // Pignons : reprises d'enduit, conduits anciens, trace d'un toit disparu, rares jours.
      vec2 k = floor(vec2(u / 4.3, h / 3.7) + gr * 9.0), r = vec2(u, h) - (k - gr * 9.0 + 0.5) * vec2(4.3, 3.7);
      float a = hach(k + gr * 31.0);
      mur *= 1.0 + (a - 0.5) * 0.20 * cadre(r, vec2(1.2 + a, 1.0 + hach(k + 5.0) * 0.8), px + 0.05);
      float conduit = bande(u - W * (0.25 + 0.5 * gr), 0.34, px.x) * step(5.0, W);
      mur *= 1.0 + 0.10 * conduit - 0.22 * bande(abs(u - W * (0.25 + 0.5 * gr)) - 0.36, 0.035, px.x) * step(5.0, W);
      float trace = h - (H * (0.45 + 0.25 * gr) + abs(u - W * 0.5) * -0.42);
      if (gr > 0.55 && W > 6.0) mur *= 1.0 - 0.16 * bande(trace, 0.10, px.y) + 0.05 * step(0.0, -trace);
      float jour = cadre(r - vec2(0.7, 0.2), vec2(0.27, 0.40), px) * step(a, 0.085) * step(3.0, h) * step(h, H - 1.6) * step(4.0, W);
      mur = mix(mur * (1.0 + 0.12 * cadre(r - vec2(0.7, 0.2), vec2(0.38, 0.51), px) * step(a, 0.085)), vec3(0.03, 0.035, 0.04), jour);
      mur *= 1.0 - 0.25 * bande(H - h - 0.12, 0.05, px.y);
    }
    if (genre == 1) c = mix(mur, vec3(0.50, 0.44, 0.355) * dot(mur, vec3(0.333)) / 0.40, 0.55); else c = mur; // pignons moins gris
    if (genre == 0) {
      info.y = floor(info.y + 0.5);
      float rdc = H > 7.0 ? (moderne ? 3.3 : 4.1) : H / max(info.y, 1.0);
      float ne = max(info.y - 1.0, 0.0), he = ne > 0.0 ? (H - rdc - (moderne ? 0.2 : 0.7)) / ne : H;
      float nt = max(1.0, floor(W / (moderne ? 3.3 : 2.75) + 0.35)), lt = W / nt;
      float it = clamp(floor(u / lt), 0.0, nt - 1.0), x = u - (it + 0.5) * lt;
      bool bas = h < rdc;
      float ie = bas ? 0.0 : min(floor((h - rdc) / he), ne - 1.0), y0 = bas ? 0.0 : rdc + ie * he, hh = bas ? rdc : he, y = h - y0;
      if (ne < 0.5 && !bas) y = 99.0;
      vec2 demi; float cy;
      if (bas) { demi = shop ? vec2(lt * 0.5 - 0.28, 1.45) : vec2(0.56, 1.05); cy = shop ? 1.55 : 1.75; if (rdc < 3.6) { demi.y = rdc * 0.34; cy = rdc * 0.45; } }
      else { float hf = moderne ? 1.45 : clamp(he * 0.66 - ie * 0.03, 1.2, 2.55); demi = vec2(moderne ? min(lt * 0.36, 1.1) : min(0.57, lt * 0.3), hf * 0.5); cy = (moderne ? 0.95 : 0.42) + demi.y; }
      vec2 q = vec2(x, y - cy);
      float a = hach(vec2(it + 3.0, ie + 7.0) + gr * 53.0);
      vec3 pierre = mix(c, vec3(0.62, 0.57, 0.49), 0.62) * 1.05;
      if (!moderne) {
        float band = bande(h - (rdc + 0.02), 0.17, px.y) + (bas ? 0.0 : bande(y - 0.08, 0.075, px.y) * 0.8);
        c = mix(c, pierre, clamp(band, 0.0, 1.0));
        c *= 1.0 - 0.28 * bande(h - rdc + 0.24, 0.08, px.y);
        if (bas) c = mix(c, pierre * (1.0 - 0.32 * bande(mod(h, 0.46) - 0.23, 0.018, px.y)), 0.85); // assises de pierre
        c = mix(c, pierre * 1.06, cadre(q, demi + 0.17, px));
        c = mix(c, pierre * 1.16, cadre(q + vec2(0.0, demi.y + 0.12), vec2(demi.x + 0.24, 0.07), px));                   // appui
        c *= 1.0 - 0.38 * cadre(q + vec2(0.0, demi.y + 0.27), vec2(demi.x + 0.22, 0.085), px);                            // ombre de l'appui
        c = mix(c, pierre * 1.12, bas ? 0.0 : cadre(q - vec2(0.0, demi.y + 0.25), vec2(demi.x + 0.26, 0.06), px));         // corniche de fenêtre
      }
      // Volets, pour une partie des immeubles ; les autres ont des jalousies.
      bool volets = !moderne && !bas && gr > 0.58 && lt > demi.x * 4.0 + 0.5;
      if (volets) {
        float vx = abs(x) - demi.x * 1.5 - 0.10; float vol = cadre(vec2(vx, q.y), vec2(demi.x * 0.47, demi.y), px) * step(0.12, a);
        float s = fract(gr * 37.0);
        vec3 tv = s < 0.3 ? vec3(0.20, 0.24, 0.22) : s < 0.5 ? vec3(0.42, 0.42, 0.40) : s < 0.7 ? vec3(0.13, 0.17, 0.21) : s < 0.85 ? vec3(0.22, 0.13, 0.08) : vec3(0.30, 0.36, 0.30);
        tv *= 0.74 + 0.26 * smoothstep(0.1, 0.9, abs(fract(q.y / 0.085) - 0.5) * 2.0);
        tv *= 1.0 - 0.35 * max(bande(abs(q.y) - demi.y * 0.92, 0.03, px.y), bande(q.y, 0.04, px.y));
        c *= 1.0 - 0.30 * cadre(vec2(vx - 0.05, q.y + 0.06), vec2(demi.x * 0.47, demi.y), px) * step(0.12, a);
        c = mix(c, tv, vol);
      }
      if (!moderne && fract(gr * 13.0) > 0.6 && W > 6.0) { // chaînes d'angle
        float bord = min(u, W - u), l = 0.34 + 0.22 * step(0.5, fract(h / 0.92));
        c = mix(c, pierre * (1.0 - 0.25 * bande(mod(h, 0.46) - 0.23, 0.02, px.y)), bande(bord - l * 0.5, l * 0.5, px.x) * 0.9);
      }
      float desc = u - (gr > 0.5 ? 0.62 : W - 0.62); // descente de gouttière
      if (W > 5.0) { c *= 1.0 - 0.3 * bande(desc - 0.10, 0.05, px.x); c = mix(c, vec3(0.20, 0.205, 0.21) * (1.15 - 6.0 * abs(desc)), bande(desc, 0.055, px.x)); }
      // Baie en creux : on suit le regard jusqu'au vitrage, 30 cm derrière le mur.
      float ouvert = cadre(q, demi, px);
      if (ouvert > 0.003) {
        float cn = max(-dot(v, n), 0.12), creux = moderne ? 0.18 : 0.30;
        vec2 g = q + vec2(dot(v, t), v.z) / cn * creux;
        vec3 baie; vec2 lim = demi - abs(g);
        if (min(lim.x, lim.y) > 0.0 || dist > 420.0) {
          vec3 bois = bas && shop ? mix(vec3(0.05, 0.07, 0.07), vec3(0.16, 0.05, 0.04), step(0.6, a)) : mix(vec3(0.62, 0.60, 0.56), vec3(0.24, 0.24, 0.23), step(0.72, gr));
          float vantail = bas && shop ? 1.35 : demi.x;
          float gx = bas && shop ? mod(g.x + demi.x, vantail) - vantail * 0.5 : abs(g.x) - demi.x * 0.5;
          float m = max(1.0 - bande(gx, vantail * 0.5 - (bas && shop ? 0.035 : 0.055), px.x), 1.0 - bande(g.y, demi.y - 0.06, px.y));
          if (!(bas && shop)) m = max(m, max(bande(g.y - demi.y * 0.42, 0.028, px.y), moderne ? 0.0 : bande(g.y + demi.y * 0.22, 0.022, px.y)));
          baie = mix(vitre(v, n, a, g), bois * 0.75, m);
          float allume = bas && shop ? step(hach(vec2(a, 5.0)), 0.72) * 0.9 : step(hach(vec2(a, 6.0)), 0.40) * 0.95;
          feu = uNuit * allume * feuFenetre(hach(vec2(a, 8.0))) * (1.0 - m) * (0.65 + 0.35 * bruit(g * 3.0 + a * 50.0));
          baie *= 1.0 - 0.45 * smoothstep(demi.y - 0.45, demi.y, g.y);
          // Jalousies et lambrequins, typiques des façades lyonnaises.
          if (!moderne && !bas && !volets) {
            float bas_j = demi.y - 0.30 - (a < 0.34 ? demi.y * 2.0 * fract(a * 17.0) * 0.8 : 0.0);
            vec3 lame = mix(vec3(0.52, 0.50, 0.45), vec3(0.34, 0.36, 0.33), step(0.5, gr)) * (0.72 + 0.28 * smoothstep(0.0, 1.0, abs(fract(g.y / 0.075) - 0.5) * 2.0));
            float jal = bande(g.y - (bas_j + demi.y) * 0.5, (demi.y - bas_j) * 0.5, px.y); baie = mix(baie, lame, jal); feu *= 1.0 - 0.93 * jal;
          }
        } else {
          float cote = lim.x < lim.y ? (g.x > 0.0 ? dot(-t, uSol) : dot(t, uSol)) : (g.y > 0.0 ? -1.0 : uSol.z);
          baie = pierre * mix(0.34, 0.95, smoothstep(-0.2, 0.7, cote));
        }
        if (!moderne && !bas && gr < 0.85) { // garde-corps en fer forgé
          float r = max(max(bande(y - cy + demi.y - 0.92, 0.025, px.y), bande(y - cy + demi.y - 0.10, 0.018, px.y)), bande(mod(x, 0.13) - 0.065, 0.011, px.x) * step(y - cy + demi.y, 0.92));
          r = max(r, bande(length(vec2(mod(x, 0.39) - 0.195, y - cy + demi.y - 0.5)) - 0.13, 0.012, px.x) * step(y - cy + demi.y, 0.9));
          baie = mix(baie, vec3(0.02, 0.022, 0.025), r * 0.92); feu *= 1.0 - 0.9 * r;
        }
        c = mix(c, baie, ouvert); feu *= ouvert;
      }
      if (bas && shop) { // enseigne
        float e = cadre(vec2(x, y - 3.38), vec2(lt * 0.5 - 0.16, 0.24), px), s = floor(hach(vec2(floor(it / 2.0), gr * 77.0)) * 6.0);
        vec3 ens = s < 1.0 ? vec3(0.03, 0.05, 0.10) : s < 2.0 ? vec3(0.22, 0.03, 0.03) : s < 3.0 ? vec3(0.02, 0.10, 0.07) : s < 4.0 ? vec3(0.45, 0.42, 0.36) : s < 5.0 ? vec3(0.03) : vec3(0.28, 0.17, 0.05);
        if (rdc > 3.7) c = mix(c, ens, e);
      }
      ombre *= 1.0 - 0.34 * smoothstep(1.1, 0.0, H - h) * step(h, H + 0.3); // ombre de la corniche
    }
    ombre *= mix(0.72, 1.0, smoothstep(0.0, 11.0, h));                       // rue encaissée
  } else if (genre == 2) {
    float fin = 1.0 - smoothstep(25.0, 130.0, dist);
    // Patine : tuiles vieillies par plaques, coulures sombres, mousse au nord.
    float g = dot(c, vec3(0.3, 0.59, 0.11)), pl = bruit(p.xy * 0.31 + info.z * 60.0), pf = bruit(p.xy * 1.7 + 5.0);
    c = mix(c, g * vec3(1.16, 0.98, 0.82), 0.30 + 0.35 * pl) * mix(0.62, 1.02, smoothstep(0.15, 0.75, pl * 0.65 + pf * 0.35));
    if (n.z < 0.985) c = mix(c, vec3(0.085, 0.088, 0.062), 0.42 * smoothstep(0.52, 0.85, pf * 0.5 + bruit(p.xy * 0.6 + 40.0) * 0.5) * smoothstep(-0.25, 0.5, dot(n.xy, vec2(-0.2, 0.98)) + 0.25));
    if (info.y > 0.5) { // rangs de tuiles canal
      float r = fract(f.y / 0.34), co = fract(f.x / 0.21);
      c *= 1.0 + fin * (0.30 * (smoothstep(0.0, 0.25, r) - 0.85) + 0.22 * (sin(co * 6.2832) * 0.5));
      c *= 1.0 + fin * 0.25 * (hach(floor(vec2(f.x / 0.21, f.y / 0.34))) - 0.5);
    } else c *= 1.0 + fin * 0.12 * (bruit(f.xy * 6.0) - 0.5);
  } else if (genre == 10) { // vraie façade en photo : on garde ses couleurs, on ajoute vitres et soir
    float l = dot(c, vec3(0.3, 0.59, 0.11)), pres = 1.0 - smoothstep(6.0, 45.0, dist);
    bool rdc = f.z > 1.5 && f.y < f.z; float baie = rdc ? 0.0 : smoothstep(0.050, 0.012, l) * step(1.0, f.y) * step(f.y, 4.5);
    if (rdc) { // rez-de-chaussée en pierre de taille, à la teinte de l'immeuble
      vec2 uv = vec2(f.x, f.y) / 2.6; vec3 pn = droitN(u_pierre_n, uv); c = mix(vec3(0.44, 0.385, 0.30), c, 0.22) * droitD(u_pierre_d, uv) * (0.86 + 0.2 * pn.z) * mix(0.62, 1.0, smoothstep(0.0, 1.1, f.y + bruit(vec2(f.x * 1.7, 3.0)) * 0.7 - 0.35));
    }
    vec3 r = reflect(v, n); c += baie * lin(ciel(r)) * (0.012 + 0.32 * pow(1.0 - max(dot(-v, n), 0.0), 4.0));
    c *= 1.0 + pres * 0.14 * (bruit(vec2(f.x, f.y) * 24.0) - 0.5);
    vec2 k = floor(vec2(f.x / 2.6, f.y / 3.7)); float a = hach(k + floor(info.z * 900.0));
    if (f.z < 1.5) feu = uNuit * step(f.y, 4.4) * step(a, 0.7) * smoothstep(0.040, 0.010, l) * feuFenetre(hach(k + 9.0)) * 0.62;
  } else if (genre == 12) { // fenêtre creusée : nette de près, photo de loin
    vec2 px = max(fwidth(f.xy), vec2(0.003)), q = f.xy - f.zw * 0.5, demi = f.zw * 0.5; float a = info.z, prox = 1.0 - smoothstep(35.0, 95.0, dist); vec3 ph = c;
    float ton = dot(ph, vec3(0.333)); vec3 bois = mix(vec3(0.56, 0.54, 0.49), vec3(0.30, 0.30, 0.28), step(0.75, hach(vec2(a, 3.0))));
    vec3 net;
    if (info.y > 0.5) { // volets ou jalousies baissés, à la teinte de la photo
      float s = abs(fract(f.y / 0.062) - 0.5) * 2.0; net = ph * (0.80 + 0.32 * smoothstep(0.15, 0.85, s) * clamp(1.4 - px.y * 14.0, 0.0, 1.0)) * (1.0 - 0.45 * bande(q.x, 0.012, px.x));
    } else {
      vec2 g = q; float traverse = demi.y * 0.45;
      net = vitre(v, n, a, g); net = mix(net, ph * 1.3, 0.22);
      // Lambrequin et jalousie remontée en haut de la baie, rideaux clairs derrière la vitre
      float rid = step(0.45, hach(vec2(a, 7.0))) * smoothstep(demi.x * 0.35, demi.x * 0.75, abs(q.x)); net = mix(net, vec3(0.42, 0.40, 0.36) * (0.8 + 0.2 * sin(q.x * 60.0)), rid * 0.55);
      float m = max(1.0 - bande(abs(q.x) - demi.x * 0.5, demi.x * 0.5 - 0.045, px.x), 1.0 - bande(q.y, demi.y - 0.05, px.y)); m = max(m, max(bande(q.y - traverse, 0.026, px.y), demi.y > 0.8 ? bande(q.y + demi.y * 0.25, 0.016, px.y) : 0.0));
      feu = uNuit * step(hach(vec2(a, 6.0)), info.w > 0.5 ? 0.75 : 0.42) * feuFenetre(hach(vec2(a, 8.0))) * 0.95 * (1.0 - m) * (0.6 + 0.4 * bruit(q * 3.0 + a * 50.0));
      net = mix(net, bois, m);
    }
    c = mix(ph, net, prox); feu *= mix(0.85, 1.0, prox);
    ombre *= mix(0.55, 1.0, smoothstep(0.0, 0.35, f.w - f.y)) * mix(0.75, 1.0, smoothstep(0.0, 0.16, min(f.x, f.z - f.x)));
  } else if (genre == 13) { // devanture : cadre de bois peint, vitres et intérieur
    vec2 px = max(fwidth(f.xy), vec2(0.003)), q = f.xy, dim = f.zw; float a = info.z, nb = max(1.0, floor(dim.x / 1.25 + 0.5)), lt = dim.x / nb, it = floor(q.x / lt), x = q.x - (it + 0.5) * lt; bool porte = it == floor(hach(vec2(a, 4.0)) * nb);
    float bas = porte ? 0.10 : 0.46, imposte = dim.y - 0.48; vec3 bois = c * (0.85 + 0.25 * bruit(vec2(q.x * 4.0, q.y * 0.9))) * (0.9 + 0.14 * bruit(q * 30.0));
    float m = 1.0 - bande(x, lt * 0.5 - (porte ? 0.075 : 0.035), px.x); m = max(m, max(1.0 - bande(q.y - (bas + dim.y - 0.06) * 0.5, (dim.y - 0.06 - bas) * 0.5, px.y), bande(q.y - imposte, 0.035, px.y)));
    vec3 g = boutique(q, dim, v, n, info.y), nn = normalize(n + (vec3(hach(vec2(a, it)), hach(vec2(a, it + 9.0)), 0.5) - 0.5) * 0.02), r = reflect(v, nn); float fr = 0.05 + 0.95 * pow(1.0 - max(dot(-v, nn), 0.0), 5.0);
    vec3 refl = mix(vec3(0.17, 0.155, 0.13) * uLum, lin(ciel(r)), smoothstep(0.02, 0.35, r.z)); bool ouverte = hach(vec2(info.y, 31.0)) < 0.80;
    if (!porte && q.y < bas) { vec2 pa = abs(vec2(x, q.y - bas * 0.5)) - vec2(lt * 0.5 - 0.13, bas * 0.5 - 0.09); bois *= 1.0 - 0.45 * bande(max(pa.x, pa.y), 0.012, px.x); }
    feu = ouverte ? uNuit * g * vec3(1.0, 0.74, 0.44) * 1.05 * (1.0 - m) : vec3(0.0);
    c = mix(g * mix(0.30, 0.05, uNuit) * (1.0 - fr) + refl * (fr + 0.06), bois, m); ombre *= mix(0.60, 1.0, smoothstep(0.0, 0.5, dim.y - q.y));
    if (porte) c = mix(c, vec3(0.35, 0.28, 0.14), cadre(vec2(x - lt * 0.5 + 0.14, q.y - 1.05), vec2(0.014, 0.16), px));
  } else if (genre == 14) { // store en toile
    float raie = info.y > 0.5 ? step(0.5, fract(f.x / 0.36)) : 0.0; c = mix(c, vec3(0.62, 0.59, 0.52), raie) * (0.86 + 0.14 * sin(f.x * 17.0)) * (0.92 + 0.14 * bruit(f.xy * vec2(40.0, 30.0))); c *= mix(0.78, 1.0, f.y);
    feu = uNuit * c * vec3(1.0, 0.7, 0.4) * 0.22;
  } else if (genre == 16) { // porte cochère : deux vantaux à panneaux sous un arc
    vec2 px = max(fwidth(f.xy), vec2(0.003)), q = vec2(f.x - f.z * 0.5, f.y); float R = f.z * 0.5, na = f.w - R * 0.55; vec2 e = vec2(q.x, max(q.y - na, 0.0) / 0.55); float arc = clamp((R - length(e)) / px.x + 0.5, 0.0, 1.0);
    vec2 pa = vec2(abs(abs(q.x) - R * 0.5), abs(fract((q.y - 0.15) / 1.05) - 0.5) * 1.05) - vec2(R * 0.5 - 0.16, 0.38); float mo = max(pa.x, pa.y);
    vec3 b = c * (0.75 + 0.4 * bruit(vec2(q.x * 22.0, q.y * 1.6))); b *= 1.0 - 0.55 * bande(mo, 0.018, px.x) + 0.25 * bande(mo + 0.045, 0.02, px.x); b *= 1.0 - 0.8 * bande(q.x, 0.010, px.x); b = mix(b, vec3(0.36, 0.28, 0.12), smoothstep(0.055, 0.045, length(vec2(abs(q.x) - 0.12, q.y - 1.15))));
    c = mix(vec3(0.42, 0.37, 0.29) * droitD(u_pierre_d, f.xy / 1.3), b, arc); ombre *= mix(0.45, 1.0, smoothstep(0.0, 0.7, f.w - f.y));
  } else if (genre == 11) { // vrai toit en photo
    c *= 1.0 + (1.0 - smoothstep(10.0, 70.0, dist)) * 0.16 * (bruit(f.xy * 9.0) - 0.5);
  } else if (genre == 8) { // garde-corps de balcon
    vec2 px = max(fwidth(f.xy), vec2(0.003));
    // De loin, on espace et on épaissit les barreaux pour qu'ils restent nets sans grésiller.
    float pasB = 0.125 * exp2(max(0.0, ceil(log2(px.x * 3.2 / 0.125)))), e = max(0.010, pasB * (pasB > 0.13 ? 0.17 : 0.08));
    bool plein = abs(f.y - 0.98) < max(0.03, px.y * 0.6) || (px.y < 0.09 && abs(f.y - 0.09) < max(0.018, px.y * 0.5));
    if (info.y > 0.5) plein = plein || (f.y > 0.12 && f.y < 0.94);
    else plein = plein || abs(mod(f.x, pasB) - pasB * 0.5) < e || (px.x < 0.03 && abs(length(vec2(mod(f.x, 0.5) - 0.25, f.y - 0.52)) - 0.17) < 0.014);
    if (!plein) discard;
    if (info.y > 0.5 && f.y < 0.94) c = vec3(0.26, 0.29, 0.30);
  } else if (genre == 9) { // lucarne
    vec2 px = max(fwidth(f.xy), vec2(0.003)), q = f.xy - vec2(f.z * 0.5, 0.86);
    c *= 1.08; vec3 w = vitre(v, n, fract(info.z * 71.0), q);
    float m = max(1.0 - bande(abs(q.x) - 0.205, 0.165, px.x), max(1.0 - bande(q.y, 0.50, px.y), bande(q.y - 0.12, 0.02, px.y)));
    c = mix(c, mix(w, vec3(0.50, 0.49, 0.46), m), cadre(q, vec2(0.43, 0.56), px));
    feu = uNuit * step(hach(vec2(info.z * 71.0, floor(p.x / 2.0))), 0.4) * feuFenetre(fract(info.z * 9.0)) * 0.9 * (1.0 - m) * cadre(q, vec2(0.43, 0.56), px);
  } else if (genre == 4) { // briques enduites
    c *= 0.88 + 0.24 * bruit(f.xy * 3.0 + info.z * 70.0);
    c *= mix(0.62, 1.0, smoothstep(0.0, 0.8, f.w - f.y));
  }
  // Matière réelle, à l'échelle du mètre, et son relief
  float atm = 1.0 - smoothstep(35.0, 150.0, dist);
  if (atm > 0.01 && (genre <= 4 || genre == 18 || (genre == 10 && !(f.z > 1.5 && f.y < f.z)) || genre == 11)) {
    vec3 tt = abs(n.z) > 0.95 ? vec3(1.0, 0.0, 0.0) : normalize(vec3(-n.y, n.x, 0.0)), bb = cross(n, tt), dm, nm; float forceN = 0.7;
    if (genre == 2 || genre == 11) {
      bool ard = genre == 11 ? c.r < c.g * 1.22 : info.y < 0.5; vec2 uv = vec2(dot(p, tt), dot(p, bb));
      if (ard) { dm = droitD(u_ardoise_d, uv / 2.4); nm = droitN(u_ardoise_n, uv / 2.4); } else { dm = droitD(u_tuile_d, uv / 2.3); nm = droitN(u_tuile_n, uv / 2.3); forceN = 1.0; }
      dm = mix(vec3(dot(dm, vec3(0.333))), dm, 0.55);
    } else {
      vec2 uv = abs(n.z) > 0.7 ? p.xy : vec2(dot(p, tt), p.z);
      pente(uv); dm = matD(u_enduit_d, uv, 1.7); nm = matN(u_enduit_n, uv, 1.7); dm = mix(vec3(1.0), mix(vec3(dot(dm, vec3(0.333))), dm, 0.35), 0.62); forceN = 0.8;
    }
    float libre = genre == 10 || genre == 0 ? smoothstep(0.03, 0.12, dot(c, vec3(0.333))) : 1.0; // pas sur les vitres
    c *= mix(vec3(1.0), dm * (0.80 + 0.36 * nm.z), atm * libre); n = normalize(n + (tt * nm.x + bb * nm.y) * forceN * atm * libre);
  }
  float dn = dot(n, uSol);
  vec3 O = ambiant(p, n), J = mix(uOmb, O, 0.45) + uLum - uOmb; // à l'ombre, au soleil
  vec3 lum = genre == 2 || genre == 6 || genre == 11 ? mix(O, J, smoothstep(-0.25, 0.75, dn)) : genre == 3 || genre == 10 || genre >= 12 ? mix(mix(O, vec3(dot(O, vec3(0.333))), 0.5) * 1.18, J * 1.06, smoothstep(-0.05, 0.62, dn)) : mix(O * 0.90, J * 1.04, smoothstep(-0.05, 0.62, dn));
  c *= mix(1.0, genre == 2 || genre == 11 ? 0.60 : 0.80, uMouille);
  vec3 total = c * lum * ombre + c * lampes(p, n);
  if (uMouille > 0.01 && (genre == 2 || genre == 11)) { vec3 r = reflect(v, n); total += uMouille * lin(ciel(r)) * (0.03 + 0.5 * pow(1.0 - max(dot(-v, n), 0.0), 4.0)); }
  material.diffuse = clamp(total + feu, 0.0, 1.0);
}`,
  });
  const arbres = creerArbres(scene, enu, { commun, uniformes, portee: PORTEE });
  const etat = { pret: false, actif: true, modeles: [] };
  const maj = () => { const v = etat.pret && etat.actif; for (const m of etat.modeles) m.show = v; shaderVille.setUniform('uCoupe', v ? 1 : 0); arbres.visible = v; };
  async function carteLampes(zone) {
    const im = await createImageBitmap(await (await fetch('batiments/lumieres.png')).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
    const pixels = new Uint8Array(g.getImageData(0, 0, im.width, im.height).data.buffer), z = new C.Cartesian4(zone.x, zone.y, im.width * 2, im.height * 2);
    for (const s of [shader, ...arbres.shaders]) { s.setUniform('uCarteL', new C.TextureUniform({ typedArray: pixels, width: im.width, height: im.height, repeat: false })); s.setUniform('uZoneL', z); }
  }
  async function masque() {
    const i = await (await fetch('batiments/infos.json')).json();
    const im = await createImageBitmap(await (await fetch('batiments/masque.png')).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
    const pixels = new Uint8Array(g.getImageData(0, 0, im.width, im.height).data.buffer), zone = new C.Cartesian4(i.x0, i.y0, i.l, i.h);
    etat.couvert = creerCache({ pixels, l: im.width, h: im.height, x0: i.x0, y0: i.y0, pas: i.l / im.width });
    const tex = () => new C.TextureUniform({ typedArray: pixels, width: im.width, height: im.height, repeat: false, minificationFilter: C.TextureMinificationFilter.LINEAR });
    shaderVille.setUniform('uMasque', tex()); shaderVille.setUniform('uZone', zone); arbres.masque(zone, tex); await carteLampes(zone);
    chargerLumiere([shader, ...arbres.shaders]).catch((e) => console.warn('Lumière précalculée indisponible', e));
  }
  // basePath distinct : CesiumJS s'en sert pour ne pas confondre les modèles dans son cache.
  const charger = async (url, brut = false) => C.Model.fromGltfAsync({ ...(brut ? { url } : { gltf: await lireModele(url + '.z'), basePath: url }), modelMatrix: enu, upAxis: C.Axis.Z, forwardAxis: C.Axis.X, customShader: shader, backFaceCulling: false, enablePick: false, shadows: url.includes('facades') ? C.ShadowMode.RECEIVE_ONLY : C.ShadowMode.ENABLED }) // les murs portent déjà l'ombre des façades
    .then((m) => new Promise((ok, ko) => { m.environmentMapManager.enabled = false; scene.primitives.add(m); etat.modeles.push(m); m.errorEvent.addEventListener(ko); m.readyEvent.addEventListener(ok); }));
  const fini = Promise.all([arbres.pret, masque(), charger('batiments/murs_1.glb'), charger('batiments/murs_2.glb'), charger('batiments/toits.glb'), ...QUARTIERS.flatMap(({ s }) => [charger(`batiments/facades${s}.glb`), charger(`batiments/tremies${s}.glb`, true)]), charger('batiments/pavillons.glb', true), charger('batiments/monuments.glb')])
    .then(() => { etat.pret = true; maj(); })
    .catch((e) => { console.error('Bâtiments indisponibles', e); etat.modeles.forEach((m) => { m.show = false; }); });
  return { shaders: [shader, ...arbres.shaders], arbres, fini, get couvert() { return etat.couvert; }, get pret() { return etat.pret; }, get actif() { return etat.actif; }, set actif(x) { etat.actif = x; maj(); } };
}
