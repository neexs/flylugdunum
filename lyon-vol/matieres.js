// Matières photographiées : variation de couleur (d) et relief (n), répétées sans motif visible.
// route, pave : cousues par outils/references_rue.py dans la photo aérienne des rues de Lyon. Le reste : Poly Haven (CC0).
const C = window.Cesium;
export const uniformesMatieres = (noms, cartes = ['d', 'n']) => Object.fromEntries(noms.flatMap((n) => cartes.map((k) => [`u_${n}_${k}`, { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ url: new URL(`matieres/${n}_${k}.webp`, location.href).href, repeat: true, minificationFilter: C.TextureMinificationFilter.LINEAR_MIPMAP_LINEAR, magnificationFilter: C.TextureMagnificationFilter.LINEAR, maximumAnisotropy: 8 }) }])));
export const GLSL_MATIERES = `
// Deux échantillons tournés et mélangés par plaques : la répétition ne se voit plus.
// Dérivées calculées une fois (gX, gY) : on peut ainsi ne lire que la matière utile.
vec2 gX, gY;
void pente(vec2 p) { gX = dFdx(p); gY = dFdy(p); }
vec3 matBrut(sampler2D s, vec2 p, float m, bool rel) {
  float k = smoothstep(0.38, 0.62, bruit(p * 0.17 + 9.0)), i = 0.79 / m; vec3 a = vec3(0.0), b = vec3(0.0);
  if (k < 0.999) a = textureGrad(s, p / m, gX / m, gY / m).rgb;
  if (k > 0.001) { b = textureGrad(s, p.yx * i + vec2(0.31, 0.67), gX.yx * i, gY.yx * i).rgb; if (rel) b = b.grb; }
  return mix(a, b, k);
}
vec3 matD(sampler2D s, vec2 p, float m) { vec3 a = matBrut(s, p, m, false); return 4.0 * a * a; }
vec3 matN(sampler2D s, vec2 p, float m) { vec3 a = matBrut(s, p, m, true); return vec3(a.xy * 2.0 - 1.0, a.z); }
vec3 droitD(sampler2D s, vec2 uv) { vec3 a = texture(s, uv).rgb; return 4.0 * a * a; }
vec3 droitN(sampler2D s, vec2 uv) { vec3 a = texture(s, uv).rgb; return vec3(a.xy * 2.0 - 1.0, a.z); }
float contraste() { return clamp((uLum.g - uOmb.g) / max(uLum.g, 0.01) * 1.9, 0.0, 1.0); }
`;
