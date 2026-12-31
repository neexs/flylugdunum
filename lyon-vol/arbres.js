// Arbres de l'inventaire de la Métropole, et sol de secours là où l'ancien maillage est découpé.
import { lireModele } from './leger.js';
import { uniformesMatieres, GLSL_MATIERES } from './matieres.js';
const C = window.Cesium;
const PRES = 150; // mètres : au-delà, version allégée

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
  const shaderSol = creerSol(false), shaderPlace = creerSol(true);
  function creerSol(place) { return new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: { ...uni(), ...uniformesMatieres(['bitume', 'trottoir', 'gravier']), ...(place ? { uZoneF: { type: C.UniformType.VEC4, value: new C.Cartesian4(-495, -680, 535, 435) }, uFin: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) } } : {}), uZone: { type: C.UniformType.VEC4, value: new C.Cartesian4(0, 0, 1, 1) }, uMasque: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) } },
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= ' + (place ? '0.12' : '0.14') + '; }',
    fragmentShaderText: commun + GLSL_MATIERES + `
float trait(float x, float demi, float px) { return clamp((demi - abs(x)) / px + 0.5, 0.0, 1.0); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe;
  float dist = length(pe);
  if (dist > limite(p.xy, hach(gl_FragCoord.xy))) discard;
  vec2 k = (p.xy - uZone.xy) / uZone.zw;
  if (any(lessThan(k, vec2(0.0))) || any(greaterThan(k, vec2(1.0)))) discard;
  ${place ? 'vec2 cu = fsInput.attributes.texCoord_0; if (any(lessThan(cu, vec2(0.0))) || any(greaterThan(cu, vec2(1.0))) || p.x < -494.5 || p.x > 39.5 || p.y < -679.5 || p.y > -245.5) discard;' : 'if (p.x > -494.4 && p.x < 39.4 && p.y > -679.4 && p.y < -245.6) discard; // sol en relief'}
  // Un peu plus large que la découpe : en vue rasante, on voit sous les anciens volumes.
  pente(p.xy);
  ${place ? 'float large = 1.0;' : 'float large = texture(uMasque, k).r;'}
  if (large < 0.2) for (int i = 0; i < 8; i++) { float a = float(i) * 0.7854; large = max(large, texture(uMasque, k + vec2(cos(a), sin(a)) * (mod(float(i), 2.0) < 0.5 ? 1.1 : 2.2) / uZone.zw).r); }
  if (large < 0.2) discard;
  vec3 c = material.diffuse;
  // Grain de près : gravillons du bitume, sable des places, joints et reprises.
  float pres = 1.0 - smoothstep(12.0, 90.0, dist), hau = max(c.r, max(c.g, c.b)), gris = 1.0 - smoothstep(0.26, 0.42, (hau - min(c.r, min(c.g, c.b))) / max(hau, 0.01));
  c *= 1.0 + pres * mix(0.22, 0.40, gris) * (bruit(p.xy * 31.0) * 0.55 + bruit(p.xy * 11.0) * 0.45 - 0.5);
  ${place ? `vec3 fine = texture(uFin, (p.xy - uZoneF.xy) / uZoneF.zw).rgb; float classe = fine.g; c *= vec3(0.70, 0.685, 0.675);` : 'c = mix(c * vec3(0.60, 0.572, 0.565), vec3(dot(c, vec3(0.33))) * vec3(0.40, 0.41, 0.43), gris);'} // sable et terre battue : moins délavés
  c *= 0.90 + 0.20 * bruit(p.xy * 0.45) * 0.6 + 0.08 * bruit(p.xy * 2.2);
  float fis = abs(bruit(p.xy * 0.55 + bruit(p.xy * 2.3) * 0.5) - 0.5); c *= 1.0 - gris * pres * 0.10 * smoothstep(0.010, 0.0, fis);
  // Sol en photo : gravier de la place ou enrobé clair, selon la teinte
  vec3 relief = vec3(0.0, 0.0, 0.6); bool enPhoto = ${place ? 'classe > 0.70' : 'texture(uMasque, k).g * 255.0 < 15.0'};
  if (enPhoto) { float gg = gris * ${place ? '0.75' : '1.0'}; vec3 grain = vec3(1.0); if (gg < 0.99) { relief = matN(u_gravier_n, p.xy, 1.6); grain = mix(matD(u_gravier_d, p.xy, 1.6), vec3(1.0), 0.12); } if (gg > 0.01) grain = mix(grain, matD(u_trottoir_d, p.xy, 2.2), gg); c *= grain; }
  float bord = ${place ? 'fine.r * 255.0' : 'texture(uMasque, k).g * 255.0'};
  if (${place ? '!(classe > 0.76)' : 'bord > 9.0'}) { // rue redessinée : distance signée à la bordure, positive sur la chaussée
    float d = (bord - 128.0) / ${place ? '40.0' : '16.0'}, px = max(fwidth(p.x) + fwidth(p.y), 0.004) * 0.6, fin = 1.0 - smoothstep(8.0, 60.0, dist);
    float t = bruit(p.xy * 0.13) * 0.6 + bruit(p.xy * 0.7 + 3.0) * 0.4, g1 = bruit(p.xy * 46.0), g2 = bruit(p.xy * 19.0);
    // Bitume : reprises, traces de roues, fissures, plaques.
    vec3 bit = vec3(0.092, 0.091, 0.092) * mix(vec3(1.05, 1.0, 0.94), vec3(0.96, 1.0, 1.05), bruit(p.xy * 0.06 + 20.0)) * (0.80 + 0.40 * t); if (d > -0.3) bit *= matD(u_bitume_d, p.xy, 2.6);
    // Usure : bandes de roulement polies, caniveau poussiéreux, gouttes d'huile
    float rail = sin(d * 3.6 + 0.8 * bruit(p.xy * 0.08)); bit *= 1.0 + 0.09 * rail * smoothstep(0.8, 2.0, d) * bruit(p.xy * 0.21); bit = mix(bit, vec3(0.135, 0.126, 0.110), 0.32 * exp(-max(d, 0.0) * 2.4) * (0.5 + bruit(p.xy * 1.4)));
    bit *= 1.0 - 0.10 * smoothstep(0.55, 0.95, bruit(p.xy * 0.8 + 40.0) * 0.6 + bruit(p.xy * 3.1 + 11.0) * 0.4) * smoothstep(1.0, 2.5, d);
    vec2 rp = mat2(0.95, 0.31, -0.31, 0.95) * p.xy, cr = floor(rp / vec2(7.0, 5.0)), fr = fract(rp / vec2(7.0, 5.0)) - 0.5; float a = hach(cr + 4.0);
    bit *= 1.0 - 0.10 * step(a, 0.03) * trait(fr.x, 0.12 + a, px / 7.0) * trait(fr.y, 0.10 + a * 0.8, px / 5.0);
    float fi = abs(bruit(p.xy * 0.42 + bruit(p.xy * 1.9) * 0.7) - 0.5); bit *= 1.0 - 0.45 * fin * smoothstep(0.012, 0.0, fi) * step(0.45, t);
    vec2 cp = floor(p.xy / 13.0), op = (vec2(hach(cp + 1.0), hach(cp + 7.0)) * 0.7 + 0.15) * 13.0; float rr = length(p.xy - cp * 13.0 - op);
    float plaque = trait(rr, 0.36, px) * step(hach(cp + 13.0), 0.6); bit = mix(bit, vec3(0.045) * (0.8 + 0.5 * step(0.5, fract(rp.x * 9.0)) * fin), plaque); bit *= 1.0 - 0.5 * trait(rr - 0.38, 0.02, px) * step(hach(cp + 13.0), 0.6);
    // Trottoir : asphalte clair ; zone piétonne : dalles de pierre.
    vec3 tro = mix(vec3(0.172, 0.166, 0.156), vec3(0.158, 0.158, 0.160), bruit(p.xy * 0.09 + 50.0)) * (0.90 + 0.18 * t); vec3 dTr = d < 0.3 ? matD(u_trottoir_d, p.xy, 2.2) : vec3(1.0); tro *= dTr; 
    { // Trottoir d'asphalte : coulées par panneaux, reprises, regards en fonte, chewing-gums
      vec2 pan = floor(rp / vec2(5.0, 4.0)), fp = fract(rp / vec2(5.0, 4.0)) - 0.5; tro *= 0.955 + 0.09 * hach(pan + 60.0); tro *= 1.0 - 0.30 * max(trait(abs(fp.x) - 0.5, 0.0016, px / 5.0), trait(abs(fp.y) - 0.5, 0.002, px / 4.0));
      vec2 cg = floor(p.xy / 0.42), og = (vec2(hach(cg + 2.0), hach(cg + 8.0)) * 0.8 + 0.1) * 0.42; tro *= 1.0 - 0.30 * fin * step(hach(cg + 15.0), 0.22) * trait(length(p.xy - cg * 0.42 - og), 0.016 + 0.012 * hach(cg), px);
      vec2 cr2 = floor(rp / 9.0), or2 = abs(rp - cr2 * 9.0 - (vec2(hach(cr2 + 3.0), hach(cr2 + 6.0)) * 0.7 + 0.15) * 9.0); float reg = step(hach(cr2 + 21.0), 0.35) * trait(max(or2.x, or2.y * 1.6), 0.30, px); tro = mix(tro, vec3(0.055, 0.054, 0.052) * (0.8 + 0.5 * step(0.5, fract(rp.x * 16.0)) * fin), reg); tro *= 1.0 - 0.5 * step(hach(cr2 + 21.0), 0.35) * trait(max(or2.x, or2.y * 1.6) - 0.31, 0.012, px);
    }
    vec2 dl = rp / vec2(1.20, 0.60); dl.x += 0.5 * mod(floor(dl.y), 2.0); vec2 fd = 0.5 - abs(fract(dl) - 0.5); float joint = max(1.0 - smoothstep(0.0, 0.012 + px / 0.9, fd.x), 1.0 - smoothstep(0.0, 0.024 + px / 0.45, fd.y)) * clamp(1.2 - px * 4.0, 0.0, 1.0);
    vec3 dal = vec3(0.315, 0.302, 0.278) * (0.86 + 0.20 * t) * (1.0 + (0.20 * hach(floor(dl)) - 0.10) * clamp(1.3 - px * 3.0, 0.0, 1.0)) * (1.0 - 0.26 * joint) * dTr;
    vec3 s = ${place ? 'mix(dal, tro, smoothstep(0.12, 0.32, classe))' : 'mix(tro, dal, smoothstep(40.0, 26.0, bord))'};
    // Bordure de granit de 20 cm, son arête éclairée, son ombre et le caniveau.
    vec3 gra = vec3(0.34, 0.335, 0.325) * (0.72 + 0.35 * bruit(p.xy * 9.0)) * (abs(d + 0.11) < 0.3 || abs(d + 2.52) < 0.2 ? matD(u_gravier_d, p.xy, 0.9) : vec3(1.0));
    relief = d > 0.0 ? matN(u_bitume_n, p.xy, 2.6) : matN(u_trottoir_n, p.xy, 2.2);
    ${place ? '' : 's = mix(s, gra, trait(d + 0.11, 0.11, px));'} s = mix(s, bit, clamp(d / px + 0.5, 0.0, 1.0));
    ${place ? '' : 's *= 1.0 - 0.55 * trait(d - 0.045, 0.045, px); s = mix(s, s * 1.35 + 0.012, trait(d - 0.24, 0.13, px) * 0.6);'}
    ${place ? `// Peinture usée relevée sur la photo, puis liseré de pierre entre trottoir et sable
    float peint = smoothstep(0.38, 0.62, fine.b) * step(0.05, d) * smoothstep(0.16, 0.42, bruit(p.xy * 3.1) * 0.5 + bruit(p.xy * 21.0) * 0.5 + 0.12); s = mix(s, vec3(0.52, 0.52, 0.50) * (0.8 + 0.25 * t), peint);
    float place_ = smoothstep(0.70, 0.74, classe), lis = trait(d + 2.52, 0.09, px) * smoothstep(0.45, 0.55, classe); s = mix(s, c, place_); s = mix(s, gra * 0.95, lis); c = s;` : 'c = mix(c, s, smoothstep(9.0, 15.0, bord));'}
  }
  // Le relief de la matière accroche le soleil ; ses creux restent sombres
  { float at = 1.0 - smoothstep(45.0, 220.0, dist); vec3 nr = normalize(vec3(relief.xy * 0.9, 1.0)); c *= mix(1.0, clamp(dot(nr, uSol) / max(uSol.z, 0.22), 0.35, 1.75), contraste() * at) * mix(1.0, 0.72 + 0.50 * relief.z, at); }
  // Même lumière que le reste du sol, assombrie sous le feuillage.
  vec2 kn = (floor(k * vec2(textureSize(uMasque, 0))) + 0.5) / vec2(textureSize(uMasque, 0)); float mq = ${place} || bord > 9.0 ? 0.0 : texture(uMasque, kn).r, sous = smoothstep(0.42, 0.54, mq) * (1.0 - smoothstep(0.6, 0.8, mq)), objet = smoothstep(0.24, 0.34, mq) * (1.0 - smoothstep(0.40, 0.46, mq));
  c = mix(c, vec3(0.115, 0.113, 0.112) * (0.9 + 0.2 * bruit(p.xy * 1.3)), objet * 0.85); // bitume sous les véhicules
  material.diffuse = c * mix(uOmb, uLum, smoothstep(-0.25, 0.75, uSol.z)) * mix(1.0, 0.92, sous) + c * lampes(p, vec3(0.0, 0.0, 1.0));
  material.diffuse *= mix(1.0, 0.52, uMouille);
}`,
  }); }
  // Peinture routière usée. Couleur : usure, longueur, largeur.
  const shaderMarquage = new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT, uniforms: uni(),
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= 0.12; }',
    fragmentShaderText: commun + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe; float dist = length(pe);
  if (dist > 420.0 - 120.0 * hach(gl_FragCoord.xy)) discard;
  vec3 r = fsInput.attributes.color_0.rgb; float u = bruit(p.xy * 3.1) * 0.55 + bruit(p.xy * 17.0) * 0.45;
  if (u < r.x * 0.72) discard;
  vec3 c = vec3(0.60, 0.60, 0.57) * (0.72 + 0.35 * bruit(p.xy * 1.3));
  material.diffuse = (c * mix(uOmb, uLum, smoothstep(-0.25, 0.75, uSol.z)) + c * lampes(p, vec3(0.0, 0.0, 1.0))) * mix(1.0, 0.62, uMouille);
}`,
  });
  // Bordures de granit : pierres d'un mètre, joints et arête usée.
  const shaderBordure = new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT, uniforms: { ...uni(), ...uniformesMatieres(['trottoir']) },
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= 0.12; }',
    fragmentShaderText: commun + GLSL_MATIERES + `
