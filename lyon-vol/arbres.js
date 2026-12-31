// Arbres de l'inventaire de la Métropole, et sol de secours là où l'ancien maillage est découpé.
import { lireModele } from './leger.js';
const C = window.Cesium;
const PRES = 230; // mètres : au-delà, version allégée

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
  if (vue && dist > ${portee}.0 - 160.0 * h) discard;
  if (vue && (uLoin > 0.5 ? dist < ${PRES}.0 - 50.0 * h : dist >= ${PRES}.0 - 50.0 * h)) discard;
  vec3 n = normalize(uRot * fsInput.attributes.normalEC), c = material.diffuse;
  // Teinte propre à chaque arbre, puis lumière qui traverse le feuillage.
  float t = bruit(p.xy / 11.0), dn = dot(n, uSol);
  c *= mix(vec3(1.02, 1.08, 0.94), vec3(1.55, 1.40, 1.26), t);
  float travers = pow(max(dot(v, uSol), 0.0), 3.0) * 0.55;
  vec3 lum = mix(uOmb * 0.56, uLum * 1.28, smoothstep(-0.35, 0.85, dn));
  c = mix(c, vec3(dot(c, vec3(0.33))), 0.18) * mix(1.0, 0.8, uMouille);
  material.diffuse = clamp(c * (lum + travers * uLum * vec3(0.95, 1.05, 0.45) + 0.9 * lampes(p, vec3(0.0, 0.0, 1.0))), 0.0, 1.0);
}`,
  });
  // Places : même sol, posé 2 cm plus haut, avec sa photo fine et limité à son cadre.
  const shaderSol = creerSol(false), shaderPlace = creerSol(true);
  function creerSol(place) { return new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: { ...uni(), uZone: { type: C.UniformType.VEC4, value: new C.Cartesian4(0, 0, 1, 1) }, uMasque: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) } },
    vertexShaderText: 'void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput) { vsOutput.positionMC.z -= ' + (place ? '0.12' : '0.14') + '; }',
    fragmentShaderText: commun + `
