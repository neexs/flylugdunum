"""Remplace voitures et lampadaires fondus par des modèles, là où ils ont été détectés.
Usage : python creer_rues.py DONNEES DOSSIER   (après detecter_rues.py et creer_arbres.py)
Sorties : objets/<case>.glb, objets.json, masque.png complété (rouge 95 = objet de rue)."""
import sys, os, json, math
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb, creer_arbres as ca
PAS = 0.25; CASE = 130.0
TEINTES = [((.60, .61, .62), 26), ((.022, .023, .026), 22), ((.17, .175, .185), 24), ((.36, .37, .385), 12), ((.035, .075, .19), 7), ((.30, .022, .022), 5), ((.09, .12, .10), 4)]
VOITURES = {'citadine': dict(L=3.95, l=1.74, H=1.48, capot=.22, pare=.40, fin=.80, bas=.97), 'berline': dict(L=4.45, l=1.80, H=1.45, capot=.26, pare=.43, fin=.72, bas=.92),
            'suv': dict(L=4.45, l=1.86, H=1.67, capot=.23, pare=.38, fin=.84, bas=.98), 'van': dict(L=5.1, l=1.98, H=2.12, capot=.13, pare=.27, fin=.975, bas=.995)}
class M:
    def __init__(s): s.p = []; s.n = []; s.c = []; s.t = []; s.i = []
    def quad(s, p, n, c, b): k = len(s.p); s.p += list(p); s.n += list(n); s.c += [c] * 4; s.t += [(b, 0)] * 4; s.i += [k, k + 1, k + 2, k, k + 2, k + 3]
    def boite(s, a, b, c, g=0.):
        a, b = np.array(a, float), np.array(b, float)
        for ax in range(3):
            for sg in (0, 1):
                u, v = (ax + 1) % 3, (ax + 2) % 3; q = []
                for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)): e = np.zeros(3); e[ax] = (a, b)[sg][ax]; e[u] = (a, b)[x][u]; e[v] = (a, b)[y][v]; q.append(e)
                n = np.zeros(3); n[ax] = 2 * sg - 1; s.quad(q if sg else q[::-1], [n] * 4, c, g)
    def tube(s, a, b, r1, r2, c, g=0., k=10, bouts=False):
        a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); x = np.cross(d, [.3, .9, .2]); x /= np.linalg.norm(x); y = np.cross(d, x); o = [x * math.cos(2 * math.pi * i / k) + y * math.sin(2 * math.pi * i / k) for i in range(k + 1)]
        for i in range(k):
            s.quad([a + o[i] * r1, a + o[i + 1] * r1, b + o[i + 1] * r2, b + o[i] * r2], [o[i], o[i + 1], o[i + 1], o[i]], c, g)
            if bouts:
                for e, r, m in ((a, r1, -d), (b, r2, d)): s.quad([e, e + o[i] * r, e + o[i + 1] * r, e], [m] * 4, bouts if bouts is not True else c, g)
    def fini(s): return [np.array(s.p, np.float32), np.array(s.n, np.float32), np.array(s.c, np.float32), np.array(s.t, np.float32), np.array(s.i, np.uint32)]

