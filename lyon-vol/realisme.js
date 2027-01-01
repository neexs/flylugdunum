// Rendu réaliste : ciel et nuages, brume aérienne, occlusion ambiante, eau, étalonnage.
// Tout est calculé dans un repère local (est, nord, haut) centré sur Lyon.
import { creerBatiments, PORTEE } from './batiments.js';
import { adoucirOmbres } from './ombres.js';
import { GLSL_LUMIERE, uniformesLumiere } from './lumiere.js';
const C = window.Cesium;
const ORIGINE = C.Cartesian3.fromDegrees(4.835, 45.762, 215);
const ENU = C.Transforms.eastNorthUpToFixedFrame(ORIGINE);
const ENU_INV = C.Matrix4.inverseTransformation(ENU, new C.Matrix4());
const GEOIDE = 50;          // écart entre altitude IGN et hauteur ellipsoïdale à Lyon
const ETENDUE = 9000;       // demi-côté de la carte de l'eau, en mètres

// Paramètres d'ambiance partagés par le ciel, l'eau et la ville.
const V3 = ['uSol', 'uHor', 'uHorOpp', 'uMil', 'uZen', 'uLueur', 'uLum', 'uOmb'];
const amb = Object.fromEntries([...V3, 'uGain', 'uNuC', 'uNuS'].map((n) => [n, new C.Cartesian3()]));
const nb = { uHalo: 1, uDisque: 1, uSat: 1.14, uDeb: 0, uCouv: 0, uOmbNu: 0.17, uVoile: 11500, uNappe: 0, uNuit: 0, uMouille: 0, uPluie: 0 };

const COMMUN = `
float hach(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
// Place Bellecour : toujours refaite, car le relevé de 2023 y montre un chantier.
bool surPlace(vec2 p) { vec2 q = p - vec2(-232.0, -478.0); return abs(dot(q, vec2(0.927, -0.375))) < 146.0 && abs(dot(q, vec2(0.375, 0.927))) < 92.0; }
float limite(vec2 p, float h) { return surPlace(p) ? 1100.0 - 160.0 * h : ${PORTEE.toFixed(1)} - ${Math.min(160, PORTEE * 0.3).toFixed(1)} * h; }
float bruit(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hach(i), hach(i + vec2(1, 0)), f.x), mix(hach(i + vec2(0, 1)), hach(i + vec2(1, 1)), f.x), f.y);
}
vec3 ciel(vec3 d) {
  float h = max(d.z, 0.0), m = max(dot(d, uSol), 0.0);
  float cote = dot(d.xy, uSol.xy) / max(length(d.xy) * length(uSol.xy), 1e-4) * 0.5 + 0.5;
  vec3 c = mix(mix(uHorOpp, uHor, cote * cote), uMil, smoothstep(0.0, 0.28, h));
  c = mix(c, uZen, smoothstep(0.12, 0.95, h));
  c += uLueur * uHalo * (0.16 * pow(m, 6.0) + 0.30 * pow(m, 60.0));
  float f = max(c.r, max(c.g, c.b)); // éblouissement doux : sans cela le rouge sature seul et l'orange vire au jaune
  return f > 0.86 ? c * (0.86 + 0.14 * (1.0 - exp((0.86 - f) / 0.14))) / f : c;
}`;

// Éclairage des rues, lu dans une carte calculée à partir de la position des lampadaires.
const LAMPES = `
vec3 lampes(vec3 p, vec3 n) {
  if (uNuit < 0.01) return vec3(0.0);
  vec2 k = (p.xy + n.xy * 3.0 - uZoneL.xy) / uZoneL.zw;
  vec3 t = texture(uCarteL, k).rgb;
  float h = p.z - (t.b * 63.75 - 20.0);
  return uNuit * t.r * exp(-max(h - 3.5, 0.0) / 3.2) * mix(0.7, 1.0, clamp(n.z, 0.0, 1.0)) * vec3(1.0, 0.58, 0.26) * 3.2;
}
vec3 feuFenetre(float a) { return mix(vec3(1.0, 0.56, 0.22), vec3(1.0, 0.80, 0.56), a) * (0.35 + 0.65 * fract(a * 7.3)); }
`;