float trait(float x, float demi, float px) { return clamp((demi - abs(x)) / px + 0.5, 0.0, 1.0); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe;
  float dist = length(pe);
  if (dist > ${portee}.0 - 160.0 * hach(gl_FragCoord.xy)) discard;
  vec2 k = (p.xy - uZone.xy) / uZone.zw;
  if (any(lessThan(k, vec2(0.0))) || any(greaterThan(k, vec2(1.0)))) discard;
  ${place ? 'vec2 cu = fsInput.attributes.texCoord_0; if (any(lessThan(cu, vec2(0.002))) || any(greaterThan(cu, vec2(0.998)))) discard;' : ''}
  // Un peu plus large que la découpe : en vue rasante, on voit sous les anciens volumes.
  float large = texture(uMasque, k).r;
  for (int i = 0; i < 8; i++) { float a = float(i) * 0.7854; large = max(large, texture(uMasque, k + vec2(cos(a), sin(a)) * (mod(float(i), 2.0) < 0.5 ? 1.1 : 2.2) / uZone.zw).r); }
  if (large < 0.2) discard;
  vec3 c = material.diffuse;
  // Grain de près : gravillons du bitume, sable des places, joints et reprises.
  float pres = 1.0 - smoothstep(12.0, 90.0, dist), hau = max(c.r, max(c.g, c.b)), gris = 1.0 - smoothstep(0.26, 0.42, (hau - min(c.r, min(c.g, c.b))) / max(hau, 0.01));
  c *= 1.0 + pres * mix(0.22, 0.40, gris) * (bruit(p.xy * 31.0) * 0.55 + bruit(p.xy * 11.0) * 0.45 - 0.5);
  c = mix(c * vec3(0.60, 0.572, 0.565), vec3(dot(c, vec3(0.33))) * vec3(0.40, 0.41, 0.43), gris); // sable et terre battue : moins délavés
  c *= 0.90 + 0.20 * bruit(p.xy * 0.45) * 0.6 + 0.08 * bruit(p.xy * 2.2);
  float fis = abs(bruit(p.xy * 0.55 + bruit(p.xy * 2.3) * 0.5) - 0.5); c *= 1.0 - gris * pres * 0.10 * smoothstep(0.010, 0.0, fis);
  float bord = texture(uMasque, k).g * 255.0;
  if (bord > 9.0) { // rue redessinée : distance signée à la bordure, positive sur la chaussée
    float d = (bord - 128.0) / 16.0, px = max(fwidth(p.x) + fwidth(p.y), 0.004) * 0.6, fin = 1.0 - smoothstep(8.0, 60.0, dist);
    float t = bruit(p.xy * 0.13) * 0.6 + bruit(p.xy * 0.7 + 3.0) * 0.4, g1 = bruit(p.xy * 46.0), g2 = bruit(p.xy * 19.0);
    // Bitume : reprises, traces de roues, fissures, plaques.
    vec3 bit = vec3(0.088, 0.088, 0.091) * (0.74 + 0.50 * t) * (1.0 + fin * (0.50 * (g1 - 0.5) + 0.25 * (g2 - 0.5)));
    vec2 rp = mat2(0.95, 0.31, -0.31, 0.95) * p.xy, cr = floor(rp / vec2(7.0, 5.0)), fr = fract(rp / vec2(7.0, 5.0)) - 0.5; float a = hach(cr + 4.0);
    bit *= 1.0 - 0.26 * step(a, 0.20) * trait(fr.x, 0.12 + a, px / 7.0) * trait(fr.y, 0.10 + a * 0.8, px / 5.0);
    float fi = abs(bruit(p.xy * 0.42 + bruit(p.xy * 1.9) * 0.7) - 0.5); bit *= 1.0 - 0.45 * fin * smoothstep(0.012, 0.0, fi) * step(0.45, t);
    vec2 cp = floor(p.xy / 13.0), op = (vec2(hach(cp + 1.0), hach(cp + 7.0)) * 0.7 + 0.15) * 13.0; float rr = length(p.xy - cp * 13.0 - op);
    float plaque = trait(rr, 0.36, px) * step(hach(cp + 13.0), 0.6); bit = mix(bit, vec3(0.045) * (0.8 + 0.5 * step(0.5, fract(rp.x * 9.0)) * fin), plaque); bit *= 1.0 - 0.5 * trait(rr - 0.38, 0.02, px) * step(hach(cp + 13.0), 0.6);
    // Trottoir : asphalte clair ; zone piétonne : dalles de pierre.
    vec3 tro = vec3(0.185, 0.180, 0.172) * (0.80 + 0.36 * t) * (1.0 + fin * 0.28 * (g1 - 0.5)); tro *= 1.0 - 0.16 * trait(fract(rp.y / 4.0) - 0.5, 0.0035, px / 4.0);
    vec2 dl = rp / vec2(0.90, 0.45); dl.x += 0.5 * mod(floor(dl.y), 2.0); vec2 fd = 0.5 - abs(fract(dl) - 0.5); float joint = max(1.0 - smoothstep(0.0, 0.012 + px / 0.9, fd.x), 1.0 - smoothstep(0.0, 0.024 + px / 0.45, fd.y)) * clamp(1.2 - px * 4.0, 0.0, 1.0);
    vec3 dal = vec3(0.30, 0.275, 0.24) * (0.82 + 0.26 * t) * (1.0 + (0.20 * hach(floor(dl)) - 0.10) * clamp(1.3 - px * 3.0, 0.0, 1.0)) * (1.0 - 0.42 * joint);
    vec3 s = mix(tro, dal, smoothstep(40.0, 26.0, bord));
    // Bordure de granit de 20 cm, son arête éclairée, son ombre et le caniveau.
    vec3 gra = vec3(0.34, 0.335, 0.325) * (0.82 + 0.3 * bruit(p.xy * 9.0));
    s = mix(s, gra, trait(d + 0.11, 0.11, px)); s = mix(s, bit, clamp(d / px + 0.5, 0.0, 1.0));
    s *= 1.0 - 0.55 * trait(d - 0.045, 0.045, px); s = mix(s, s * 1.35 + 0.012, trait(d - 0.24, 0.13, px) * 0.6);
    c = mix(c, s, smoothstep(9.0, 15.0, bord));
  }
  // Même lumière que le reste du sol, assombrie sous le feuillage.
  vec2 kn = (floor(k * vec2(textureSize(uMasque, 0))) + 0.5) / vec2(textureSize(uMasque, 0)); float mq = bord > 9.0 ? 0.0 : texture(uMasque, kn).r, sous = smoothstep(0.42, 0.54, mq) * (1.0 - smoothstep(0.6, 0.8, mq)), objet = smoothstep(0.24, 0.34, mq) * (1.0 - smoothstep(0.40, 0.46, mq));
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
  // Voitures et lampadaires : peinture et vitres reflètent le ciel. texCoord.x = brillance.
  const shaderObjet = (loin) => new C.CustomShader({
    lightingModel: C.LightingModel.UNLIT,
    uniforms: uni(),
    fragmentShaderText: commun + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material) {
  vec3 pe = fsInput.attributes.positionEC, p = uCam + uRot * pe, v = normalize(uRot * pe);
  float dist = length(pe), h = hach(gl_FragCoord.xy);
  if (czm_projection[3][3] < 0.5 && (${loin ? `dist > ${portee}.0 - 160.0 * h || dist < ${PRES}.0 - 50.0 * h` : `dist >= ${PRES}.0 - 50.0 * h`})) discard;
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
  const objPres = shaderObjet(false), objLoin = shaderObjet(true);
  const pres = shaderArbre(0), loin = shaderArbre(1), etat = { visible: false, cases: [], fixes: [] };
  const charger = async (url, customShader, shadows = C.ShadowMode.DISABLED) => C.Model.fromGltfAsync({ ...(url.endsWith('.z') ? { gltf: await lireModele(url), basePath: url } : { url }), modelMatrix: enu, upAxis: C.Axis.Z, forwardAxis: C.Axis.X, customShader, enablePick: false, shadows, show: false })
    .then((m) => { scene.primitives.add(m); return m; });
  const pret = Promise.all([charger('batiments/arbres_loin.glb', loin), charger('batiments/sol.glb.z', shaderSol, C.ShadowMode.RECEIVE_ONLY), charger('batiments/places.glb.z', shaderPlace, C.ShadowMode.RECEIVE_ONLY), charger('batiments/marquages.glb.z', shaderMarquage, C.ShadowMode.RECEIVE_ONLY), charger('batiments/objets_loin.glb', objLoin), ...['arbres', 'objets'].map((n) => fetch(`batiments/${n}.json`).then((r) => r.json()))]).then(([a, s, pl, ma, o, ja, jo]) => {
    etat.fixes = [a, s, pl, ma, o];
    const cases = (j, nom, shader) => j.cases.map(([x, y]) => ({ x: (x + 0.5) * j.taille, y: (y + 0.5) * j.taille, url: `batiments/${nom}/${x}_${y}.glb`, shader, m: null, demande: false }));
    etat.cases = [...cases(ja, 'arbres', pres), ...cases(jo, 'objets', objPres)];
  });
  return {
    pret, shaders: [pres, loin, shaderSol, shaderPlace, shaderMarquage, objPres, objLoin],
    masque(zone, texture) { for (const s of [shaderSol, shaderPlace]) { s.setUniform('uZone', zone); s.setUniform('uMasque', texture()); } },
    set visible(x) { etat.visible = x; for (const m of etat.fixes) m.show = x; for (const c of etat.cases) if (c.m) c.m.show = false; },
    maj(cam, temps) {
      pres.setUniform('uTemps', temps); loin.setUniform('uTemps', temps);
      if (!etat.visible) return;
      let n = 0;
      for (const c of etat.cases) {
        const d = Math.hypot(c.x - cam.x, c.y - cam.y);
        if (d < PRES + 250 && !c.demande && n++ < 2) { c.demande = true; charger(c.url, c.shader, C.ShadowMode.ENABLED).then((m) => { c.m = m; }).catch((e) => { c.echecs = (c.echecs ?? 0) + 1; if (c.echecs < 5) setTimeout(() => { c.demande = false; }, 1500); else console.warn('Case indisponible', c.url, e); }); }
        if (c.m) c.m.show = d < PRES + 95;
      }
    },
  };
}
