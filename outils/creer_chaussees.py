"""Dessine chaussées, bordures, trottoirs, zones piétonnes et marquages à partir des axes de rue de la BD TOPO.
Usage : python creer_chaussees.py DONNEES DOSSIER   (après creer_sol.py)
Sorties : masque.png, canal vert = distance au bord de chaussée (128 = bordure, 16 par mètre, 16 = zone piétonne, 0 = photo) ; marquages.glb"""
import sys, os, io, json, math, struct
import numpy as np
from multiprocessing import Pool
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
P = .5
def effacer_releve(mq, don, mn, P):
    """Dans les quartiers refaits, le relevé 3D de 2023 (terrasses, véhicules) disparaît des rues et des sols piétons."""
    import importlib
    for q, z in cb.QUARTIERS.items():
        f = cb.dq(don, q) + '/sd_place.npy'
        if q == 'bellecour' or not os.path.exists(f): continue
        sd = np.load(f); pb = importlib.import_module('plan_' + q); zone = (sd > -3) | pb.pietons(*sd.shape); a = [int(round((z['photo'][k] - mn[k % 2]) / P)) for k in range(4)]; h, w = a[3] - a[1], a[2] - a[0]
        zone = np.asarray(Image.fromarray(zone.astype(np.uint8)).resize((w, h), Image.NEAREST))[::-1] > 0; r = mq[a[1]:a[3], a[0]:a[2], 0]; zone = zone[:r.shape[0], :r.shape[1]]; r[...] = np.where(zone & (r < 200), 70, r)
    return mq