const AO = `
uniform sampler2D depthTexture;
uniform float uAO;
in vec2 v_textureCoordinates;
vec3 oeil(vec2 uv) {
  if (texture(depthTexture, uv).r > 0.999) return vec3(0.0, 0.0, -1e6);
  float d = czm_readDepth(depthTexture, uv);
  vec4 p = czm_inverseProjection * vec4(uv * 2.0 - 1.0, d, 1.0);
  return p.xyz / p.w;
}
void main() {
  vec2 uv = v_textureCoordinates, px = 1.0 / czm_viewport.zw;
  vec3 p = oeil(uv);
  float dist = -p.z;
  if (uAO < 0.5 || dist > 2500.0) { out_FragColor = vec4(1.0); return; }
  vec3 a = oeil(uv + vec2(px.x, 0)) - p, b = p - oeil(uv - vec2(px.x, 0));
  vec3 c = oeil(uv + vec2(0, px.y)) - p, d = p - oeil(uv - vec2(0, px.y));
  vec3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(d.z) ? c : d));
  float ang = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.28318;
  float som = 0.0;
  // Spirale de 14 points, de l'angle de corniche (0,6 m) à la rue encaissée (14 m).
  for (int i = 0; i < 14; i++) {
    float t = (float(i) + 0.5) / 14.0, r = mix(0.6, 14.0, t * t), f = ang + float(i) * 2.39996;
    vec2 o = vec2(cos(f), sin(f)) * min(r * czm_projection[1][1] * 0.5 / dist, 0.18);
    o.x *= czm_viewport.w / czm_viewport.z;
    vec2 q = uv + o;
    if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) continue;
    vec3 v = oeil(q) - p;
    float l = length(v);
    som += max(0.0, dot(v / max(l, 1e-3), n) - 0.12) * (1.0 - smoothstep(r * 1.2, r * 2.6 + 1.0, l));
  }
  float ao = clamp(1.0 - som / 14.0 * 2.3, 0.0, 1.0);
  float k = dist / 2560.0 * 255.0;
  out_FragColor = vec4(mix(ao, 1.0, smoothstep(1200.0, 2500.0, dist)), floor(k) / 255.0, fract(k), 1.0);
}`;

// Reflets de la scène elle-même sur le sol mouillé et l'eau : on suit le rayon réfléchi dans l'image.
const REFLET = `
uniform sampler2D colorTexture;
uniform sampler2D depthTexture;
uniform mat3 uRot;
uniform vec3 uCam;
uniform float uTemps;
uniform float uActif;
uniform float uMouille;
uniform float uPluie;
uniform sampler2D uCarteEau;
uniform float uHalo;
${V3.map((n) => `uniform vec3 ${n};`).join('\n')}
in vec2 v_textureCoordinates;
${COMMUN}
vec3 oeil(vec2 uv) {
  if (texture(depthTexture, uv).r > 0.999) return vec3(0.0, 0.0, -1e6);
  vec4 p = czm_inverseProjection * vec4(uv * 2.0 - 1.0, czm_readDepth(depthTexture, uv), 1.0);
  return p.xyz / p.w;
}
vec2 ecran(vec3 q) { vec4 c = czm_projection * vec4(q, 1.0); return c.xy / c.w * 0.5 + 0.5; }
void main() {
  out_FragColor = vec4(0.0);
  vec2 uv = v_textureCoordinates, px = 1.0 / czm_viewport.zw;
  vec3 p = oeil(uv);
  float dist = length(p);
  if (uActif < 0.5 || dist > 1500.0) return;
  vec3 dw = normalize(uRot * p), sol = uCam + dw * dist;
  vec2 me = sol.xy / ${(2 * ETENDUE).toFixed(1)} + 0.5; vec4 ce = texture(uCarteEau, vec2(me.x, 1.0 - me.y));
  float eau = smoothstep(0.4, 0.8, ce.g) * smoothstep(1.4, 0.8, abs(sol.z + dot(sol.xy, sol.xy) / 12742000.0 - (130.0 + ce.r * 127.5 + ${GEOIDE.toFixed(1)} - 215.0)));
  if (eau + uMouille < 0.01) return;
  vec3 a = oeil(uv + vec2(px.x, 0)) - p, b = p - oeil(uv - vec2(px.x, 0));
  vec3 c = oeil(uv + vec2(0, px.y)) - p, d = p - oeil(uv - vec2(0, px.y));
  vec3 n = uRot * normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(d.z) ? c : d));
  float plat = smoothstep(0.90, 0.975, n.z);
  if (plat < 0.01) return;
  float f = bruit(sol.xy * 0.22) * 0.6 + bruit(sol.xy * 0.9 + 9.0) * 0.4;
  float flaque = max(smoothstep(0.50, 0.60, f), eau);
  float rug = mix(0.075, 0.006, flaque) + eau * 0.012 + dist * 0.00001;
  vec2 g = vec2(hach(gl_FragCoord.xy), hach(gl_FragCoord.yx + 31.0)) - 0.5;
  vec2 onde = vec2(bruit(sol.xy * 2.6 + uTemps * 1.7), bruit(sol.yx * 2.6 - uTemps * 1.5)) - 0.5;
  vec3 m = normalize(vec3(g * rug + onde * (0.010 + 0.03 * eau) * exp(-dist / 250.0), 1.0)), r = reflect(dw, m);
  r.z = max(r.z, 0.004); vec3 re = r * uRot; // transposée : retour au repère de la caméra
  float t = 0.25 + dist * 0.004, pas = 0.35 + dist * 0.012; bool touche = false; vec2 s = uv; float av = 0.0;
  t += pas * hach(gl_FragCoord.xy + 5.0);
  for (int i = 0; i < 28; i++) {
    vec3 q = p + re * t; if (q.z > -0.2) break;
    s = ecran(q); if (s.x < 0.0 || s.y < 0.0 || s.x > 1.0 || s.y > 1.0) break;
    float e = oeil(s).z - q.z;
    if (e > 0.0 && e < pas * 2.2 + 1.0) { touche = true; break; }
    av = t; t += pas; pas *= 1.19;
  }
  vec3 col = ciel(normalize(vec3(r.xy, max(r.z, 0.02)))) * 0.85;
  if (touche) {
    for (int i = 0; i < 5; i++) { float mi = (av + t) * 0.5; vec3 q = p + re * mi; if (oeil(ecran(q)).z > q.z) t = mi; else av = mi; }
    s = ecran(p + re * t); vec2 bo = smoothstep(vec2(0.0), vec2(0.07), s) * smoothstep(vec2(0.0), vec2(0.07), 1.0 - s);
    col = mix(col, texture(colorTexture, s).rgb, bo.x * bo.y);
  }
  float fr = 0.05 + 0.95 * pow(1.0 - max(dot(-dw, m), 0.0), 4.0);
  float force = max(uMouille * mix(0.62, 1.0, flaque), eau * (touche ? 0.75 : 0.0));
  out_FragColor = vec4(col, clamp((fr + 0.05 * uMouille) * force * plat, 0.0, 0.92) * smoothstep(1500.0, 900.0, dist));
}`;

