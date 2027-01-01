// Arbres de l'inventaire de la Métropole, et sol de secours là où l'ancien maillage est découpé.
import { lireModele } from './leger.js';
import { uniformesMatieres, GLSL_MATIERES } from './matieres.js';
const C = window.Cesium;
const PRES = 150; // mètres : au-delà, version allégée

// Quartiers au sol refait : cadre en mètres (ouest, sud, est, nord) et sens de pose des dalles.
export const QUARTIERS = [{ s: '', z: [-494.5, -679.5, 39.5, -245.5], f: [-495, -680, 535, 435], axe: [0, 0] }, { s: '_republique', z: [-44.5, -245, 149.5, 399.5], f: [-45, -245, 195, 645], axe: [0.0397, 0.9992], cables: true }];
export function creerArbres(scene, enu, { commun, uniformes, portee, reglerSol }) {
  const uni = () => ({ ...uniformes(), uTemps: { type: C.UniformType.FLOAT, value: 0 }, uLoin: { type: C.UniformType.FLOAT, value: 0 } });
  const shaderArbre = (loin) => new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: { ...uni(), uLoin: { type: C.UniformType.FLOAT, value: loin } },
    vertexShaderText: `
void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) {
  vec3 p = vsOutput.positionMC;
  float a = clamp((p.z - 5.0) / 12.0, 0.0, 1.0), t = uTemps;
  vsOutput.positionMC.xy += a * (0.10 * vec2(sin(t * 1.1 + p.x * 0.11 + p.y * 0.07), cos(t * 0.9 + p.y * 0.12)) + 0.035 * vec2(sin(t * 3.7 + p.z * 1.9 + p.x), cos(t * 4.3 + p.y * 1.7)));
}`,
    fragmentShaderText: commun + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe, v = normalize(uRot * pe);
  float dist = length(pe), h = hach(gl_FragCoord.xy);
  bool vue = czm_projection[3][3] < 0.5; // faux pendant le calcul des ombres
  if (vue && dist > limite(p.xy, h)) discard;
  if (vue && (uLoin > 0.5 ? dist < ${PRES}.0 - 50.0 * h : dist >= ${PRES}.0 - 50.0 * h)) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC), c = material.diffuse;
  // Rameau vu par la tranche : effacé, il ne montrerait que des traits étirés.
  vec3 plan = cross(dFdx(pe), dFdy(pe)); float face = abs(dot(plan, pe)) / max(length(plan) * dist, 1e-9);
  if (vue && c.g > c.r * 1.02 && face < 0.16 + 0.20 * h) discard;
  // Teinte propre à chaque arbre, puis lumière qui traverse le feuillage.
  float t = bruit(p.xy / 11.0), dn = dot(n, uSol);
  c *= mix(vec3(1.02, 1.08, 0.94), vec3(1.42, 1.34, 1.18), t);
  float travers = pow(max(dot(v, uSol), 0.0), 3.0) * 0.55 + 0.16 * max(uSol.z, 0.0);
  float bois = step(c.g, c.r * 1.02); // écorce : pas de lumière au travers
  travers *= 1.0 - bois; vec3 lum = mix(uOmb * 0.86, uLum * 1.42, smoothstep(-0.40, 0.80, dn)); lum *= mix(1.0, 0.85, bois);
  c = mix(c, vec3(dot(c, vec3(0.33))), 0.18) * mix(1.0, 0.8, uMouille);
  material.diffuse = clamp(c * (lum + travers * uLum * vec3(0.95, 1.05, 0.45) + 0.9 * lampes(p, vec3(0.0, 0.0, 1.0))), 0.0, 1.0);
}`,
  });
  // Places : même sol, posé 2 cm plus haut, avec sa photo fine et limité à son cadre.
  const shaderSol = creerSol(null), shadersPlace = QUARTIERS.map(creerSol);
  function creerSol(place) { return new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: { ...uni(), ...uniformesMatieres(['gravier']), ...(place ? {} : uniformesMatieres(['route', 'pave'], ['d'])), ...(place ? { uZoneF: { type: C.UniformType.VEC4, value: new C.Cartesian4(...place.f) }, uFin: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) } } : {}), uZone: { type: C.UniformType.VEC4, value: new C.Cartesian4(0, 0, 1, 1) }, uMasque: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) } },
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= ' + (place ? '0.12' : '0.14') + '; }',
    fragmentShaderText: commun + GLSL_MATIERES + `