def voiture(nom, teinte):
    V = VOITURES[nom]; L, l, H = V['L'], V['l'] / 2, V['H']; m = M(); van = nom == 'van'; ceint = .98 if not van else 1.12; verre = (.012, .014, .017); noir = (.012, .012, .013)
    X = sorted({0, .012, .045, .11, V['capot'], V['capot'] + .012, (V['capot'] + V['pare']) / 2, V['pare'], V['pare'] + .02, .575, .592, V['fin'] - .02, V['fin'], (V['fin'] + V['bas']) / 2, V['bas'] - .008, V['bas'], .988, 1})
    zb = lambda x: np.interp(x, [0, .012, .045, .11, V['capot'], .5, .9, .97, 1], [.52, .60, .68, .76, .88 if not van else .98, ceint - .04, ceint, ceint - .03, ceint - .16])
    zr = lambda x: max(zb(x), np.interp(x, [V['capot'], V['pare'], (V['pare'] + V['fin']) / 2, V['fin'], V['bas']], [zb(V['capot']), H - .03, H, H - .035, zb(V['bas'])]))
    la = lambda x: l * np.interp(x, [0, .012, .045, .12, .5, .93, .98, 1], [.70, .80, .91, .985, 1, .97, .91, .82])
    P = []
    for x in X:
        w, b, r = la(x), zb(x), zr(x); t = min(1, (r - b) / .3); wr = w * (1 - (.20 if not van else .08) * t)
        P.append([(0, .20), (.86 * w, .20), (.985 * w, .33), (w, .55), (.965 * w, b), (wr * (1 - .0 * t), b + (r - b) * .86), (wr * .82, r - .005), (0, r + .025 * (1 if t > 0 else 1))])
    P = np.array([[((.5 - X[i]) * L, y, z) for y, z in p] for i, p in enumerate(P)]); nn, k = P.shape[:2]
    a = np.gradient(P, axis=0); b = np.gradient(P, axis=1); N = np.cross(b, a); N[:, -1, 1] = 0; N[:, 0, 1] = 0; N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; N[..., 0][:1] = .8; N[..., 0][-1:] = -.8
    for i in range(nn - 1):
        xm = (X[i] + X[i + 1]) / 2; mont = X[i + 1] - X[i] < .021; hab = zr(xm) - zb(xm) > .10
        for j in range(k - 1):
            c, g = teinte, .5
            if j == 0: c, g = noir, 0
            elif j == 1: c, g = tuple(q * .5 for q in teinte), .2
            elif j == 4 and hab and not mont and not (van and xm > .62): c, g = verre, 1.
            elif j in (5, 6) and (V['capot'] < xm < V['pare'] or (V['fin'] < xm < V['bas'] and not van)): c, g = verre, 1.
            for sg in (1, -1):
                q = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]; e = [N[i, j], N[i + 1, j], N[i + 1, j + 1], N[i, j + 1]]; f = np.array([1, sg, 1]); q = [v * f for v in q]; e = [v * f for v in e]
                m.quad(q if sg > 0 else q[::-1], e if sg > 0 else e[::-1], c, g)
    R = .315 if not van else .34
    for xr in (.5 - .175, .5 - .805):
        for sg in (1, -1):
            m.tube((xr * L, sg * (l - .03), R + .02), (xr * L, sg * (l + .004), R + .02), R + .055, R + .05, noir, 0, 12, noir); m.tube((xr * L, sg * (l - .16), R), (xr * L, sg * (l + .012), R), R, R, (.016, .016, .017), 0, 12, (.02, .02, .021)); m.tube((xr * L, sg * (l - .1), R), (xr * L, sg * (l + .018), R), R * .62, R * .58, (.33, .34, .35), .4, 10, (.30, .31, .32))
    for sg in (1, -1):
        y = sorted((sg * l * .50, sg * l * .80)); m.boite((L * .474, y[0], .60), (L * .492, y[1], .72), (.62, .64, .66), .7); m.boite((-L * .495, y[0], .70), (-L * .478, y[1], .86), (.26, .012, .010), .5)
        y = sorted((sg * l * .98, sg * (l + .13))); m.boite((L * (.5 - V['pare']) + .22, y[0], ceint - .02), (L * (.5 - V['pare']) + .36, y[1], ceint + .13), teinte, .4)
    m.boite((L * .488, -.26, .38), (L * .5, .26, .48), (.6, .6, .58)); m.boite((-L * .5, -.26, .52), (-L * .49, .26, .63), (.6, .6, .58)); m.boite((L * .47, -l * .5, .34), (L * .4935, l * .5, .52), noir, .1)
    return m.fini()