// Halo autour de ce qui éblouit : lampes, fenêtres, soleil dans les vitres.
const HALO = `
uniform sampler2D colorTexture;
uniform float uNuit;
in vec2 v_textureCoordinates;
void main() {
  vec3 s = vec3(0.0); float w = 0.0, asp = czm_viewport.w / czm_viewport.z;
  float a0 = 6.2832 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  for (int i = 0; i < 26; i++) {
    float r = sqrt((float(i) + 0.5) / 26.0), a = float(i) * 2.39996 + a0, p = exp(-r * r * 3.5);
    vec3 c = texture(colorTexture, v_textureCoordinates + vec2(cos(a) * asp, sin(a)) * r * 0.045).rgb;
    s += c * smoothstep(mix(0.93, 0.50, uNuit), 1.05, max(c.r, max(c.g, c.b))) * p; w += p;
  }
  out_FragColor = vec4(s / w, 1.0);
}`;

const FINAL = `
uniform sampler2D colorTexture;
uniform sampler2D depthTexture;
uniform sampler2D aoTexture;
uniform sampler2D refletTexture;
uniform sampler2D haloTexture;
uniform mat3 uRot;
uniform vec3 uCam;
uniform float uTemps;
uniform float uAO;
${[...V3, 'uGain', 'uNuC', 'uNuS'].map((n) => `uniform vec3 ${n};`).join('\n')}
${Object.keys(nb).map((n) => `uniform float ${n};`).join('\n')}
in vec2 v_textureCoordinates;
${COMMUN}
float nuage(vec2 p, int octaves) {
  p = p / 1500.0 + vec2(uTemps * 0.004, 0.0) + 7.3;
  float s = 0.0, a = 0.5;
  for (int i = 0; i < octaves; i++) { s += a * bruit(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
  return smoothstep(0.50, 0.78, s + uCouv + (octaves < 5 ? 0.047 : 0.0));
}
// Nappe de brume basse : épaisseur traversée entre deux hauteurs, décroissance de 38 m.
float nappe(float za, float zb, float dist) {
  const float H = 38.0;
  za = max(za, -15.0); zb = max(zb, -15.0);
  float dz = (zb - za) / H;
  return dist / 260.0 * (abs(dz) < 0.001 ? exp(-za / H) : (exp(-za / H) - exp(-zb / H)) / dz);
}
float pluie(vec3 d, float dist) {
  float s = 0.0;
  for (int i = 0; i < 4; i++) {
    float L = 7.0 * pow(1.8, float(i)); if (dist < L) break;
    vec2 p = vec2(atan(d.y, d.x) * L * 8.0, d.z / max(length(d.xy), 0.12) * L * 1.5 + uTemps * 9.0);
    float k = floor(p.x); p.y += hach(vec2(k, float(i) + 3.0)) * 37.0; p.x += p.y * 0.04; vec2 f = fract(p);
    s += step(0.60, hach(vec2(floor(p.x), floor(p.y) + float(i) * 91.0))) * smoothstep(0.05, 0.0, abs(f.x - 0.5)) * smoothstep(0.0, 0.4, f.y) * smoothstep(1.0, 0.7, f.y) * (0.9 - 0.15 * float(i));
  }
  return s;
}
void main() {
  vec2 uv = v_textureCoordinates, px = 1.0 / czm_viewport.zw;
  bool vide = texture(depthTexture, uv).r > 0.999;
  vec4 q = czm_inverseProjection * vec4(uv * 2.0 - 1.0, vide ? 0.5 : czm_readDepth(depthTexture, uv), 1.0);
  vec3 pe = q.xyz / q.w, d = normalize(uRot * pe);
  vec3 c; float loin = 1e6, perce = 1.0;
  if (vide || length(pe) > 60000.0) {
    c = ciel(d);
    if (d.z > 0.015) {
      vec2 pn = uCam.xy + d.xy / d.z * max(2100.0 - uCam.z, 300.0);
      float n = nuage(pn, 5);
      if (n > 0.01) {
        float ombre = nuage(pn + uSol.xy * 420.0, 3);
        vec3 cn = mix(uNuC, uNuS, clamp(ombre * 0.75 + n * 0.2, 0.0, 1.0));
        c = mix(c, cn, n * 0.9 * smoothstep(0.015, 0.16, d.z)); perce = 1.0 - 0.75 * n * smoothstep(0.015, 0.16, d.z);
      }
    }
    // Soleil : petit disque au bord fondu dans son éblouissement, voilé par les nuages.
    float ec = length(d - uSol);
    c += uDisque * perce * (mix(uLueur, vec3(1.0), 0.6) * smoothstep(0.0095, 0.0055, ec) + mix(uLueur, vec3(1.0), 0.25) * (0.55 * exp(-ec / 0.012) + 0.20 * exp(-ec / 0.05)));
    if (uNappe > 0.001) c = mix(ciel(normalize(vec3(d.xy, 0.03))), c, exp(-uNappe * nappe(uCam.z, uCam.z + d.z * 30000.0, 30000.0)));
  } else {
    float dist = length(pe); loin = dist;
    c = texture(colorTexture, uv).rgb;
    vec3 moy = 0.25 * (texture(colorTexture, uv + vec2(px.x, 0)).rgb + texture(colorTexture, uv - vec2(px.x, 0)).rgb
      + texture(colorTexture, uv + vec2(0, px.y)).rgb + texture(colorTexture, uv - vec2(0, px.y)).rgb);
    c = max(c + clamp((c - moy) * 0.55, -0.09, 0.09) * (1.0 - smoothstep(500.0, 2500.0, dist)), 0.0);
    // Occlusion ambiante, lissée sans déborder des silhouettes.
    float ao = 0.0, w = 0.0, z0 = -pe.z;
    if (uAO > 0.5 && dist < 2500.0) {
      for (int i = -2; i <= 1; i++) for (int k = -2; k <= 1; k++) {
        vec2 o = uv + (vec2(i, k) + 0.5) * 2.0 * px;
        vec3 t = texture(aoTexture, o).rgb;
        float p = exp(-abs((t.g * 255.0 + t.b) / 255.0 * 2560.0 - z0) / (0.6 + z0 * 0.012));
        ao += t.r * p; w += p;
      }
      ao = w > 0.001 ? ao / w : 1.0;
      c *= mix(vec3(0.42, 0.47, 0.56), vec3(1.0), ao);
    }
    vec4 rf = vec4(0.0); float wr = 0.0;
    for (int i = -1; i <= 1; i++) for (int k = -1; k <= 1; k++) { vec4 x = texture(refletTexture, uv + vec2(i, k) * vec2(2.0, 2.4) * px); rf += vec4(x.rgb * (x.a + 0.001), x.a); wr += x.a + 0.001; }
    float ar = min(rf.a / 9.0, texture(refletTexture, uv).a * 1.6);
    vec3 sol = uCam + d * dist;
    if (uOmbNu > 0.001) c *= 1.0 - uOmbNu * nuage(sol.xy + uSol.xy / max(uSol.z, 0.3) * 2100.0, 3);
    // Étalonnage : contraste doux, soleil un peu chaud.
    vec3 l = pow(c, vec3(2.2)) * uGain + uDeb * vec3(0.8, 0.95, 1.15);
    l = mix(l, rf.rgb / wr * rf.rgb / wr, ar);
    l *= 0.80; l = l * (2.51 * l + 0.03) / (l * (2.43 * l + 0.59) + 0.14); // courbe de film
    float g = dot(l, vec3(0.2126, 0.7152, 0.0722));
    l = max(mix(vec3(g), l, uSat), 0.0) * mix(vec3(0.90, 0.99, 1.12), vec3(1.03, 1.0, 0.95), smoothstep(0.0, 0.45, g)); // ombres froides, lumières chaudes
    c = pow(l, vec3(1.0 / 2.2));
    // Brume : plus dense près du sol, elle absorbe d'abord le bleu et renvoie la couleur du ciel.
    float H = 700.0, dz = (sol.z - uCam.z) / H;
    float k = abs(dz) < 0.001 ? 1.0 : (1.0 - exp(-dz)) / dz;
    float tau = dist / uVoile * exp(-max(uCam.z, 0.0) / H) * k + 2.5 * smoothstep(9000.0, 19000.0, dist);
    float nap = 0.0;
    if (uNappe > 0.001) nap = uNappe * nappe(uCam.z, sol.z, dist) * mix(0.55, 1.35, bruit(sol.xy / 420.0 + uTemps * 0.01));
    vec3 T = exp(-tau * vec3(0.80, 1.0, 1.28) - nap);
    c = c * T + ciel(normalize(vec3(d.xy, 0.015))) * (1.0 - T);
  }
  vec3 ha = vec3(0.0);
  for (int i = -2; i <= 2; i++) for (int k = -2; k <= 2; k++) ha += texture(haloTexture, uv + vec2(i, k) * 5.0 * px).rgb;
  c += ha / 25.0 * mix(0.35, 1.3, uNuit);
  if (uPluie > 0.01) c += pluie(d, loin) * uPluie * (0.02 + 0.10 * uHor);
  vec2 e = uv - 0.5;
  c *= 1.0 - 0.34 * dot(e, e);
  c += (hach(gl_FragCoord.xy + fract(uTemps) * 61.0) - 0.5) / 160.0;
  out_FragColor = vec4(c, 1.0);
}`;

