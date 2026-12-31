"""Repère les objets posés dans les rues (voitures, poteaux) : relief du photomaillage moins terrain nu.
Usage : python detecter_rues.py ARCHIVE.zip routes.json DOSSIER   ->  donnees/objets_rue.npz"""
import sys, os, json, math, struct, zipfile, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
BASE = 'https://data.grandlyon.com/files/grandlyon/2023/mesh/'; PAS = 0.25
def lire(u, debut=None):
    for k in range(4):
        try:
            h = {'User-Agent': 'Mozilla/5.0'}
            if debut: h['Range'] = f'bytes=0-{debut - 1}'
            return urllib.request.urlopen(urllib.request.Request(BASE + u, headers=h), timeout=40).read()
        except Exception as e: err = e
    raise err
def geometrie(u):
    """Positions et triangles d'une tuile, sans lire sa texture."""
    b = lire(u, 700000); a = struct.unpack('<4I', b[12:28]); g = 28 + sum(a); lj = struct.unpack('<I', b[g + 12:g + 16])[0]; j = json.loads(b[g + 20:g + 20 + lj]); c = g + 20 + lj; r = []
    fin = max(j['bufferViews'][j['accessors'][x]['bufferView']]['byteOffset'] + j['bufferViews'][j['accessors'][x]['bufferView']]['byteLength'] for m in j['meshes'].values() for p in m['primitives'] for x in (p['indices'], p['attributes']['POSITION']))
    if c + fin > len(b): b = lire(u, c + fin)
    for m in j['meshes'].values():
        for p in m['primitives']:
            ai, ap = j['accessors'][p['indices']], j['accessors'][p['attributes']['POSITION']]
            i = np.frombuffer(b, '<u2', ai['count'], c + j['bufferViews'][ai['bufferView']]['byteOffset'] + ai['byteOffset']); v = np.frombuffer(b, '<f4', ap['count'] * 3, c + j['bufferViews'][ap['bufferView']]['byteOffset'] + ap['byteOffset']).reshape(-1, 3)
            r.append(((v + np.array(j['extensions']['CESIUM_RTC']['center']) - cb.O) @ cb.ROT.T)[i].reshape(-1, 3, 3))
    return np.concatenate(r), len(b)
def main(arch, routes, dos):
    info = json.load(open(dos + '/infos.json')); mn = np.array([info['x0'], info['y0']]); W, H = int(info['l'] / PAS), int(info['h'] / PAS)
    # Rues au niveau du sol
    im = Image.new('L', (W // 2, H // 2)); d = ImageDraw.Draw(im); n = 0
    for f in json.load(open(routes))['features']:
        p = f['properties']
        if p['position_par_rapport_au_sol'] != '0' or p['nature'] in ('Sentier', 'Escalier', 'Bac ou liaison maritime'): continue
        q = np.array(f['geometry']['coordinates'], float); q = (cb.ecef(np.radians(q[:, 0]), np.radians(q[:, 1]), cb.ORIG[2]) - cb.O) @ cb.ROT.T; l = (p.get('largeur_de_chaussee') or 5) + 9
        q = [tuple(x) for x in (q[:, :2] - mn) / PAS / 2]; d.line(q, fill=255, width=int(l / PAS / 2), joint='curve'); n += 1
    rue = np.asarray(im) > 0; print(n, 'tronçons de rue')
    # Tuiles utiles (75 m de côté)
    coin = lambda lo, la: ((cb.ecef(np.array([lo]), np.array([la]), cb.ORIG[2]) - cb.O) @ cb.ROT.T)[0, :2]
    def utile(r):
        a, b = (coin(r[0], r[1]) - mn) / PAS / 2, (coin(r[2], r[3]) - mn) / PAS / 2; x0, y0 = np.maximum(np.minimum(a, b), 0).astype(int); x1, y1 = np.maximum(a, b).astype(int)
        return x1 > 0 and y1 > 0 and x0 < rue.shape[1] and y0 < rue.shape[0] and rue[y0:y1 + 1, x0:x1 + 1].mean() > .02
    T = []
    def voir(t):
        if not utile(t['boundingVolume']['region']): return
        c = t.get('content', {}); u = c.get('uri') or c.get('url') or ''
        if u.endswith('.json'): T.append(u.replace('../', '')); return
        for k in t.get('children', []): voir(k)
    voir(json.loads(lire('pyramid/tileset.json'))['root']); print(len(T), 'blocs')
    def fines(u):
        r = json.loads(lire(u))['root']; d_ = u.rsplit('/', 1)[0] + '/'
        while not r.get('children') is None and len(r['children']) == 1: r = r['children'][0]
        return [d_ + (k['content'].get('uri') or k['content'].get('url')) for k in (r.get('children') or [r]) if utile(k['boundingVolume']['region'])]
    with ThreadPoolExecutor(8) as ex: F = [x for L in ex.map(fines, T) for x in L]
    print(len(F), 'tuiles à lire', flush=True)
    z = np.full((H, W), -99., np.float32); tot = 0
    def tuile(u):
        tr, o = geometrie(u); q = tr.copy(); q[..., :2] = (q[..., :2] - mn) / PAS; a = np.floor(q[..., :2].min((0, 1))).astype(int); s = np.ceil(q[..., :2].max((0, 1))).astype(int) - a + 2; h = np.full((s[1], s[0]), -99., np.float32)
        # Échantillonnage dense de chaque triangle, on garde le plus haut
        A = np.linalg.norm(np.cross(q[:, 1, :2] - q[:, 0, :2], q[:, 2, :2] - q[:, 0, :2])[:, None], axis=1) / 2; k = np.clip(np.ceil(np.sqrt(A) * 1.6), 1, 24).astype(int)
        for m in np.unique(k):
            i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1)); g = (i + j) <= m; w = np.stack([i[g], j[g], m - i[g] - j[g]], 1) / m; P = np.einsum('kc,tcd->tkd', w, q[k == m]).reshape(-1, 3); X = np.floor(P[:, :2]).astype(int) - a; np.maximum.at(h, (X[:, 1], X[:, 0]), P[:, 2])
        return a, h, o
    with ThreadPoolExecutor(7) as ex:
        for a, h, o in ex.map(tuile, F):
            tot += o; x0, y0 = np.maximum(a, 0); x1, y1 = min(W, a[0] + h.shape[1]), min(H, a[1] + h.shape[0])
            if x1 > x0 and y1 > y0: z[y0:y1, x0:x1] = np.maximum(z[y0:y1, x0:x1], h[y0 - a[1]:y1 - a[1], x0 - a[0]:x1 - a[0]])
    print('géométrie lue :', round(tot / 1e6), 'Mo')
    np.savez_compressed(os.path.join(os.path.dirname(routes), 'objets_rue.npz'), z=z.astype(np.float16), rue=rue)
if __name__ == '__main__': main(*sys.argv[1:4])