def lampadaire(genre):
    m = M(); g = (.055, .062, .066); tete = (.62, .60, .52)
    if genre == 'mat':
        m.tube((0, 0, 0), (0, 0, .9), .10, .085, g, .2, 10); m.tube((0, 0, .9), (0, 0, 7.4), .075, .05, g, .2, 10); p = [(0, 0, 7.4), (.25, 0, 7.85), (.8, 0, 8.1), (1.5, 0, 8.15)]
        for a, b in zip(p, p[1:]): m.tube(a, b, .045, .04, g, .2, 8)
        m.boite((1.3, -.15, 8.10), (2.0, .15, 8.22), g, .3); m.boite((1.38, -.11, 8.085), (1.92, .11, 8.10), tete, .3)
    else:
        m.tube((0, 0, 0), (0, 0, .7), .14, .09, g, .2, 10); m.tube((0, 0, .7), (0, 0, 3.7), .06, .045, g, .2, 10); m.tube((0, 0, 3.7), (0, 0, 3.8), .13, .16, g, .2, 8, True); m.tube((0, 0, 3.8), (0, 0, 4.25), .14, .23, tete, .5, 6); m.tube((0, 0, 4.25), (0, 0, 4.5), .26, .05, g, .3, 6, True); m.tube((0, 0, 4.5), (0, 0, 4.66), .03, .01, g, .2, 6)
    return m.fini()

def niveau(h, ok):
    """Niveau local de la chaussée : moyenne des pixels de rue, dont on écarte peu à peu ce qui dépasse."""
    m = None
    for k, tol in enumerate((None, .12, .10, .12, .15)):
        w = ok if m is None else ok & (h < m + tol) & (h > m - .8); w = w.astype(np.float32); s = 12 if k < 4 else 7
        a, b = nd.gaussian_filter(h * w, s, truncate=2.5), nd.gaussian_filter(w, s, truncate=2.5); n = a / np.maximum(b, 1e-6); m = n if m is None else np.where(b > 1e-3, n, m)
    return m.astype(np.float32)
def voiture_loin(nom, teinte):
    V = VOITURES[nom]; L, l, H = V['L'], V['l'] / 2, V['H']; m = M(); b = .92 if nom != 'van' else 1.1; m.boite((-L / 2, -l, .25), (L / 2, l, b), teinte, .4)
    x0, x1 = (.5 - V['capot'] - .06) * L, (.5 - V['bas']) * L; X0, X1 = (.5 - V['pare']) * L, (.5 - V['fin']) * L; w = l * .82; v = (.014, .016, .02)
    p = lambda x, y, z: np.array([x, y, z])
    m.quad([p(X1, -w, H), p(X0, -w, H), p(X0, w, H), p(X1, w, H)], [p(0, 0, 1)] * 4, teinte, .4); m.quad([p(X0, -w, H), p(x0, -l, b), p(x0, l, b), p(X0, w, H)], [p(.6, 0, .8)] * 4, v, .8); m.quad([p(x1, -l, b), p(X1, -w, H), p(X1, w, H), p(x1, l, b)], [p(-.8, 0, .6)] * 4, teinte if nom == 'van' else v, .6)
    for s in (1, -1): q = [p(x1, s * l, b), p(x0, s * l, b), p(X0, s * w, H), p(X1, s * w, H)]; m.quad(q if s < 0 else q[::-1], [p(0, s, .2)] * 4, teinte if nom == 'van' else v, .6)
    return m.fini()
def ecrire_modeles(chemin, mod):
    """Tous les modèles dans un seul fichier, partagé par toutes les cases."""
    o, T = bytearray(), {}
    for k, g in mod.items():
        T[k] = []
        for a, ty, ct in zip(g, ('VEC3', 'VEC3', 'VEC3', 'VEC2', 'SCALAR'), (5126,) * 4 + (5125,)):
            o += b'\0' * (-len(o) % 4); T[k].append((len(o), a.nbytes, len(a), ty, ct, a.min(0).tolist() if ty == 'VEC3' else None, a.max(0).tolist() if ty == 'VEC3' else None)); o += a.tobytes()
    open(chemin, 'wb').write(o); return T, len(o)