export const shaderVille = new C.CustomShader({
  lightingModel: C.LightingModel.UNLIT, // la lumière est déjà dans les photos
  uniforms: {
    uRot: { type: C.UniformType.MAT3, value: C.Matrix3.IDENTITY.clone() },
    uCam: { type: C.UniformType.VEC3, value: new C.Cartesian3() },
    uTemps: { type: C.UniformType.FLOAT, value: 0 },
    uReel: { type: C.UniformType.FLOAT, value: 1 },
    ...Object.fromEntries(V3.map((n) => [n, { type: C.UniformType.VEC3, value: amb[n].clone() }])),
    uHalo: { type: C.UniformType.FLOAT, value: 1 }, uDisque: { type: C.UniformType.FLOAT, value: 1 },
    uNuit: { type: C.UniformType.FLOAT, value: 0 }, uMouille: { type: C.UniformType.FLOAT, value: 0 },
    uCoupe: { type: C.UniformType.FLOAT, value: 0 },
    uZone: { type: C.UniformType.VEC4, value: new C.Cartesian4(0, 0, 1, 1) },
    uMasque: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) },
    uEau: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) },
  },
  fragmentShaderText: COMMUN + `
float vagues(vec2 p) {
  return bruit(p * 0.35 + uTemps * 0.35) * 0.55 + bruit(p * 0.9 - uTemps * vec2(0.5, 0.3)) * 0.3 + bruit(p * 2.3 + uTemps * vec2(-0.6, 0.8)) * 0.15;
}
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe, v = normalize(uRot * pe);
  if (uCoupe > 0.5 && length(pe) < limite(p.xy, hach(gl_FragCoord.xy))) { // place aux bâtiments redessinés
    vec2 k = (p.xy - uZone.xy) / uZone.zw;
    if (all(greaterThan(k, vec2(0.0))) && all(lessThan(k, vec2(1.0)))) {
      vec3 q = texture(uMasque, k).rgb;
      if (q.r > 0.2) discard; // tout le sol y est refait
    }
  }
  if (uReel < 0.5) return;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC), c = material.diffuse, brut = c;
  float dist = length(pe);
  vec2 m = p.xy / ${(2 * ETENDUE).toFixed(1)} + 0.5;
  vec4 eau = all(greaterThan(m, vec2(0.0))) && all(lessThan(m, vec2(1.0))) ? texture(uEau, m) : vec4(0.0);
  float niveau = 130.0 + eau.r * 255.0 * 0.5 + ${GEOIDE.toFixed(1)} - 215.0;
  float h = p.z + dot(p.xy, p.xy) / 12742000.0;
  float estEau = smoothstep(0.35, 0.7, eau.g) * (1.0 - smoothstep(1.6, 2.6, h - niveau)) * smoothstep(0.1, 0.03, c.r - c.g) * max(smoothstep(0.62, 0.42, c.g), smoothstep(2.4, 1.4, abs(h - niveau)) * smoothstep(0.80, 0.95, n.z));
  if (estEau > 0.01) {
    float e = 0.25 + dist * 0.0012, f = 0.16 / (1.0 + dist * 0.0035);
    float a = vagues(p.xy);
    vec3 nv = normalize(vec3(-(vagues(p.xy + vec2(e, 0)) - a) / e * f, -(vagues(p.xy + vec2(0, e)) - a) / e * f, 1.0));
    float fr = 0.03 + 0.97 * pow(1.0 - max(dot(-v, nv), 0.0), 5.0);
    vec3 r = reflect(v, nv); r.z = abs(r.z);
    vec3 profond = mix(vec3(0.10, 0.20, 0.19), c, 0.45) * uOmb / 0.84;
    vec3 w = mix(profond, ciel(r) * 0.92, clamp(fr, 0.0, 0.85));
    w += mix(uLueur, vec3(1.0), 0.35) * uDisque * pow(max(dot(r, uSol), 0.0), 220.0) * 0.9;
    c = mix(c, w, estEau);
  }
  // Volume redonné par le soleil, puis grain de matière pour les surfaces proches.
  float seche = 1.0 - estEau;
  c *= mix(vec3(1.0), mix(uOmb, uLum, smoothstep(-0.25, 0.75, dot(n, uSol))), seche);
  float pres = seche * (1.0 - smoothstep(25.0, 130.0, dist));
  if (pres > 0.01) {
    vec2 q = abs(n.z) > 0.6 ? p.xy : (abs(n.x) > abs(n.y) ? p.yz : p.xz);
    c *= 1.0 + pres * 0.17 * (bruit(q * 9.0) * 0.6 + bruit(q * 27.0) * 0.4 - 0.5);
  }
  c *= mix(1.0, 0.72, uMouille * seche);
  if (uNuit > 0.01 && abs(n.z) < 0.4) { // fenêtres allumées de la ville lointaine
    vec2 w = vec2(abs(n.x) > abs(n.y) ? p.y : p.x, p.z) / vec2(3.1, 3.2), k = floor(w), f = abs(fract(w) - 0.5);
    float a = hach(k + 17.0), net = smoothstep(1800.0, 700.0, dist);
    c += uNuit * mix(vec3(0.05, 0.03, 0.014), step(a, 0.26) * step(f.x, 0.21) * step(f.y, 0.29) * mix(vec3(1.0, 0.52, 0.2), vec3(1.0, 0.82, 0.6), a * 3.8) * 0.75, net) * smoothstep(1.02, 0.94, brut.g / max(brut.r, 0.01)) * smoothstep(0.04, 0.10, brut.r) * seche;
  }
  material.diffuse = clamp(c, 0.0, 1.0);
}`,
});

