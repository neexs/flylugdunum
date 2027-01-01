// Ombres à pénombre variable : nettes au pied des objets, de plus en plus douces en s'éloignant d'eux, comme au soleil.
// Remplace la fonction de lecture des ombres de CesiumJS (interne, version figée 1.148.1). Retour en arrière : ?ombres=simples
const C = window.Cesium;
const OUVERTURE = 0.016;   // demi-largeur de la pénombre par mètre entre l'objet et son ombre (le vrai soleil : 0.005, adouci par le voile d'air)
const LARGEUR_MAX = 0.8;   // mètres
const PENOMBRE = `
float lyon_ombre(sampler2D carte, vec2 uv, float prof, float pas) {
  // Les quatre niveaux d'ombre se partagent l'image : on retrouve le nôtre, et son échelle en mètres.
  vec2 q = step(0.5, uv); vec4 w = vec4(float(q.x + q.y < 0.5), q.x * (1.0 - q.y), (1.0 - q.x) * q.y, q.x * q.y);
  mat4 m = czm_cascadeMatrix(w);
  float ex = length(vec3(m[0][0], m[1][0], m[2][0])), ey = length(vec3(m[0][1], m[1][1], m[2][1])), ez = length(vec3(m[0][2], m[1][2], m[2][2]));
  vec2 bas = q * 0.5 + pas * 1.5, haut = q * 0.5 + 0.5 - pas * 1.5, e = vec2(ex, ey);
  vec3 gr = fract(vec3(gl_FragCoord.xyx) * 0.1031); gr += dot(gr, gr.yzx + 33.33); float a0 = 6.2832 * fract((gr.x + gr.y) * gr.z); // tirage au hasard : un tramage régulier dessine des cercles
  float som = 0.0, nb = 0.0;
  for (int i = 0; i < 12; i++) { // distance moyenne de ce qui fait de l'ombre
    float r = sqrt((float(i) + 0.5) / 12.0), a = float(i) * 2.39996 + a0;
    float z = czm_sampleShadowMap(carte, clamp(uv + vec2(cos(a), sin(a)) * r * max(e * ${(LARGEUR_MAX * 0.9).toFixed(2)}, vec2(pas)), bas, haut));
    if (z < prof - r * ${(LARGEUR_MAX * 0.9).toFixed(2)} * ez * 0.7) { som += z; // marge selon la distance au centre : un mur rasant ne s'ombre pas lui-même
      nb += 1.0; }
  }
  if (nb < 0.5) return 1.0;
  if (nb > 11.5) return 0.0; // pleine ombre : le calcul fin ne sert qu'aux bords
  float ecart = (prof - som / nb) / max(ez, 1e-9), large = min(ecart * ${OUVERTURE.toFixed(4)}, ${LARGEUR_MAX.toFixed(2)});
  vec2 ray = max(e * large, vec2(pas * 1.3)); float vis = 0.0;
  for (int i = 0; i < 24; i++) {
    float r = sqrt((float(i) + 0.5) / 24.0), a = float(i) * 2.39996 + a0;
    vis += czm_shadowDepthCompare(carte, clamp(uv + vec2(cos(a), sin(a)) * r * ray, bas, haut), prof - r * max(large, pas * 1.3 / max(ex, 1e-9)) * ez * 0.7);
  }
  return vis / 24.0;
}
// Une face tournée à l'opposé du soleil est déjà peinte à l'ombre : l'ombre portée ne l'assombrit pas une seconde fois.
float lyon_visibilite(float vis, float nDotL, float reste) {
  float s = smoothstep(-0.10, 0.70, nDotL);
  return mix(reste / (reste + (1.0 - reste) * max(s, 0.60 * step(0.02, nDotL))) * mix(0.74, 1.0, s), 1.0, vis * smoothstep(0.0, 0.05, nDotL));
}
`;
export function adoucirOmbres() {
  const S = C.ShaderSource?._czmBuiltinsAndUniforms, src = S?.czm_shadowVisibility;
  if (new URLSearchParams(location.search).get('ombres') === 'simples') return false;
  const debut = src?.indexOf('#ifdef USE_SOFT_SHADOWS') ?? -1, fin = src?.indexOf('#else', debut) ?? -1, tete = src?.indexOf('float czm_shadowVisibility(sampler2D') ?? -1;
  if (debut < 0 || fin < 0 || tete < 0 || !S.czm_cascadeMatrix) { console.warn('Ombres douces indisponibles, ombres simples gardées'); return false; }
  S.czm_shadowVisibility = src.slice(0, tete) + '#ifdef USE_SOFT_SHADOWS' + PENOMBRE + '#endif\n' + src.slice(tete, debut)
    + '#ifdef USE_SOFT_SHADOWS\n    float visibility = lyon_ombre(shadowMap, uv, depth, shadowParameters.texelStepSize.x);\n' + '    return lyon_visibilite(visibility, nDotL, darkness);\n' + src.slice(fin);
  return true;
}