def ecrire_case(chemin, uri, T, taille, G):
    J = {'asset': {'version': '2.0'}, 'extensionsUsed': ['EXT_mesh_gpu_instancing'], 'extensionsRequired': ['EXT_mesh_gpu_instancing'], 'scene': 0, 'scenes': [{'nodes': list(range(len(G)))}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'materials': [{'pbrMetallicRoughness': {'metallicFactor': 0}, 'doubleSided': True}]}; B = bytearray()
    def acc(v, n, ty, ct, mi=None, ma=None):
        J['bufferViews'].append(v); d = {'bufferView': len(J['bufferViews']) - 1, 'componentType': ct, 'count': n, 'type': ty}
        if mi is not None: d['min'] = mi; d['max'] = ma
        J['accessors'].append(d); return len(J['accessors']) - 1
    def inst(a, ty): a = np.array(a, np.float32); o = len(B); B.extend(a.tobytes()); return acc({'buffer': 0, 'byteOffset': o, 'byteLength': a.nbytes}, len(a), ty, 5126, a.min(0).tolist(), a.max(0).tolist())
    for k, L in G.items():
        r = [acc({'buffer': 1, 'byteOffset': o, 'byteLength': n, 'target': 34963 if ty == 'SCALAR' else 34962}, c, ty, ct, mi, ma) for o, n, c, ty, ct, mi, ma in T[k]]
        J['meshes'].append({'primitives': [{'attributes': dict(zip(('POSITION', 'NORMAL', 'COLOR_0', 'TEXCOORD_0'), r)), 'indices': r[4], 'material': 0}]})
        J['nodes'].append({'mesh': len(J['meshes']) - 1, 'extensions': {'EXT_mesh_gpu_instancing': {'attributes': {'TRANSLATION': inst([i[0] for i in L], 'VEC3'), 'ROTATION': inst([(0, 0, math.sin(i[1] / 2), math.cos(i[1] / 2)) for i in L], 'VEC4')}}}})
    import struct
    J['buffers'] = [{'byteLength': len(B)}, {'byteLength': taille, 'uri': uri}]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); open(chemin, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B))