// Copie réduite de la carte de l'eau, pour les reflets.
const petiteEau = document.createElement('canvas'); petiteEau.width = petiteEau.height = 2048;
async function carteEau() {
  const N = 4096, polys = await (await fetch('eau.json')).json();
  const cv = document.createElement('canvas'); cv.width = cv.height = N;
  const g = cv.getContext('2d', { willReadFrequently: true });
  g.fillStyle = '#000'; g.fillRect(0, 0, N, N);
  const t = new C.Cartesian3();
  for (const { z, r } of polys) {
    g.beginPath();
    for (const an of r) an.forEach(([lo, la], i) => {
      C.Matrix4.multiplyByPoint(ENU_INV, C.Cartesian3.fromDegrees(lo, la, 215, undefined, t), t);
      g[i ? 'lineTo' : 'moveTo']((t.x / (2 * ETENDUE) + 0.5) * N, (t.y / (2 * ETENDUE) + 0.5) * N);
    });
    // Rouge : altitude de l'eau. Vert : présence d'eau.
    g.fillStyle = `rgb(${Math.round(Math.min(255, Math.max(0, (z - 130) * 2)))},255,0)`;
    g.fill('evenodd');
  }
  petiteEau.getContext('2d').drawImage(cv, 0, 0, 2048, 2048);
  shaderVille.setUniform('uEau', new C.TextureUniform({ typedArray: new Uint8Array(g.getImageData(0, 0, N, N).data.buffer), width: N, height: N, repeat: false }));
}