def lire_sol(dos):
    b = open(dos + '/sol.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); r = []
    for p in J['meshes'][0]['primitives']:
        a = J['accessors'][p['attributes']['POSITION']]; r.append(np.frombuffer(b, '<f4', a['count'] * 3, 28 + n + J['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, 3, 3))
    return np.concatenate(r).astype(float)
def bande(route, mur):
    """Contours adoucis (fermeture 4 m, ouverture 1,2 m), puis distance signée au bord, à 50 cm."""
    e = lambda m: nd.distance_transform_edt(m).astype(np.float32); r = e(e(~route) <= 16) > 16; r = e(~(e(r) > 5)) <= 5; r &= ~mur
    d = np.where(r, e(r) - .5, .5 - e(~r)) * P / 2; h, w = d.shape; return np.clip(nd.gaussian_filter(d, 1.6).reshape(h // 2, 2, w // 2, 2).mean((1, 3)), -30, 30)
def main(don, dos):
    info = json.load(open(dos + '/infos.json')); mn = np.array([info['x0'], info['y0']]); mq = np.asarray(Image.open(dos + '/masque.png')).copy(); H, W = mq.shape[:2]; r = mq[..., 0]
    bat = r > 200; sol = (r > 60) & ~bat; db = nd.distance_transform_edt(~bat) * P; px = lambda q: (np.asarray(q) - mn) / P
    def lire(a, q, d=0):
        i = np.floor(px(q)).astype(int); ok = (i >= 0).all(-1) & (i[..., 0] < W) & (i[..., 1] < H); o = np.full(ok.shape, d, float); o[ok] = a[i[..., 1][ok], i[..., 0][ok]]; return o
    # Axes, recentrés entre les façades quand la rue est bordée des deux côtés
    ch, pi = Image.new('L', (W * 2, H * 2)), Image.new('L', (W, H)); dc, dp = ImageDraw.Draw(ch), ImageDraw.Draw(pi); R = []
    for f in json.load(open(don + '/routes.json', encoding='utf8'))['features']:
        p = f['properties']
        if p['position_par_rapport_au_sol'] != '0' or p['nature'] in ('Sentier', 'Escalier', 'Chemin', 'Bac ou liaison maritime') or p.get('nature_de_la_restriction'): continue
        q = np.array(f['geometry']['coordinates'], float); q = ((cb.ecef(np.radians(q[:, 0]), np.radians(q[:, 1]), cb.ORIG[2]) - cb.O) @ cb.ROT.T)[:, :2]
        if not ((q > mn) & (q < mn + np.array([W, H]) * P)).all(1).any(): continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        if s[-1] < 1: continue
        t = np.linspace(0, s[-1], max(2, int(s[-1] / 2) + 1)); q = np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; n = np.stack([-d[:, 1], d[:, 0]], 1)
        k = np.arange(0, 13, .5); g = [np.where((m := lire(bat, q[:, None] + n[:, None] * k[:, None] * c) > 0).any(1), m.argmax(1) * .5, 99) for c in (1, -1)]
        dec = np.where((g[0] < 50) & (g[1] < 50), np.clip((g[0] - g[1]) / 2, -2.5, 2.5), 0); dec = nd.gaussian_filter1d(dec, 4, mode='nearest'); libre = np.where((g[0] < 50) & (g[1] < 50), g[0] + g[1], 99); c = q + n * dec[:, None]
        pieton = p['acces_vehicule_leger'] != 'Libre'; w = float(p['largeur_de_chaussee'] or 0) or 4.; w = min(max(w, 3.2), max(3., float(np.median(libre)) - 2.6)); R.append(dict(c=c, d=d, w=w, voies=int(p['nombre_de_voies'] or 1), double=p['sens_de_circulation'] == 'Double sens', pieton=pieton, ext=(tuple(np.round(q[0], 1)), tuple(np.round(q[-1], 1)))))
        R[-1]['g'] = g
    # Largeur réelle : les voitures garées indiquent où s'arrête la chaussée, de chaque côté
    A = cKDTree(np.concatenate([s['c'] for s in R])); qui = np.concatenate([np.full(len(s['c']), i) for i, s in enumerate(R)]); rang = np.concatenate([np.arange(len(s['c'])) for s in R])
    for s in R: s['b'] = [np.full(len(s['c']), s['w'] / 2) for _ in (0, 1)]
    for x, y, _, a in np.load(don + '/voitures.npy'):
        e, i = A.query((x, y))
        if e > 10: continue
        s, k = R[qui[i]], rang[i]; n = np.array([-s['d'][k][1], s['d'][k][0]]); t = (np.array([x, y]) - s['c'][k]) @ n; long_ = abs(math.cos(a) * s['d'][k][0] + math.sin(a) * s['d'][k][1]) > .7
        if s['pieton'] or abs(t) > 8.5: continue
        z = slice(max(0, k - 5), k + 6); f = s['b'][0 if t > 0 else 1]; f[z] = np.maximum(f[z], abs(t) + (1.05 if long_ else 2.4))
    for s in R:
        c, d = s['c'], s['d']; n = np.stack([-d[:, 1], d[:, 0]], 1)
        if s['pieton']: dp.line([tuple(a) for a in px(c)], fill=255, width=int((s['w'] + 14) / P), joint='curve'); continue
        o = [nd.gaussian_filter1d(np.minimum(f, np.maximum(s['w'] / 2 * .8, w_ - 1.5)), 4, mode='nearest') for f, w_ in zip(s['b'], s['g'])]
        s['w2'] = float(np.median(o[0] + o[1])); dc.polygon([tuple(a) for a in np.concatenate([px(c + n * o[0][:, None]), px(c - n * o[1][:, None])[::-1]]) * 2], fill=255)
        for k in (0, -1): e = min(o[0][k], o[1][k]) / P * 2; q = px(c[k]) * 2; dc.ellipse([q[0] - e, q[1] - e, q[0] + e, q[1] + e], fill=255)
    route = np.asarray(ch) > 0
    mur = np.kron(db < 1.2, np.ones((2, 2), bool)); n = 4; bo = [H * 2 * i // n // 2 * 2 for i in range(n + 1)]; M = 120
    with Pool(n) as pool: L = pool.starmap(bande, [(route[max(0, a - M):b + M], mur[max(0, a - M):b + M]) for a, b in zip(bo, bo[1:])])
    sd = np.concatenate([x[(a - max(0, a - M)) // 2:][:(b - a) // 2] for x, a, b in zip(L, bo, bo[1:])])
    zone = sol & ((sd > -5) | ((sd > -9) & (db < 4.5))); pieton = sol & ~zone & (np.asarray(pi) > 0) & (db < 9); pieton |= sol & (nd.gaussian_filter((np.asarray(pi) > 0).astype(np.float32), 5) > .5) & (sd < -5) & (db < 14)
    G = np.where(zone, np.clip(128 + sd * 16, 34, 255), 0); G = np.where(pieton, 16, G)
    for _ in range(6): G = np.where(bat & (G == 0), nd.maximum_filter(G, 3), G)  # jusqu'au pied des façades
    ip = [int(round((cb.ZONE_PHOTO[a] - mn[a % 2]) / P)) for a in range(4)]; plan = G.copy()
    photo_ = np.zeros(G.shape, bool)
    if os.path.exists(don + '/place_brute.png'):  # vraie photo sur la place, ses abords et les rues au soleil ; dessin dans les ruelles à l'ombre
        b = np.asarray(Image.open(don + '/place_brute.png')).astype(np.float32).mean(2); h_, w_ = ip[3] - ip[1], ip[2] - ip[0]; b = np.asarray(Image.fromarray(b).resize((w_, h_), Image.BOX))[::-1]; ru = plan[ip[1]:ip[3], ip[0]:ip[2]] > 34
        cl = nd.gaussian_filter(b * ru, 9) / (nd.gaussian_filter(ru.astype(np.float32), 9) + 1e-3) > 84; po = Image.new('L', (w_, h_)); ImageDraw.Draw(po).polygon([((x - cb.ZONE_PHOTO[0]) / P, (y - cb.ZONE_PHOTO[1]) / P) for x, y in ((-319, -345), (-71, -445), (-123, -605), (-415, -525))], fill=255)
        lum = lambda m, k=10: nd.gaussian_filter(m.astype(np.float32), k); ph = ((nd.distance_transform_edt(np.asarray(po) == 0) * P < 17) | cl) & ru; pr = lum(ru); ph = np.where(pr > .02, lum(ph) / (pr + 1e-4) > .5, True) | (np.asarray(po) > 0); photo_[ip[1]:ip[3], ip[0]:ip[2]] = ph; G[photo_] = 0
    for q_, z_ in cb.QUARTIERS.items():
        if q_ != 'bellecour': a_ = [int(round((z_['photo'][a] - mn[a % 2]) / P)) for a in range(4)]; photo_[a_[1]:a_[3], a_[0]:a_[2]] = True
    np.save(don + '/plan_rues.npy', plan[ip[1]:ip[3], ip[0]:ip[2]].astype(np.uint8)); reel = lambda o: bool(photo_[min(H - 1, max(0, int((o[1] - mn[1]) / P))), min(W - 1, max(0, int((o[0] - mn[0]) / P)))])
    mq[..., 1] = G.astype(np.uint8); mq = effacer_releve(mq, don, mn, P); Image.fromarray(mq).save(dos + '/masque.png', optimize=True); print('chaussée', round((sol & (sd > 0)).sum() * P * P / 1e4, 1), 'ha, trottoirs', round((zone & (sd <= 0)).sum() * P * P / 1e4, 1), 'ha, piéton', round(pieton.sum() * P * P / 1e4, 1), 'ha')
    # Altitude exacte sur les triangles du sol
    T = lire_sol(dos); idt = Image.new('I', (W * 2, H * 2)); di = ImageDraw.Draw(idt); q = (T[:, :, :2] - mn) / P * 2
    for i in np.nonzero((q.max(1) > 0).all(1) & (q[:, :, 0].min(1) < W * 2) & (q[:, :, 1].min(1) < H * 2))[0]: di.polygon([tuple(a) for a in q[i]], fill=int(i) + 1)
    idt = np.asarray(idt); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.where(abs(N[:, 2:]) < 1e-6, 1e-6, N[:, 2:])
    def alt(a):
        i, k = np.clip((px(a) * 2).astype(int), 0, [W * 2 - 1, H * 2 - 1]); t = idt[k, i] - 1
        return None if t < 0 else T[t, 0, 2] - (a[0] - T[t, 0, 0]) * N[t, 0] - (a[1] - T[t, 0, 1]) * N[t, 1]
    V, C = [], []; sds = np.where(sol, sd, -9); SD = lambda a: float(lire(sds, np.asarray(a)[None], -9)[0]); R_ = np.random.default_rng(5)
    def quad(o, u, v, L, l, us):
        if reel(o): return
        c = [o + u * L / 2 * a + v * l / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; z = [alt(a) for a in c]
        if None in z or max(z) - min(z) > .5: return
        V.append([(*a, h + .035) for a, h in zip(c, z)]); C.append([(us, L, l)] * 4)
    noeuds = {}
    for i, s in enumerate(R):
        if not s['pieton']:
            for k in (0, 1): noeuds.setdefault(s['ext'][k], []).append((i, k))
    pas, np_ = [], 0
    for no, L in noeuds.items():
        if len(L) < 3: continue
        larg = max(R[i]['w2'] for i, _ in L)
        for i, k in L:
            s = R[i]; n = len(s['c']); 
            if n * 2 < larg + 12: continue
            j = min(n - 2, int((larg / 2 + 4.2) / 2) + 1); j = j if k == 0 else n - 1 - j; o, u = s['c'][j], s['d'][j]; v = np.array([-u[1], u[0]]); b = []
            for sg in (1, -1):
                t = 0
                while t < 9 and SD(o + v * sg * t) > .15: t += .25
                b.append(t)
            if min(b) < 1 or sum(b) > 15 or sum(b) < 2.6 or any(np.hypot(*(o - q)) < 9 for q in pas): continue
            pas.append(o); us = R_.uniform(.0, .55); np_ += 1; m = int((sum(b) - .3) // 1.0); dep = -b[1] + (sum(b) - (m - .5)) / 2 + .25
            for e in range(m): quad(o + v * (dep + e), u, v, 2.8, .5, us)
    pas = np.array(pas); nl = 0
    for s in R:
        if s['pieton'] or s['w'] < 5.4 or s['voies'] < 2: continue
        c, d = s['c'], s['d']; n = s['voies']; us = R_.uniform(.1, .5)
        for vo in range(1, n):
            ec = (vo / n - .5) * s['w']; axe = s['double'] and vo * 2 == n; k = 3
            while k < len(c) - 3:
                o = c[k] + np.array([-d[k][1], d[k][0]]) * ec
                if SD(o) > 1.5 and (not len(pas) or np.hypot(*(pas - o).T).min() > 4.5): quad(o, d[k], np.array([-d[k][1], d[k][0]]), 1.5 if not axe else 3., .12, us); nl += 1
                k += 3
    V, C = np.array(V, np.float32).reshape(-1, 3), np.array(C, np.float32).reshape(-1, 3); l = cb.Lot(); m = len(V) // 4; l.ajouter(V, (np.arange(m)[:, None] * 4 + [0, 1, 2, 0, 2, 3]).ravel(), (0, 0, 1), C, np.tile([[0, 0, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0], [0, 1, 0, 0]], (m, 1)), (0, 0, 0, 0)); cb.glb(dos + '/marquages.glb', [(l, None)]); print(np_, 'passages piétons,', nl, 'lignes de voie')
if __name__ == '__main__': main(*sys.argv[1:3])