def main(don, dos):
    info = json.load(open(dos + '/infos.json')); mn = np.array([info['x0'], info['y0']]); d = np.load(don + '/objets_rue.npz'); z = d['z'].astype(np.float32); H, W = z.shape
    ext = lambda a: np.pad(a[:H, :W], ((0, max(0, H - a.shape[0])), (0, max(0, W - a.shape[1]))), 'edge')
    rue = ext(np.kron(d['rue'], np.ones((2, 2), bool))); alt = ext(np.kron(np.load(don + '/altitude_sol.npy'), np.ones((4, 4), np.float32))); mq = np.asarray(Image.open(dos + '/masque_arbres.png')).copy(); g2 = ext(np.kron(mq[..., 0], np.ones((2, 2), np.uint8)))
    trou = z < -90; z = np.where(trou, nd.maximum_filter(z, 3), z); h = np.where((z > -90) & (alt > -900), z - alt, 0); h = nd.uniform_filter(np.clip(h, -3, 30), 3)
    lib = rue & (g2 < 100) & (alt > -900); fond = niveau(h, rue & (g2 < 200) & (alt > -900) & (h < 3)); t = np.clip(h - fond, 0, 30)
    # Axes des rues, pour aligner les voitures
    S, D = [], []
    for f in json.load(open(don + '/routes.json'))['features']:
        if f['properties']['position_par_rapport_au_sol'] != '0': continue
        q = np.array(f['geometry']['coordinates'], float); q = ((cb.ecef(np.radians(q[:, 0]), np.radians(q[:, 1]), cb.ORIG[2]) - cb.O) @ cb.ROT.T)[:, :2]
        for a, b in zip(q, q[1:]):
            l = np.linalg.norm(b - a)
            if l > .5: k = np.arange(0, l, 1.); S.append(a + (b - a) / l * k[:, None]); D.append(np.tile((b - a) / l, (len(k), 1)))
    S, D = np.concatenate(S), np.concatenate(D); arbre = cKDTree(S)
    # Voitures : bosses de 0,6 à 2,7 m, puis placement glouton sans recouvrement
    auto = lib & (t > .38) & (t < 2.6) & (h < 3.2); auto = nd.binary_opening(auto, np.ones((4, 4))); mur = h > 3; lab, n = nd.label(auto); sl = nd.find_objects(lab); liss = nd.gaussian_filter(np.where(auto, t, 0), 3); V = []; garde = np.zeros((H, W), bool)
    aire = np.bincount(lab.ravel()); pic = (liss == nd.maximum_filter(liss, 7)) & auto & (liss > .33)
    pris = np.zeros((H, W), bool); yy, xx = np.nonzero(pic); ordre = np.argsort(-liss[yy, xx]); R = np.random.default_rng(3); poids = np.array([w for _, w in TEINTES], float); poids /= poids.sum()
    gx, gy = np.meshgrid(np.arange(-12, 13), np.arange(-12, 13)); loc = np.stack([gx, gy], -1) * PAS
    for k in ordre:
        y, x = yy[k], xx[k]
        if aire[lab[y, x]] < 45 or y < 14 or x < 14 or y > H - 15 or x > W - 15: continue
        p = mn + (np.array([x, y]) + .5) * PAS; dist, i = arbre.query(p); e = D[i]; w = liss[y - 12:y + 13, x - 12:x + 13] * (lab[y - 12:y + 13, x - 12:x + 13] == lab[y, x]); best = None
        for perp in (0, 1):
            a = np.array([-e[1], e[0]]) if perp else e; b = np.array([-a[1], a[0]])
            for da, db in [(i * .5, j * .4) for i in range(-3, 4) for j in (-1, 0, 1)]:
                u, v = loc @ a - da, loc @ b - db; r = (np.abs(u) < 2.05) & (np.abs(v) < .85); bord = (np.abs(u) < 2.3) & (np.abs(v) > 1.05) & (np.abs(v) < 1.4); s = w[r].mean() - .55 * w[bord].mean() - .10 * perp - .03 * abs(da)
                if best is None or s > best[0]: best = (s, a, a * da + b * db, r)
        s, a, dep, r = best; c = p + dep; zone = pris[y - 12:y + 13, x - 12:x + 13]
        tt = t[y - 12:y + 13, x - 12:x + 13][r]; mm = mur[y - 12:y + 13, x - 12:x + 13]
        if (w[r] > .27).mean() < .60 or zone[r].mean() > .06 or mm[r].mean() > .03 or tt.std() > .52 or (np.percentile(tt, 85) > 1.7 and (tt > 1.2).mean() < .62): continue
        zone |= r; hh = np.percentile(t[y - 12:y + 13, x - 12:x + 13][r], 85); nom = 'van' if hh > 1.85 else 'suv' if hh > 1.45 and R.random() < .6 else ['citadine', 'berline', 'suv'][R.choice(3, p=[.5, .32, .18])]
        cx, cy = ((c - mn) / PAS).astype(int); sens = a if R.random() < .5 or dist < 1 else (a if a @ e * np.sign(np.cross(np.append(e, 0), np.append(p - S[i], 0))[2]) < 0 else -a)
        V.append((nom, int(R.choice(len(TEINTES), p=poids)) if nom != 'van' or R.random() < .4 else 0, (c[0], c[1], float(alt[cy, cx] + fond[cy, cx]) + .01), math.atan2(sens[1], sens[0]) + R.normal(0, .015)))
    fp = don + '/voitures_place.npy'  # autour de Bellecour : véhicules relevés sur la photo du sol, à leur vraie couleur
    if os.path.exists(fp):
        a0, b0, a1, b1 = cb.ZONE_PHOTO; V = [v for v in V if not (a0 < v[2][0] < a1 and b0 < v[2][1] < b1)]; T_ = np.power(np.array([t for t, _ in TEINTES]), 1 / 2.2) * 255
        for x, y, a, lo, la, *c in np.load(fp):
            i, j = ((np.array([x, y]) - mn) / PAS).astype(int); V.append(('van' if lo > 4.95 else 'suv' if la > 1.95 else 'berline' if lo > 4.3 else 'citadine', int(np.argmin(((T_ - c) ** 2).sum(1))), (x, y, float(alt[j, i]) - .1), a))
    gros = np.isin(lab, np.nonzero((aire > 24) & (aire < 1100))[0][1:] if aire[0] else []); garde |= gros | pris
    # Poteaux : pics étroits et hauts, loin des murs
    fin = h - nd.grey_opening(h, size=(9, 9)); loin = nd.distance_transform_edt(g2 < 200) > 6; pot = lib & loin & (fin > 1.4); lp, n = nd.label(pot, np.ones((3, 3))); ap = np.bincount(lp.ravel()); mx = nd.maximum(h, lp, np.arange(n + 1)); ce = nd.center_of_mass(pot, lp, np.arange(1, n + 1)); P = []
    for k, (y, x) in enumerate(ce, 1):
        if not 3 <= ap[k] <= 60 or not 2.6 < mx[k] < 13 or pris[int(y) - 3:int(y) + 4, int(x) - 3:int(x) + 4].any(): continue
        p = mn + (np.array([x, y]) + .5) * PAS
        if P and min(np.hypot(*(p - q[1][:2])) for q in P[-400:]) < 7: continue
        dist, i = arbre.query(p); v = S[i] - p; P.append(('mat' if mx[k] > 5.2 else 'lanterne', (p[0], p[1], float(alt[int(y), int(x)] + fond[int(y), int(x)])), math.atan2(v[1], v[0])))
    garde |= np.isin(lp, [k for k in range(1, n + 1) if ap[k] <= 90 and 1.5 < mx[k] < 14]); vus = len(P)
    # Complément : un lampadaire tous les 28 m environ là où rien n'a été vu
    A = [q[1][:2] for q in P]; T = cKDTree(np.array(A)) if A else None; mis = []
    for i in range(0, len(S), 9):
        for cote in (1, -1):
            b = np.array([-D[i][1], D[i][0]]) * cote; p = S[i] + b * 4.6; x, y = ((p - mn) / PAS).astype(int)
            if not (8 < y < H - 8 and 8 < x < W - 8) or not lib[y, x] or not loin[y, x] or garde[y - 3:y + 4, x - 3:x + 4].any() or arbre.query(p)[0] < 3.6 or h[y, x] > 1: continue
            if (T and T.query(p)[0] < 27) or (mis and min(np.hypot(*(p - q)) for q in mis[-900:]) < 28): continue
            mis.append(p); P.append(('mat', (p[0], p[1], float(alt[y, x] + fond[y, x])), math.atan2(-b[1], -b[0]))); break
    fs = don + '/sd_place.npy'
    if os.path.exists(fs):  # autour de Bellecour, aucun lampadaire sur la chaussée
        import creer_relief_sol as rs
        SD = rs.lecteur(np.load(fs)); dz = lambda q: a0 + 2 < q[0] < a1 - 2 and b0 + 2 < q[1] < b1 - 2; P = [(g_, (*rs.ecarter(q, SD, .7), q[2]), a_) if dz(q) else (g_, q, a_) for g_, q, a_ in P]
    fo = don + '/osm_bellecour.json'
    if os.path.exists(fo):  # autour de Bellecour : lampadaires de la carte récente ; ceux de la place sont posés par creer_mobilier.py
        import plan_bellecour as pb, creer_mobilier as cm
        vus_ = [q for q in P if dz(q[1]) and not cm.rs_place(((q[1][0] - a0) * 10, (b1 - q[1][1]) * 10))]; P = [q for q in P if not dz(q[1])]; lam = []
        for o_ in pb.carte(don)['objets']:
            if o_.get('highway') != 'street_lamp': continue
            q = rs.w_px(o_['p']); hh = float((o_.get('height') or o_.get('est_height') or '6').split()[0]); x, y = np.clip(((q - mn) / PAS).astype(int), 0, [W - 1, H - 1])
            if not dz(q): continue
            q = rs.ecarter(q, SD, .7); z_ = float(alt[y, x]); g = np.array([SD(q + [1, 0])[0] - SD(q - [1, 0])[0], SD(q + [0, 1])[0] - SD(q - [0, 1])[0]])
            if hh > 11 or (hh <= 5 and cm.rs_place(o_['p'])): lam.append([*q, z_, 14.2 if hh > 11 else 4.3])
            else: P.append(('mat', (*q, z_), math.atan2(g[1], g[0])))
        for p_ in pb.LAMPES_PHOTO: q = rs.ecarter(rs.w_px(p_), SD, .7); x, y = ((q - mn) / PAS).astype(int); g = np.array([SD(q + [1, 0])[0] - SD(q - [1, 0])[0], SD(q + [0, 1])[0] - SD(q - [0, 1])[0]]); P.append(('mat', (*q, float(alt[y, x])), math.atan2(g[1], g[0])))
        la_ = [q[1][:2] for q in P if dz(q[1])] + [l[:2] for l in lam]
        for q in vus_:  # poteaux vus dans le relevé 3D mais absents de la carte
            if min(np.hypot(q[1][0] - l[0], q[1][1] - l[1]) for l in la_) > 19: P.append(('mat', *q[1:])); la_.append(q[1][:2])
        import importlib
        for q_ in [k for k in cb.QUARTIERS if k != 'bellecour']:  # autres quartiers refaits : lampadaires de la carte
            if not os.path.exists(cb.dq(don, q_) + '/sd_place.npy'): continue
            c0, e0, c1, e1 = cb.QUARTIERS[q_]['photo']; S2, Z2 = np.load(cb.dq(don, q_) + '/sd_place.npy'), np.load(cb.dq(don, q_) + '/sol_place.npy'); ici = lambda q: c0 + 1 < q[0] < c1 - 1 and e0 + 1 < q[1] < e1 - 1; anciens_ = [q for q in P if ici(q[1])]; P = [q for q in P if not ici(q[1])]; k_ = lambda q: (min(S2.shape[0] - 4, max(3, int((e1 - q[1]) * 5))), min(S2.shape[1] - 4, max(3, int((q[0] - c0) * 5)))); pos_ = []
            def poser_(q, h):
                q = np.array(q[:2], float)
                for _ in range(10):
                    k, l = k_(q); g = np.array([S2[k, l + 3] - S2[k, l - 3], S2[k - 3, l] - S2[k + 3, l]]); g = g / (np.linalg.norm(g) + 1e-6)
                    if S2[k, l] <= -.7: break
                    q = q - g * .4
                k, l = k_(q); pos_.append(q)
                if h <= 5: lam.append([*q, float(Z2[k, l]), 4.3])
                else: P.append(('mat', (*q, float(Z2[k, l]) - .12), math.atan2(g[1], g[0])))
            for o_ in importlib.import_module('plan_' + q_).carte(don)['objets']:
                hh = float((o_.get('height') or o_.get('est_height') or '6').split()[0]); q = (c0 + o_['p'][0] / 10, e1 - o_['p'][1] / 10)
                if o_.get('highway') == 'street_lamp' and hh > 2.5 and ici(q): poser_(q, hh)
            for q in anciens_:
                if not pos_ or min(np.hypot(*(np.array(q[1][:2]) - p_)) for p_ in pos_) > 19: poser_(q[1], 8)
            print(q_, ':', len(pos_), 'lampadaires')
        toutes = P; np.save(don + '/lampes_carte.npy', np.array(lam)); print(len(lam), 'lampadaires de place,', sum(dz(q[1]) for q in P), 'mâts de rue')
    elif os.path.exists(fp):  # sur la place, les lampadaires sont des globes (creer_mobilier.py)
        from PIL import ImageDraw
        po = Image.new('L', (W, H)); ImageDraw.Draw(po).polygon([tuple((np.array(q) - mn) / PAS) for q in ((-325, -338), (-60, -440), (-115, -612), (-425, -528))], fill=1); po = np.asarray(po); d_ = lambda q: bool(po[int((q[1][1] - mn[1]) / PAS), int((q[1][0] - mn[0]) / PAS)]); np.save(don + '/lampes_place.npy', np.array([q[1] for q in P if d_(q)])); toutes = P; P = [q for q in P if not d_(q)]
    else: toutes = P
    V = []  # aucun véhicule dans le jeu ; la détection reste utile pour effacer ceux du relevé
    print(len(V), 'voitures', {k: sum(v[0] == k for v in V) for k in VOITURES}, '|', vus, 'poteaux repérés,', len(mis), 'ajoutés')
    mod = {(k, c): voiture(k, TEINTES[c][0]) for k in VOITURES for c in range(len(TEINTES))} if V else {}; mod.update({k: lampadaire(k) for k in ('mat', 'lanterne')})
    T1, n1 = ecrire_modeles(dos + '/modeles.bin', mod); loinV = {}
    for v in V: loinV.setdefault((v[0], v[1]), []).append((v[2], v[3]))
    if V: T2, n2 = ecrire_modeles(dos + '/modeles_loin.bin', {k: voiture_loin(k[0], TEINTES[k[1]][0]) for k in loinV}); ecrire_case(dos + '/objets_loin.glb', 'modeles_loin.bin', T2, n2, loinV)
    cases = {}
    for v in V: cases.setdefault((int(v[2][0] // CASE), int(v[2][1] // CASE)), {}).setdefault((v[0], v[1]), []).append((v[2], v[3], (1, 1, 1)))
    for q in P: cases.setdefault((int(q[1][0] // CASE), int(q[1][1] // CASE)), {}).setdefault(q[0], []).append((q[1], q[2], (1, 1, 1)))
    os.makedirs(dos + '/objets', exist_ok=True); [os.remove(dos + '/objets/' + n) for n in os.listdir(dos + '/objets') if n.endswith('.glb')]
    for (i, j), G in cases.items(): ecrire_case(f'{dos}/objets/{i}_{j}.glb', '../modeles.bin', T1, n1, G)
    json.dump({'taille': CASE, 'cases': [[i, j] for i, j in cases]}, open(dos + '/objets.json', 'w'))
    garde = nd.binary_dilation(garde, np.ones((3, 3)), 2)[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2).any((1, 3)); r = mq[..., 0]; r[:H // 2, :W // 2] = np.where(garde[:r.shape[0], :r.shape[1]] & (r[:H // 2, :W // 2] < 90), 95, r[:H // 2, :W // 2]); Image.fromarray(mq).save(dos + '/masque_rues.png', optimize=True)
    L_ = [[*q[1], 8.1 if q[0] == 'mat' else 4.1] for q in toutes] + (lam if os.path.exists(fo) else []); np.save(don + '/lampes.npy', np.array(L_))
    np.save(don + '/voitures.npy', np.array([[*v[2], v[3]] for v in V]))
if __name__ == '__main__': main(*sys.argv[1:3])