float ligne(float x, float demi, float px) { return clamp((demi - abs(x)) / px + 0.5, 0.0, 1.0); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe; float dist = length(pe); if (dist > 700.0) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC); vec4 f = fsInput.attributes.facade; vec2 px = max(fwidth(f.xy), vec2(0.002)); pente(p.xy);
  vec3 c; float g = f.z, at = clamp(1.2 - px.x * 9.0, 0.0, 1.0);
  if (g < 1.5) { // granit : pierres d'un mètre, chacune à sa teinte, mouchetées, joints creux
    float s = f.x, k = floor(s), j = fract(s) - 0.5; c = vec3(0.305, 0.298, 0.288) * (0.86 + 0.28 * hach(vec2(k, 3.0))) * mix(vec3(1.0), vec3(1.05, 0.99, 0.94), hach(vec2(k, 9.0)));
    c *= mix(vec3(1.0), matD(u_trottoir_d, p.xy + p.z, 0.7), 0.9) * (0.90 + 0.22 * bruit(vec2(s * 60.0, (f.y + p.z) * 60.0)) * at); c *= 1.0 - 0.62 * ligne(abs(j) - 0.5, 0.005, px.x); c *= 0.86 + 0.18 * bruit(vec2(s * 1.7, 4.0));
    if (g < 0.5) c *= mix(0.42, 0.92, smoothstep(0.1, 0.9, f.y)); else c *= mix(1.0, 0.78, ligne(f.y - 0.30, 0.012, px.y));
  } else if (g < 2.5) { // caniveau : deux rangs de pavés
    float r = floor(f.y / 0.15), s = f.x / 0.21 + 0.5 * mod(r, 2.0) + 0.3 * hach(vec2(r, 2.0)); vec2 q = vec2(fract(s) - 0.5, fract(f.y / 0.15) - 0.5); c = vec3(0.190, 0.186, 0.180) * (0.70 + 0.55 * hach(vec2(floor(s), r + 5.0)) * at + 0.27 * (1.0 - at));
    float jo = max(ligne(abs(q.x) - 0.5, 0.045, px.x / 0.21), ligne(abs(q.y) - 0.5, 0.06, px.y / 0.15)); c = mix(c, vec3(0.055, 0.052, 0.047), jo * at); c *= mix(vec3(1.0), matD(u_trottoir_d, p.xy, 0.8), 0.8);
  } else { // bande podotactile : dalles claires à plots
    vec2 q = fract(f.xy / 0.075) - 0.5, d6 = fract(f.xy / 0.6) - 0.5; float pl = smoothstep(0.30, 0.22, length(q)) * at; c = material.diffuse * (0.80 + 0.24 * pl) * (1.0 + 0.35 * at * smoothstep(0.34, 0.24, length(q)) * dot(q, uSol.xy) * 2.0) * (0.88 + 0.16 * bruit(p.xy * 2.0)); c *= 1.0 - 0.35 * max(ligne(abs(d6.x) - 0.5, 0.006, px.x), ligne(abs(d6.y) - 0.5, 0.006, px.y));
  }
  material.diffuse = (c * mix(uOmb * 0.92, uLum, smoothstep(-0.1, 0.7, dot(n, uSol))) + c * lampes(p, n)) * mix(1.0, 0.6, uMouille);
}`,
  });
  async function carteFine() {
    const im = await createImageBitmap(await (await fetch('batiments/place_fin.png')).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
    shaderPlace.setUniform('uFin', new C.TextureUniform({ typedArray: new Uint8Array(g.getImageData(0, 0, im.width, im.height).data.buffer), width: im.width, height: im.height, repeat: false }));
  }
  // Voitures et lampadaires : peinture et vitres reflètent le ciel. texCoord.x = brillance.
  const shaderObjet = (loin, fixe = false) => new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: uni(),
    fragmentShaderText: commun + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe, v = normalize(uRot * pe);
  float dist = length(pe), h = hach(gl_FragCoord.xy);
  if (czm_projection[3][3] < 0.5 && (${fixe ? 'dist > 800.0 - 100.0 * h' : loin ? `dist > limite(p.xy, h) || dist < ${PRES}.0 - 50.0 * h` : `dist >= ${PRES}.0 - 50.0 * h`})) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC), c = material.diffuse; if (dot(n, v) > 0.0) n = -n;
  float b = fsInput.attributes.texCoord_0.x, dn = dot(n, uSol);
  vec3 lum = mix(uOmb * 0.72, uLum * 1.12, smoothstep(-0.05, 0.75, dn)) * mix(0.62, 1.0, smoothstep(-0.8, 0.3, n.z));
  vec3 r = reflect(v, n), cr = r.z > 0.0 ? pow(ciel(r), vec3(2.2)) : vec3(0.10, 0.095, 0.09);
  cr = mix(vec3(0.13, 0.12, 0.11) * uLum, cr, smoothstep(0.0, 0.30, r.z)); // au ras de l'horizon : les façades
  float fr = b * (0.05 + 0.95 * pow(1.0 - max(dot(-v, n), 0.0), 5.0)) + 0.05 * b;
  bool lampe = abs(c.r - 0.62) < 0.015 && abs(c.b - 0.52) < 0.015;
  c = c * (lum + lampes(p, vec3(0.0, 0.0, 1.0))) + (lampe ? uNuit * vec3(1.0, 0.86, 0.62) * 2.0 : vec3(0.0)) + cr * fr + uLueur * uHalo * b * 0.7 * pow(max(dot(r, uSol), 0.0), 160.0);
  material.diffuse = clamp(c, 0.0, 1.0);
}`,
  });
  const objFixe = shaderObjet(false, true), objPres = shaderObjet(false), objLoin = shaderObjet(true);
  const pres = shaderArbre(0), loin = shaderArbre(1), etat = { visible: false, cases: [], fixes: [] };
  const charger = async (url, customShader, shadows = C.ShadowMode.DISABLED) => C.Model.fromGltfAsync({ ...(url.endsWith('.z') ? { gltf: await lireModele(url), basePath: url } : { url }), modelMatrix: enu, upAxis: C.Axis.Z, forwardAxis: C.Axis.X, customShader, enablePick: false, shadows, show: false })
    .then((m) => { m.environmentMapManager.enabled = false; scene.primitives.add(m); return m; }); // sans carte d'environnement : inutile ici, et très coûteuse
  const pret = Promise.all([charger('batiments/arbres_loin.glb', loin), charger('batiments/sol.glb.z', shaderSol, C.ShadowMode.RECEIVE_ONLY), charger('batiments/places.glb.z', shaderPlace, C.ShadowMode.RECEIVE_ONLY), charger('batiments/marquages.glb.z', shaderMarquage, C.ShadowMode.RECEIVE_ONLY), charger('batiments/objets_loin.glb', objLoin), charger('batiments/mobilier.glb', objFixe, C.ShadowMode.ENABLED), charger('batiments/bordures.glb.z', shaderBordure, C.ShadowMode.RECEIVE_ONLY), charger('batiments/marques_place.glb', shaderMarquage, C.ShadowMode.RECEIVE_ONLY), carteFine(), ...['arbres', 'objets'].map((n) => fetch(`batiments/${n}.json`).then((r) => r.json()))]).then(([a, s, pl, ma, o, mo, bo, mp, , ja, jo]) => {
    etat.fixes = [a, s, pl, ma, o, mo, bo, mp];
    const cases = (j, nom, shader) => j.cases.map(([x, y]) => ({ x: (x + 0.5) * j.taille, y: (y + 0.5) * j.taille, url: `batiments/${nom}/${x}_${y}.glb`, shader, m: null, demande: false }));
    etat.cases = [...cases(ja, 'arbres', pres), ...cases(jo, 'objets', objPres)];
  });
  return {
    pret, shaders: [pres, loin, shaderSol, shaderPlace, shaderMarquage, shaderBordure, objFixe, objPres, objLoin],
    masque(zone, texture) { for (const s of [shaderSol, shaderPlace]) { s.setUniform('uZone', zone); s.setUniform('uMasque', texture()); } },
    set visible(x) { etat.visible = x; for (const m of etat.fixes) m.show = x; for (const c of etat.cases) if (c.m) c.m.show = false; },
    maj(cam, temps) {
      pres.setUniform('uTemps', temps); loin.setUniform('uTemps', temps);
      if (!etat.visible) return;
      let n = 0;
      for (const c of etat.cases) {
        const d = Math.hypot(c.x - cam.x, c.y - cam.y);
        if (d < PRES + 250 && !c.demande && n++ < 2) { c.demande = true; charger(c.url, c.shader, c.shader === pres ? C.ShadowMode.CAST_ONLY : C.ShadowMode.ENABLED).then((m) => { c.m = m; }).catch((e) => { c.echecs = (c.echecs ?? 0) + 1; if (c.echecs < 5) setTimeout(() => { c.demande = false; }, 1500); else console.warn('Case indisponible', c.url, e); }); }
        if (c.m) c.m.show = d < PRES + 95;
      }
    },
  };
}
