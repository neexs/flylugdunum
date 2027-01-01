// Lumière indirecte calculée à l'avance par Blender Cycles (outils/creer_lumiere.py) : ciel vu depuis la rue et soleil renvoyé par les façades.
// Une sonde tous les 3 m, à sept hauteurs, vers le haut et les quatre côtés. Pour comparer sans elle : ?indirect=non
const C = window.Cesium;
const Z = [2.1, 3.9, 6.7, 10.7, 15.7, 21.7, 29.7]; // hauteurs des sondes, comme dans creer_lumiere.py
export const uniformesLumiere = () => ({
  uVol: { type: C.UniformType.VEC4, value: new C.Cartesian4(0, 0, 1, 0) }, uVolT: { type: C.UniformType.VEC2, value: new C.Cartesian2(1, 1) },
  uCarteV: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ typedArray: new Uint8Array(4), width: 1, height: 1 }) },
});
export const GLSL_LUMIERE = `
vec3 sonde(float dir, float niv, vec2 g) { vec3 t = texture(uCarteV, (vec2(dir, niv) * uVolT + clamp(g, vec2(0.5), uVolT - 0.5)) / (uVolT * vec2(5.0, 7.0))).rgb; return t * t; }
vec3 sondes(float niv, vec2 g, vec3 n, vec3 w) {
  vec3 s = vec3(0.0);
  if (w.z > 0.02) s += w.z * (n.z > 0.0 ? 1.0 : 0.35) * sonde(0.0, niv, g);
  if (w.x > 0.02) s += w.x * sonde(n.x > 0.0 ? 1.0 : 2.0, niv, g);
  if (w.y > 0.02) s += w.y * sonde(n.y > 0.0 ? 3.0 : 4.0, niv, g);
  return s;
}
// Lumière d'ombre à cet endroit : remplace uOmb, la même partout.
vec3 ambiant(vec3 p, vec3 n) {
  if (uVol.w < 0.5) return uOmb;
  vec3 q = p + n * 1.5; vec2 g = vec2(q.x - uVol.x, uVol.y - q.y) / uVol.z, b = min(g, uVolT - g);
  float dedans = smoothstep(0.0, 8.0, min(b.x, b.y)) * smoothstep(${(Z[6] + 8).toFixed(1)}, ${Z[6].toFixed(1)}, q.z);
  if (dedans <= 0.0) return uOmb;
  float h = q.z, k = ${Z.slice(1).map((z, i) => (i < 5 ? `h < ${z.toFixed(1)} ? ${i}.0 + (h - ${Z[i].toFixed(1)}) / ${(z - Z[i]).toFixed(1)} : ` : `5.0 + (h - ${Z[5].toFixed(1)}) / ${(z - Z[5]).toFixed(1)}`)).join('')};
  k = clamp(k, 0.0, 6.0); float k0 = min(floor(k), 5.0); vec3 w = n * n, s = mix(sondes(k0, g, n, w), sondes(k0 + 1.0, g, n, w), k - k0);
  float ciel_ = clamp(pow(s.r / mix(0.44, 0.92, w.z), 0.70), 0.52, 1.30), rebond = mix(s.g, s.b, smoothstep(0.70, 0.30, uSol.z));
  return mix(uOmb, uOmb * ciel_ + max(uLum - uOmb, 0.0) * rebond * 1.5 * vec3(1.0, 0.89, 0.74), dedans);
}
`;
export async function chargerLumiere(shaders) {
  if (new URLSearchParams(location.search).get('indirect') === 'non') return false;
  const i = await (await fetch('batiments/lumiere.json')).json();
  if (i.z.some((z, k) => Math.abs(z - Z[k]) > 0.01)) throw new Error('hauteurs des sondes différentes');
  const im = await createImageBitmap(await (await fetch('batiments/lumiere.webp')).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
  const pixels = new Uint8Array(g.getImageData(0, 0, im.width, im.height).data.buffer);
  for (const s of shaders) { s.setUniform('uCarteV', new C.TextureUniform({ typedArray: pixels, width: im.width, height: im.height, repeat: false })); s.setUniform('uVolT', new C.Cartesian2(i.l, i.h)); s.setUniform('uVol', new C.Cartesian4(i.x, i.y, i.pas, 1)); }
  return true;
}