float trait(float x, float demi, float px) { return clamp((demi - abs(x)) / px + 0.5, 0.0, 1.0); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe;
  float dist = length(pe);
  if (dist > limite(p.xy, hach(gl_FragCoord.xy))) discard;
  vec2 k = (p.xy - uZone.xy) / uZone.zw;
  if (any(lessThan(k, vec2(0.0))) || any(greaterThan(k, vec2(1.0)))) discard;
  ${place ? 'vec2 cu = fsInput.attributes.texCoord_0; if (any(lessThan(cu, vec2(0.0))) || any(greaterThan(cu, vec2(1.0))) || ' + `p.x < ${place.z[0].toFixed(2)} || p.x > ${place.z[2].toFixed(2)} || p.y < ${place.z[1].toFixed(2)} || p.y > ${place.z[3].toFixed(2)}) discard;` : QUARTIERS.map((q) => `if (p.x > ${(q.z[0] + 0.1).toFixed(2)} && p.x < ${(q.z[2] - 0.1).toFixed(2)} && p.y > ${(q.z[1] + 0.1).toFixed(2)} && p.y < ${(q.z[3] - 0.1).toFixed(2)}) discard;`).join(' ') + ' // sol en relief'}
  // Un peu plus large que la découpe : en vue rasante, on voit sous les anciens volumes.
  pente(p.xy);
  ${place ? 'float large = 1.0;' : 'float large = texture(uMasque, k).r;'}
  if (large < 0.2) for (int i = 0; i < 8; i++) { float a = float(i) * 0.7854; large = max(large, texture(uMasque, k + vec2(cos(a), sin(a)) * (mod(float(i), 2.0) < 0.5 ? 1.1 : 2.2) / uZone.zw).r); }
  if (large < 0.2) discard;
  vec3 c = material.diffuse, reel = c;
  // Grain de près : gravillons du bitume, sable des places, joints et reprises.
  float pres = 1.0 - smoothstep(12.0, 90.0, dist), hau = max(c.r, max(c.g, c.b)), gris = 1.0 - smoothstep(0.26, 0.42, (hau - min(c.r, min(c.g, c.b))) / max(hau, 0.01));
  c *= 1.0 + pres * mix(0.22, 0.40, gris) * (bruit(p.xy * 31.0) * 0.55 + bruit(p.xy * 11.0) * 0.45 - 0.5);
  ${place ? `vec3 fine = texture(uFin, (p.xy - uZoneF.xy) / uZoneF.zw).rgb; float classe = fine.g; c *= vec3(0.70, 0.685, 0.675);` : 'c = mix(c * vec3(0.60, 0.572, 0.565), vec3(dot(c, vec3(0.33))) * vec3(0.40, 0.41, 0.43), gris);'} // sable et terre battue : moins délavés
  c *= 0.90 + 0.20 * bruit(p.xy * 0.45) * 0.6 + 0.08 * bruit(p.xy * 2.2);
  float fis = abs(bruit(p.xy * 0.55 + bruit(p.xy * 2.3) * 0.5) - 0.5); c *= 1.0 - gris * pres * 0.10 * smoothstep(0.010, 0.0, fis);
  // Sol en photo : gravier de la place ou enrobé clair, selon la teinte
  vec3 relief = vec3(0.0, 0.0, 0.6); bool enPhoto = ${place ? 'classe > 0.70' : 'texture(uMasque, k).g * 255.0 < 15.0'};
  if (enPhoto) { float gg = gris * ${place ? '0.75' : '1.0'}; vec3 grain = vec3(1.0); if (gg < 0.99) { relief = matN(u_gravier_n, p.xy, 1.6); grain = mix(matD(u_gravier_d, p.xy, 1.6), vec3(1.0), 0.12); } grain = mix(grain, vec3(1.0), gg); c *= grain; }
  float bord = ${place ? 'fine.r * 255.0' : 'texture(uMasque, k).g * 255.0'};
  if (${place ? '!(classe > 0.76)' : 'bord > 9.0'}) { // rue redessinée : distance signée à la bordure, positive sur la chaussée
    float d = (bord - 128.0) / ${place ? '40.0' : '16.0'}, px = max(fwidth(p.x) + fwidth(p.y), 0.004) * 0.6, fin = 1.0 - smoothstep(8.0, 60.0, dist);
    float t = bruit(p.xy * 0.13) * 0.6 + bruit(p.xy * 0.7 + 3.0) * 0.4, g1 = bruit(p.xy * 46.0), g2 = bruit(p.xy * 19.0);
    // Vraies rues : la photo aérienne porte reprises, taches et usure. Seul le grain, plus fin que ses 10 cm, est ajouté.
    ${place ? 'vec3 bit = reel, tro = mix(reel, vec3(dot(reel, vec3(0.333))) * vec3(1.05, 1.0, 0.93), 0.55), dal = tro;' : 'vec3 bit = vec3(0.110, 0.105, 0.100) * (d > -0.3 ? matD(u_route_d, p.xy, 102.4) : vec3(1.0)), tro = vec3(0.205, 0.188, 0.174) * (d < 0.3 ? matD(u_pave_d, p.xy, 102.4) : vec3(1.0)), dal = tro * 1.12;'}
    float f1 = clamp(1.3 - px * 5.0, 0.0, 1.0), f2 = clamp(1.3 - px * 12.0, 0.0, 1.0), f3 = clamp(1.3 - px * 28.0, 0.0, 1.0);
    float gr1 = bruit(p.xy * 5.3) - 0.5, gr2 = bruit(p.xy * 14.0 + 7.0) - 0.5, gr3 = bruit(p.xy * 37.0) - 0.5, gr4 = hach(floor(p.xy * 70.0)) - 0.5, grs = 0.16 * f1 * gr1 + 0.26 * f1 * gr2 + 0.42 * f2 * gr3 + 0.34 * f3 * gr4;
    vec2 penteDalle = vec2(0.0); bit *= 1.0 + grs; tro *= 1.0 + 0.62 * grs; dal *= 1.0 + 0.5 * grs;
    ${place?.axe[1] ? `{ // Dalles de granit à joints décalés, posées dans le sens de la rue : trop fines pour la photo
      vec2 ax = vec2(${place.axe[0].toFixed(4)}, ${place.axe[1].toFixed(4)}), q = vec2(dot(p.xy, vec2(ax.y, -ax.x)), dot(p.xy, ax)) / vec2(0.40, 0.80); q.y += 0.5 * mod(floor(q.x), 2.0); vec2 id = floor(q), jd = (0.5 - abs(fract(q) - 0.5)) * vec2(0.40, 0.80);
      float jt = clamp((0.006 - min(jd.x, jd.y)) / max(px, 0.003) + 0.5, 0.0, 1.0) * clamp(1.25 - px * 14.0, 0.0, 1.0), loinD = clamp(1.2 - px * 4.0, 0.0, 1.0); dal *= (1.0 + (0.20 * hach(id) - 0.10) * loinD) * mix(vec3(1.0), vec3(1.03, 1.0, 0.95), hach(id + 7.0) * loinD) * (1.0 - 0.45 * jt);
      // Chaque dalle est posée un peu de travers, ses arêtes sont chanfreinées
      vec2 cot = step(0.5, fract(q)) * 2.0 - 1.0, bis = cot * smoothstep(0.020, 0.004, jd) * 0.55 + (vec2(hach(id + 13.0), hach(id + 29.0)) - 0.5) * 0.10; penteDalle = (vec2(ax.y, -ax.x) * bis.x + ax * bis.y) * clamp(1.25 - px * 14.0, 0.0, 1.0) * (1.0 - smoothstep(25.0, 60.0, dist)); }` : ''}
    // Poussière claire au caniveau, comme sur la photo
    bit = mix(bit, vec3(0.150, 0.138, 0.120), 0.30 * exp(-max(d, 0.0) * 2.4) * (0.4 + bruit(p.xy * 1.4)));
    vec3 s = ${place ? 'mix(dal, tro, smoothstep(0.12, 0.32, classe))' : 'mix(tro, dal, smoothstep(40.0, 26.0, bord))'};
    // Bordure de granit de 20 cm, son arête éclairée, son ombre et le caniveau.
    vec3 gra = vec3(0.34, 0.335, 0.325) * (0.72 + 0.35 * bruit(p.xy * 9.0)) ;
    relief = vec3(0.0, 0.0, 0.56);
    if (dist < 75.0) { // relief réel : granulats du bitume sur la chaussée, plus fin sur les trottoirs, et légères déformations
      float pr = 1.0 - smoothstep(30.0, 75.0, dist), ch = step(0.0, d); vec3 gn = matN(u_gravier_n, p.xy * mix(1.9, 2.6, 1.0 - ch), 1.0); float e = 0.12, b0 = bruit(p.xy * 1.1 + 4.0);
      relief.xy = pr * (gn.xy * mix(0.34, 0.62, ch) - vec2(bruit((p.xy + vec2(e, 0.0)) * 1.1 + 4.0) - b0, bruit((p.xy + vec2(0.0, e)) * 1.1 + 4.0) - b0) / e * 0.045); relief.z = mix(0.56, 0.18 + 0.68 * gn.z, pr * mix(0.35, 0.7, ch));
    }
    if (d < 0.0) relief.xy += penteDalle;
    ${place ? '' : 's = mix(s, gra, trait(d + 0.11, 0.11, px));'} s = mix(s, bit, clamp(d / px + 0.5, 0.0, 1.0));
    ${place ? '' : 's *= 1.0 - 0.55 * trait(d - 0.045, 0.045, px); s = mix(s, s * 1.35 + 0.012, trait(d - 0.24, 0.13, px) * 0.6);'}
    ${place ? `// Peinture usée relevée sur la photo, puis liseré de pierre entre trottoir et sable
    float peint = smoothstep(0.38, 0.62, fine.b) * step(0.05, d) * smoothstep(0.16, 0.42, bruit(p.xy * 3.1) * 0.5 + bruit(p.xy * 21.0) * 0.5 + 0.12); s = mix(s, vec3(0.52, 0.52, 0.50) * (0.8 + 0.25 * t), peint);
    float place_ = smoothstep(0.70, 0.74, classe), lis = smoothstep(0.655, 0.665, classe) * (1.0 - smoothstep(0.715, 0.725, classe)); s = mix(s, c, place_); s = mix(s, gra * 0.95, lis); c = s;` : 'c = mix(c, s, smoothstep(9.0, 15.0, bord));'}
  }
  ${place ? `// Feuilles mortes de platane, surtout au pied des bordures et sur le sable ; gravillons échappés de la place
  if (dist < 55.0) { float fp = 1.0 - smoothstep(25.0, 55.0, dist), dd = (fine.r * 255.0 - 128.0) / 40.0, dens = 0.05 + 0.30 * exp(-abs(dd - 0.15) * 2.2) + 0.10 * smoothstep(0.70, 0.74, classe) * smoothstep(0.45, 0.8, bruit(p.xy * 0.13 + 70.0));
    for (int i = 0; i < 2; i++) { float pasF = i == 0 ? 0.55 : 0.83; vec2 cf = floor(p.xy / pasF + float(i) * 17.3), of = p.xy / pasF + float(i) * 17.3 - cf - 0.5 - 0.6 * (vec2(hach(cf + 4.0), hach(cf + 9.0)) - 0.5); float an = 6.283 * hach(cf + 21.0); of = mat2(cos(an), sin(an), -sin(an), cos(an)) * of * pasF;
      float ang = atan(of.y, of.x), rf = 0.055 * (0.62 + 0.38 * abs(cos(ang * 2.5))) * (0.7 + 0.6 * hach(cf + 33.0)), da = clamp((rf - length(of)) / 0.012 + 0.5, 0.0, 1.0) * step(hach(cf + 51.0), dens) * fp; c = mix(c, mix(vec3(0.20, 0.115, 0.045), vec3(0.33, 0.24, 0.085), hach(cf + 61.0)) * (0.75 + 0.5 * hach(floor(of * 160.0))), da * 0.92); }
    vec2 cg = floor(p.xy / 0.11), og = p.xy / 0.11 - cg - 0.5 - 0.6 * (vec2(hach(cg + 2.0), hach(cg + 6.0)) - 0.5); float gv = step(hach(cg + 40.0), 0.035 + 0.16 * exp(-abs(classe - 0.70) * 9.0)) * clamp((0.16 - length(og)) * 9.0, 0.0, 1.0) * (1.0 - smoothstep(8.0, 22.0, dist)); c = mix(c, vec3(0.34, 0.29, 0.23) * (0.6 + 0.7 * hach(cg + 80.0)), gv * 0.8); }` : ''}
  // Le relief de la matière accroche le soleil ; ses creux restent sombres
  vec3 lustre = vec3(0.0);
  { float at = 1.0 - smoothstep(45.0, 220.0, dist); vec3 nr = normalize(vec3(relief.xy * 0.9, 1.0));
    // Soleil bas : le sol minéral luit dans sa direction, grain par grain
    vec3 vr = normalize(uRot * pe), no = normalize(vec3(relief.xy * 0.35 * at, 1.0)); lustre = uLum * uHalo * (1.0 - uMouille) * 0.11 * pow(max(dot(reflect(vr, no), uSol), 0.0), 14.0) * (1.0 - 0.8 * max(dot(-vr, no), 0.0)); c *= mix(1.0, clamp(dot(nr, uSol) / max(uSol.z, 0.22), 0.35, 1.75), contraste() * at) * mix(1.0, 0.72 + 0.50 * relief.z, at); }
  // Même lumière que le reste du sol, assombrie sous le feuillage.
  vec2 kn = (floor(k * vec2(textureSize(uMasque, 0))) + 0.5) / vec2(textureSize(uMasque, 0)); float mq = ${!!place} || bord > 9.0 ? 0.0 : texture(uMasque, kn).r, sous = smoothstep(0.42, 0.54, mq) * (1.0 - smoothstep(0.6, 0.8, mq)), objet = smoothstep(0.24, 0.34, mq) * (1.0 - smoothstep(0.40, 0.46, mq));
  c = mix(c, vec3(0.115, 0.113, 0.112) * (0.9 + 0.2 * bruit(p.xy * 1.3)), objet * 0.85); // bitume sous les véhicules
  vec3 O = ambiant(p, vec3(0.0, 0.0, 1.0)); material.diffuse = c * mix(O, O + uLum - uOmb, smoothstep(-0.25, 0.75, uSol.z)) * mix(1.0, 0.92, sous) + lustre + c * lampes(p, vec3(0.0, 0.0, 1.0));
  material.diffuse *= mix(1.0, 0.52, uMouille);
}`,
  }); }
  // Peinture routière usée. Couleur : usure, longueur, largeur ; facade : u, v (avant, gauche) et genre de pochoir.
  const creerMarquage = (place) => new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT, uniforms: { ...uni(), ...(place ? { uPochoir: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ url: new URL('matieres/pochoirs.png', location.href).href, repeat: false, minificationFilter: C.TextureMinificationFilter.LINEAR_MIPMAP_LINEAR, maximumAnisotropy: 8 }) } } : {}) },
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= 0.12; }',
    fragmentShaderText: commun + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe; float dist = length(pe);
  if (dist > 420.0 - 120.0 * hach(gl_FragCoord.xy)) discard;
  vec3 r = fsInput.attributes.color_0.rgb; float g = 0.0;
  ${place ? `vec4 f = fsInput.attributes.facade; g = floor(f.z + 0.5);
  if (g > 0.5 && g < 4.5) { vec2 q = vec2((g - f.y) / 4.0, f.x); float loinP = max(fwidth(p.x), fwidth(p.y)); if (textureGrad(uPochoir, q, dFdx(q), dFdy(q)).r < 0.5 - (g > 1.5 && g < 2.5 ? min(0.16, loinP * 1.6) : 0.0)) discard; }` : ''}
  // Usure : grandes plages passées, puis éclats où le bitume ressort
  float px = max(fwidth(p.x) + fwidth(p.y), 0.004) * 0.6, u = bruit(p.xy * 1.7 + 5.0) * 0.35 + bruit(p.xy * 6.3) * 0.30 + bruit(p.xy * 23.0) * 0.35 * clamp(1.3 - px * 8.0, 0.0, 1.0) + 0.175 * clamp(px * 8.0 - 0.3, 0.0, 1.0);
  float reste = smoothstep(r.x * 0.62 - 0.10, r.x * 0.62 + 0.10, u) * mix(0.92, 0.62, r.x); if (reste < 0.10) discard;
  vec3 pein = g > 4.5 ? vec3(0.42, 0.33, 0.11) : vec3(0.44, 0.425, 0.395); pein *= 0.86 + 0.24 * bruit(p.xy * 0.9) + 0.10 * (bruit(p.xy * 31.0) - 0.5);
  vec3 c = mix(vec3(0.110, 0.105, 0.100) * (0.85 + 0.3 * bruit(p.xy * 29.0)), pein, reste);
  vec3 O = ambiant(p, vec3(0.0, 0.0, 1.0)); material.diffuse = (c * mix(O, O + uLum - uOmb, smoothstep(-0.25, 0.75, uSol.z)) + c * lampes(p, vec3(0.0, 0.0, 1.0))) * mix(1.0, 0.62, uMouille);
}`,
  });
  const shaderMarquage = creerMarquage(false), shaderPochoir = creerMarquage(true);
  // Bordures de granit : pierres d'un mètre, joints et arête usée.
  const shaderBordure = new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT, uniforms: uni(),
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= 0.12; }',
    fragmentShaderText: commun + GLSL_MATIERES + `
float ligne(float x, float demi, float px) { return clamp((demi - abs(x)) / px + 0.5, 0.0, 1.0); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe; float dist = length(pe); if (dist > 700.0) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC); vec4 f = fsInput.attributes.facade; vec2 px = max(fwidth(f.xy), vec2(0.002)); pente(p.xy);
  vec3 c; float g = f.z, at = clamp(1.2 - px.x * 9.0, 0.0, 1.0);
  // Directions du pavage dans la rue, pour donner du volume aux pavés et décaler leurs joints selon le regard
  vec3 dx = dFdx(p), dy = dFdy(p), r1 = cross(dy, n), r2 = cross(n, dx); float det = dot(dx, r1); det = abs(det) < 1e-9 ? 1e-9 : det;
  vec3 gx = (r1 * dFdx(f.x) + r2 * dFdy(f.x)) / det, gy = (r1 * dFdx(f.y) + r2 * dFdy(f.y)) / det, v = normalize(uRot * pe); vec2 vt = clamp(vec2(dot(v, gx), dot(v, gy)) / max(-dot(v, n), 0.22), -4.0, 4.0);
  if (g < 1.5) { // granit : pierres d'un mètre, chacune à sa teinte, mouchetées, joints creux
    float s = f.x, k = floor(s), j = fract(s) - 0.5; c = vec3(0.305, 0.298, 0.288) * (0.86 + 0.28 * hach(vec2(k, 3.0))) * mix(vec3(1.0), vec3(1.05, 0.99, 0.94), hach(vec2(k, 9.0)));
    c *= (0.90 + 0.22 * bruit(vec2(s * 60.0, (f.y + p.z) * 60.0)) * at); c *= 1.0 - 0.62 * ligne(abs(j) - 0.5, 0.005, px.x); c *= 0.86 + 0.18 * bruit(vec2(s * 1.7, 4.0));
    if (g < 0.5) c *= mix(0.42, 0.92, smoothstep(0.1, 0.9, f.y)); else c *= mix(1.0, 0.78, ligne(f.y - 0.30, 0.012, px.y));
  } else if (g < 2.5) { // caniveau : deux rangs de pavés
    float r = floor(f.y / 0.15), s = f.x / 0.21 + 0.5 * mod(r, 2.0) + 0.3 * hach(vec2(r, 2.0)); vec2 q = vec2(fract(s) - 0.5, fract(f.y / 0.15) - 0.5); { vec2 creux = smoothstep(0.30, 0.50, abs(q)); q = clamp(q + vt * 0.016 * max(creux.x, creux.y) / vec2(0.21, 0.15) * at, -0.5, 0.5); vec2 pt = q * abs(q) * 4.0 * 0.55 + (vec2(hach(vec2(floor(s), r + 2.0)), hach(vec2(floor(s), r + 8.0))) - 0.5) * 0.22; n = normalize(n + (gx * pt.x + gy * pt.y) * at); } c = vec3(0.190, 0.186, 0.180) * (0.70 + 0.55 * hach(vec2(floor(s), r + 5.0)) * at + 0.27 * (1.0 - at));
    float jo = max(ligne(abs(q.x) - 0.5, 0.045, px.x / 0.21), ligne(abs(q.y) - 0.5, 0.06, px.y / 0.15)); c = mix(c, vec3(0.055, 0.052, 0.047), jo * at); c *= 0.88 + 0.24 * bruit(p.xy * 34.0);
  } else { // bande podotactile : dalles claires à plots
    vec2 q = fract(f.xy / 0.075) - 0.5, d6 = fract(f.xy / 0.6) - 0.5; float pl = smoothstep(0.30, 0.22, length(q)) * at; c = material.diffuse * (0.80 + 0.24 * pl) * (1.0 + 0.35 * at * smoothstep(0.34, 0.24, length(q)) * dot(q, uSol.xy) * 2.0) * (0.88 + 0.16 * bruit(p.xy * 2.0)); c *= 1.0 - 0.35 * max(ligne(abs(d6.x) - 0.5, 0.006, px.x), ligne(abs(d6.y) - 0.5, 0.006, px.y));
  }
  vec3 O = ambiant(p, n); material.diffuse = (c * mix(O * 0.92, O + uLum - uOmb, smoothstep(-0.1, 0.7, dot(n, uSol))) + c * lampes(p, n)) * mix(1.0, 0.6, uMouille);
}`,
  });
  async function carteFine(q, i) {
    const im = await createImageBitmap(await (await fetch(`batiments/place_fin${q.s}.png`)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
    shadersPlace[i].setUniform('uFin', new C.TextureUniform({ typedArray: new Uint8Array(g.getImageData(0, 0, im.width, im.height).data.buffer), width: im.width, height: im.height, repeat: false }));
  }
  // Lampadaires et mobilier : métal et vitres reflètent le ciel. texCoord.x = brillance.
  // Au-delà de 1, la brillance code une lampe de feu : 2 rouge, 3 orange, 4 vert, 5 et 6 piétons ; +10 pour les rues croisées.
  const shaderObjet = (loin, fixe = false) => new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: uni(),
    fragmentShaderText: commun + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe, v = normalize(uRot * pe);
  float dist = length(pe), h = hach(gl_FragCoord.xy);
  if (czm_projection[3][3] < 0.5 && (${fixe ? 'dist > 800.0 - 100.0 * h' : loin ? `dist > limite(p.xy, h) || dist < ${PRES}.0 - 50.0 * h` : `dist >= ${PRES}.0 - 50.0 * h`})) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC), c = material.diffuse; if (dot(n, v) > 0.0) n = -n;
  float b = fsInput.attributes.texCoord_0.x, dn = dot(n, uSol); vec3 feu = vec3(0.0);
  if (b > 1.5) { // cycle de 44 s : vert 17 s, orange 3 s, rouge 24 s ; les piétons passent pendant le rouge
    float code = floor(b + 0.5), cote = step(9.5, code); code -= 10.0 * cote; float t = mod(uTemps + 22.0 * cote, 44.0); b = 0.3;
    bool on = code < 2.5 ? t > 20.0 : code < 3.5 ? t > 17.0 && t < 20.0 : code < 4.5 ? t < 17.0 : code < 5.5 ? t < 23.0 || t > 36.0 : t >= 23.0 && t <= 36.0;
    vec3 teinte = code < 2.5 || (code > 4.5 && code < 5.5) ? vec3(1.0, 0.02, 0.01) : code < 3.5 ? vec3(1.0, 0.36, 0.0) : vec3(0.0, 0.85, 0.32); if (on) { feu = teinte * 0.80; c = vec3(0.0); }
  }
  vec3 O = ambiant(p, n), lum = mix(O * 0.72, (O + uLum - uOmb) * 1.12, smoothstep(-0.05, 0.75, dn)) * mix(0.62, 1.0, smoothstep(-0.8, 0.3, n.z));
  vec3 r = reflect(v, n), cr = r.z > 0.0 ? pow(ciel(r), vec3(2.2)) : vec3(0.10, 0.095, 0.09);
  cr = mix(vec3(0.13, 0.12, 0.11) * uLum, cr, smoothstep(0.0, 0.30, r.z)); // au ras de l'horizon : les façades
  float fr = b * (0.05 + 0.95 * pow(1.0 - max(dot(-v, n), 0.0), 5.0)) + 0.05 * b;
  bool lampe = abs(c.r - 0.62) < 0.015 && abs(c.b - 0.52) < 0.015;
  c = c * (lum + lampes(p, vec3(0.0, 0.0, 1.0))) + (lampe ? uNuit * vec3(1.0, 0.86, 0.62) * 2.0 : vec3(0.0)) + cr * fr + uLueur * uHalo * b * 0.7 * pow(max(dot(r, uSol), 0.0), 160.0);
  material.diffuse = clamp(c + feu, 0.0, 1.0);
}`,
  });
  const objFixe = shaderObjet(false, true), objPres = shaderObjet(false), objLoin = shaderObjet(true);
  const pres = shaderArbre(0), loin = shaderArbre(1), etat = { visible: false, cases: [], fixes: [], loin: [] };
  const charger = async (url, customShader, shadows = C.ShadowMode.DISABLED) => C.Model.fromGltfAsync({ ...(url.endsWith('.z') ? { gltf: await lireModele(url), basePath: url } : { url }), modelMatrix: enu, upAxis: C.Axis.Z, forwardAxis: C.Axis.X, customShader, enablePick: false, shadows, show: false })
    .then((m) => { m.environmentMapManager.enabled = false; scene.primitives.add(m); return m; }); // sans carte d'environnement : inutile ici, et très coûteuse
  const pret = Promise.all([charger('batiments/sol.glb.z', shaderSol, C.ShadowMode.RECEIVE_ONLY), charger('batiments/marquages.glb.z', shaderMarquage, C.ShadowMode.RECEIVE_ONLY), Promise.all(QUARTIERS.flatMap(({ s, cables }, i) => [...(cables ? [charger(`batiments/cables${s}.glb`, objFixe)] : []), charger(`batiments/places${s}.glb.z`, shadersPlace[i], C.ShadowMode.RECEIVE_ONLY), charger(`batiments/mobilier${s}.glb`, objFixe, C.ShadowMode.ENABLED), charger(`batiments/bordures${s}.glb.z`, shaderBordure, C.ShadowMode.RECEIVE_ONLY), charger(`batiments/marques_place${s}.glb`, shaderPochoir, C.ShadowMode.RECEIVE_ONLY)])), Promise.all(QUARTIERS.map(carteFine)), ...['arbres', 'objets'].map((n) => fetch(`batiments/${n}.json`).then((r) => r.json()))]).then(async ([s, ma, qu, , ja, jo]) => {
    etat.fixes = [s, ma, ...qu];
    const T = ja.loin.taille; etat.loin = await Promise.all(ja.loin.cases.map(async ([x, y]) => ({ x0: x * T, y0: y * T, x1: (x + 1) * T, y1: (y + 1) * T, m: await charger(`batiments/arbres/loin_${x}_${y}.glb`, loin) })));
    const cases = (j, nom, shader) => j.cases.map(([x, y]) => ({ x: (x + 0.5) * j.taille, y: (y + 0.5) * j.taille, url: `batiments/${nom}/${x}_${y}.glb`, shader, m: null, demande: false }));
    etat.cases = [...cases(ja, 'arbres', pres), ...cases(jo, 'objets', objPres)];
  });
  return {
    pret, shaders: [pres, loin, shaderSol, ...shadersPlace, shaderMarquage, shaderPochoir, shaderBordure, objFixe, objPres, objLoin],
    masque(zone, texture) { for (const s of [shaderSol, ...shadersPlace]) { s.setUniform('uZone', zone); s.setUniform('uMasque', texture()); } },
    set visible(x) { etat.visible = x; for (const m of etat.fixes) m.show = x; for (const c of etat.loin) c.m.show = x; for (const c of etat.cases) if (c.m) c.m.show = false; },
    maj(cam, temps) {
      pres.setUniform('uTemps', temps); loin.setUniform('uTemps', temps); objFixe.setUniform('uTemps', temps);
      if (!etat.visible) return;
      for (const c of etat.loin) c.m.show = Math.hypot(Math.max(c.x0 - cam.x, 0, cam.x - c.x1), Math.max(c.y0 - cam.y, 0, cam.y - c.y1)) < portee + 20; // carrés trop lointains : rien à dessiner
      let n = 0;
      for (const c of etat.cases) {
        const d = Math.hypot(c.x - cam.x, c.y - cam.y);
        if (d < PRES + 250 && !c.demande && n++ < 2) { c.demande = true; charger(c.url, c.shader, c.shader === pres ? C.ShadowMode.CAST_ONLY : C.ShadowMode.ENABLED).then((m) => { c.m = m; }).catch((e) => { c.echecs = (c.echecs ?? 0) + 1; if (c.echecs < 5) setTimeout(() => { c.demande = false; }, 1500); else console.warn('Case indisponible', c.url, e); }); }
        if (c.m) c.m.show = d < PRES + 95;
      }
    },
  };
}