export function installerRealisme(scene) {
  const rot = new C.Matrix3(), cam = new C.Cartesian3(), etat = { temps: 0, ao: true, reflets: true, actif: true };
  const ao = new C.PostProcessStage({ name: 'lyon_ao', fragmentShader: AO, textureScale: 0.5, uniforms: { uAO: () => (etat.ao ? 1 : 0) } });
  const u3 = Object.fromEntries(V3.map((n) => [n, () => amb[n]]));
  const reflet = new C.PostProcessStage({ name: 'lyon_reflet', fragmentShader: REFLET, textureScale: 0.5, uniforms: { ...u3, uRot: () => rot, uCam: () => cam, uTemps: () => etat.temps, uActif: () => (etat.reflets ? 1 : 0), uMouille: () => nb.uMouille, uPluie: () => nb.uPluie, uCarteEau: petiteEau, uHalo: () => nb.uHalo } });
  const halo = new C.PostProcessStage({ name: 'lyon_halo', fragmentShader: HALO, textureScale: 0.25, sampleMode: C.PostProcessStageSampleMode.LINEAR, uniforms: { uNuit: () => nb.uNuit } });
  const final = new C.PostProcessStage({
    name: 'lyon_final', fragmentShader: FINAL,
    uniforms: { aoTexture: 'lyon_ao', refletTexture: 'lyon_reflet', haloTexture: 'lyon_halo', uRot: () => rot, uCam: () => cam, uTemps: () => etat.temps, uAO: () => (etat.ao ? 1 : 0),
      ...Object.fromEntries(Object.keys(amb).map((n) => [n, () => amb[n]])), ...Object.fromEntries(Object.keys(nb).map((n) => [n, () => nb[n]])) },
  });
  const chaine = scene.postProcessStages.add(new C.PostProcessStageComposite({ name: 'lyon', stages: [ao, reflet, halo, final], inputPreviousStageTexture: false }));
  carteEau().catch((e) => console.warn("Carte de l'eau indisponible", e));
  adoucirOmbres(); // avant la création des modèles, qui figent leur programme d'ombre
  const nouv = creerBatiments(scene, ENU, { commun: COMMUN + LAMPES + GLSL_LUMIERE, shaderVille, uniformes: () => ({ ...uniformesLumiere(),
    uRot: { type: C.UniformType.MAT3, value: C.Matrix3.IDENTITY.clone() }, uCam: { type: C.UniformType.VEC3, value: new C.Cartesian3() },
    ...Object.fromEntries(V3.map((n) => [n, { type: C.UniformType.VEC3, value: amb[n].clone() }])), uHalo: { type: C.UniformType.FLOAT, value: 1 },
    uNuit: { type: C.UniformType.FLOAT, value: 0 }, uMouille: { type: C.UniformType.FLOAT, value: 0 }, uZoneL: { type: C.UniformType.VEC4, value: new C.Cartesian4(0, 0, 1, 1) },
    uCarteL: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) },
  }) });
  const a = new C.Matrix3(), b = new C.Matrix3();
  // Ombres portées par les bâtiments redessinés ; le reste de la ville garde celles des photos.
  scene.light = new C.DirectionalLight({ direction: new C.Cartesian3(0, 0, -1) });
  Object.assign(scene.shadowMap, { maximumDistance: 320, size: 2048, softShadows: true, darkness: 0.45, fadingEnabled: true });
  // Marges contre les rayures d'auto-ombrage (réglage interne à CesiumJS 1.148, version figée).
  if (scene.shadowMap._primitiveBias) Object.assign(scene.shadowMap._primitiveBias, { normalOffsetScale: 2.5, depthBias: 0.0004, polygonOffsetFactor: 2.5, polygonOffsetUnits: 8 });
  const reglage = {
    get ombres() { return scene.shadowMap.enabled; },
    set ombres(x) { scene.shadowMap.enabled = x; },
    batiments: nouv, enuInverse: ENU_INV, camera: () => cam,
    // Vrai si ce point est dans la zone refaite, où l'on peut descendre dans les rues.
    decorIci: (lon, lat) => { if (!nouv.pret || !nouv.actif || !nouv.couvert) return false; const p = C.Matrix4.multiplyByPoint(ENU_INV, C.Cartesian3.fromRadians(lon, lat, 215), new C.Cartesian3()); return nouv.couvert(p.x - 3, p.y - 3, p.x + 3, p.y + 3); },
    presDuDecor: (lon, lat) => { const p = C.Matrix4.multiplyByPoint(ENU_INV, C.Cartesian3.fromRadians(lon, lat, 215), new C.Cartesian3()); return p.x > -2600 && p.x < 1300 && p.y > -4400 && p.y < 1500; },
    get actif() { return etat.actif; },
    set actif(x) { etat.actif = x; chaine.enabled = x; scene.skyAtmosphere.show = !x; shaderVille.setUniform('uReel', x ? 1 : 0); },
    get reflets() { return etat.reflets; },
    set reflets(x) { etat.reflets = x; },
    get ao() { return etat.ao; },
    set ao(x) { etat.ao = x; },
    ambiance(a) {
      const p = (n, v) => C.Cartesian3.fromArray(v, 0, amb[n]);
      p('uSol', a.soleil); p('uHor', a.horizon); p('uHorOpp', a.horizonOppose); p('uMil', a.milieu); p('uZen', a.zenith);
      p('uLueur', a.lueur); p('uLum', a.lumiere); p('uOmb', a.ombre); p('uGain', a.gain); p('uNuC', a.nuageClair); p('uNuS', a.nuageSombre);
      Object.assign(nb, { uHalo: a.halo, uDisque: a.disque, uSat: a.saturation, uDeb: a.debouche, uCouv: a.couverture, uOmbNu: a.ombreNuages, uVoile: a.voile, uNappe: a.nappe, uNuit: a.nuit, uMouille: a.mouille, uPluie: a.pluie });
      for (const x of [shaderVille, ...nouv.shaders]) { x.setUniform('uNuit', a.nuit); x.setUniform('uMouille', a.mouille); }
      for (const n of V3) { shaderVille.setUniform(n, amb[n]); for (const x of nouv.shaders) x.setUniform(n, amb[n]); }
      for (const x of nouv.shaders) x.setUniform('uHalo', a.halo);
      C.Matrix4.multiplyByPointAsVector(ENU, amb.uSol, scene.light.direction); C.Cartesian3.negate(scene.light.direction, scene.light.direction);
      // Ce qui reste de lumière à l'ombre suit l'ambiance : ombres légères à midi, profondes au couchant, absentes sans soleil.
      const clarte = (c) => 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
      scene.shadowMap.darkness = 0.95 + (Math.min(0.95, 0.90 * clarte(a.ombre) / clarte(a.lumiere)) - 0.95) * Math.min(1, a.disque);
      shaderVille.setUniform('uHalo', nb.uHalo); shaderVille.setUniform('uDisque', nb.uDisque);
    },
    maj(temps) { // après le placement de la caméra
      etat.temps = temps % 3600;
      C.Matrix4.getMatrix3(ENU_INV, a);
      C.Matrix4.getMatrix3(scene.camera.inverseViewMatrix, b);
      C.Matrix3.multiply(a, b, rot);
      C.Matrix4.multiplyByPoint(ENU_INV, scene.camera.positionWC, cam);
      shaderVille.setUniform('uRot', rot); shaderVille.setUniform('uCam', cam); shaderVille.setUniform('uTemps', etat.temps);
      for (const x of nouv.shaders) { x.setUniform('uRot', rot); x.setUniform('uCam', cam); }
      nouv.arbres.maj(cam, etat.temps);
    },
  };
  reglage.actif = true;
  reglage.ombres = true;
  return reglage;
}
