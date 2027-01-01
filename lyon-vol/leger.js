// Lit les modèles compressés sans perte par outils/compresser.py. Tout se passe hors du fil d'affichage.
const code = `
onmessage = async ({ data: { id, url } }) => {
  try {
    const r = await fetch(url); if (!r.ok) throw new Error(url + ' : ' + r.status);
    const s = new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
    const n = new DataView(s.buffer).getUint32(0, true), blocs = JSON.parse(new TextDecoder().decode(s.subarray(4, 4 + n)));
    const f = new Uint8Array(blocs.reduce((t, b) => t + b[1], 0)); let k = 4 + n, o = 0;
    for (const [genre, l, pas] of blocs) {
      if (genre === 'b') { f.set(s.subarray(k, k + l), o); k += l; }
      else for (let j = 0; j < pas; j++) for (let i = o + j, a = 0; i < o + l; i += pas) f[i] = a = (a + s[k++]) & 255;
      o += l;
    }
    postMessage({ id, f }, [f.buffer]);
  } catch (e) { postMessage({ id, erreur: String(e) }); }
};`;
export const suivi = { demandes: 0, faits: 0 }; // pour l'écran de chargement
let ouvrier, suivant = 0; const attente = new Map();
export function lireModele(url) {
  if (!ouvrier) {
    ouvrier = new Worker(URL.createObjectURL(new Blob([code], { type: 'text/javascript' })));
    ouvrier.onmessage = ({ data }) => { const p = attente.get(data.id); attente.delete(data.id); suivi.faits++; if (data.erreur) p.ko(new Error(data.erreur)); else p.ok(data.f); };
  }
  suivi.demandes++;
  return new Promise((ok, ko) => { attente.set(++suivant, { ok, ko }); ouvrier.postMessage({ id: suivant, url: new URL(url, location.href).href }); });
}
