"""Mobilier, bassins et caténaires d'un quartier autre que Bellecour, d'après la carte récente et son plan.
Usage : QUARTIER=republique python mobilier_quartier.py DONNEES DOSSIER   (après creer_relief_sol.py)   ->  mobilier_<quartier>.glb, modeles_mobilier_<quartier>.bin"""
import sys, os, math, importlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb, creer_rues as cr, modeles_rue as mr, creer_mobilier as cm, creer_relief_sol as rs
import mapbox_earcut as earcut
pb = importlib.import_module('plan_' + cb.Q); X0, Y0, X1, Y1 = cb.ZONE_PHOTO; w = rs.w_px
def cables(alt):
    """Trolleybus : deux fils par voie à 5,60 m, tenus par des haubans tendus entre les façades."""
    m = cr.M(); N = (.018, .019, .021); o = w(pb.CABLES[0][0]); zo = float(alt(o)); P = lambda q, h: (*(q - o), float(alt(q)) - zo + h)
    def ligne(L, h, dec, r, pas=6.):
        q = np.array([w(p) for p in L]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, s[-1], max(2, int(s[-1] / pas))); c = np.stack([np.interp(t, s, q[:, i]) for i in (0, 1)], 1); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); c = c + np.stack([-d[:, 1], d[:, 0]], 1) * dec
        z = np.array([float(alt(k)) for k in c]); z = np.interp(t, t[::4] if len(t) > 8 else t, z[::4] if len(t) > 8 else z) - zo + h
        for i in range(len(c) - 1): m.tube((*(c[i] - o), z[i]), (*(c[i + 1] - o), z[i + 1]), r, r, N, .2, 4)
    for L in pb.CABLES:
        for dec in (-.3, .3): ligne(L, 5.6, dec, .016)
    for a, b in pb.HAUBANS:  # câble en légère flèche, isolateurs au droit des fils
        A, B = w(a), w(b); n = 8; f = [A + (B - A) * i / n for i in range(n + 1)]; za, zb = float(alt(A)), float(alt(B)); h = lambda i: 7.6 - 1.55 * (1 - (2 * i / n - 1) ** 2)
        for i in range(n): m.tube((*(f[i] - o), za + (zb - za) * i / n - zo + h(i)), (*(f[i + 1] - o), za + (zb - za) * (i + 1) / n - zo + h(i + 1)), .010, .010, N, .2, 4)
        for q, z in ((A, za), (B, zb)): m.boite((*(q - o - .07), z - zo + 7.5), (*(q - o + .07), z - zo + 7.7), (.10, .10, .10), .2)
    return m.fini(), (*o, zo)
def bassins(alt):
    m = cr.M(); o = w(pb.BASSINS[0][0]); zo = float(alt(o)); PI = (.44, .42, .37)
    for L in pb.BASSINS:
        q = np.array([w(p) for p in L]); z = max(float(alt(p)) for p in q) - zo; ce = q.mean(0)
        for a, b, c in earcut.triangulate_float64(q, np.array([len(q)], np.uint32)).reshape(-1, 3): m.quad([np.array([*(q[k] - o), z + .20]) for k in (a, b, c, c)], [np.array([0, 0, 1.])] * 4, (.050, .070, .062), 1.)
        for a, b in zip(q, np.roll(q, -1, 0)):
            u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); n = n if n @ (a - ce) > 0 else -n; F = lambda e0, h0, e1, h1: [np.array([*(p + n * e - o), z + h]) for p, e, h in ((a, e0, h0), (b, e0, h0), (b, e1, h1), (a, e1, h1))]
            for e0, h0, e1, h1, nn in ((0, .12, 0, .34, -n), (0, .34, .50, .34, None), (.50, .34, .50, -.3, n)): m.quad(F(e0, h0, e1, h1), [np.array([0, 0, 1.]) if nn is None else np.array([*nn, 0])] * 4, PI, .08)
            if np.linalg.norm(b - a) > 25:  # jets courbes des grands côtés, comme sur la photo
                for s in np.arange(1.2, np.linalg.norm(b - a) - 1, 1.55):
                    p0 = a + u * s; g = [(p0 - n * (.3 + 6.2 * t), z + .35 + 4 * 1.55 * t * (1 - t)) for t in np.linspace(0, 1, 9)]
                    for i, ((p, h0), (r, h1)) in enumerate(zip(g, g[1:])): m.tube((*(p - o), h0), (*(r - o), h1), .016 + .004 * i, .020 + .004 * i, (.42, .47, .49), .8, 5)
    return m.fini(), (*o, zo)
def main(don, dos):
    ZR = np.load(cb.dq(don) + '/sol_place.npy'); SD = rs.lecteur(np.load(cb.dq(don) + '/sd_place.npy')); PA = np.load(cb.dq(don) + '/passages.npy').reshape(-1, 6)
    alt = lambda q: float(ZR[int(np.clip((Y1 - q[1]) * 5, 0, ZR.shape[0] - 1)), int(np.clip((q[0] - X0) * 5, 0, ZR.shape[1] - 1))]) - .12
    from PIL import Image, ImageDraw
    ex = Image.new('L', (int((X1 - X0) * 10), int((Y1 - Y0) * 10))); de = ImageDraw.Draw(ex)
    for t in pb.BASSINS: de.polygon(t, fill=1)
    for a, b, l, _ in rs.ESCALIERS: de.line([a, b], fill=1, width=int(l * 10 + 6))
    H, W = ZR.shape; pi = pb.pietons(H, W); libre = lambda p: 8 < p[0] < ex.width - 8 and 8 < p[1] < ex.height - 8 and not ex.getpixel((int(p[0]), int(p[1])))
    A = np.array(pb.AXE, float)
    def axe(p):  # sens de la rue au plus près
        i = min(range(len(A) - 1), key=lambda i: abs((A[i, 1] + A[i + 1, 1]) / 2 - p[1])); d = A[i + 1] - A[i]; return math.atan2(-d[1], d[0])
    G = {}
    def met(k, p, a, marge=.55):
        if not libre(p): return
        q = rs.ecarter(w(p), SD, marge); G.setdefault(k, []).append(((*q, alt(q)), a))
    for o in pb.carte(don)['objets']:
        p = o['p']; v = lambda k, d='': o.get(k, d); h = float((v('height') or v('est_height') or '0').split()[0].replace(',', '.')); t = axe(p); cote = t - math.pi / 2 if p[0] > np.interp(p[1], A[:, 1], A[:, 0]) else t + math.pi / 2
        if v('barrier') == 'block': met('cube', p, t)
        elif v('amenity') == 'bench': met('banc', p, t, .9)
        elif v('amenity') == 'waste_basket': met('corbeille', p, t)
        elif v('barrier') == 'bollard': met('potelet', p, 0, .35)
        elif v('highway') == 'street_lamp' and 2.5 < h <= 5: met('globe', p, 0, .7)
        elif v('highway') == 'bus_stop' and v('shelter') == 'yes': met('abribus', p, cote + math.pi, 1.7)
        elif v('advertising') == 'column': met('morris', p, 0, 1.4)
        elif v('advertising') == 'poster_box': met('sucette', p, t, .7)
        elif v('advertising') == 'totem': met('totem', p, cote, .7)
        elif v('amenity') == 'bicycle_rental': met('velov', p, t - math.pi / 2, 1.6)
        elif v('amenity') == 'bicycle_parking' and v('bicycle_parking') in ('stands', 'safe_loops'): met('arceaux', p, t + math.pi / 2, 1.)
        elif v('man_made') == 'street_cabinet': met('armoire', p, cote, .6)
        elif v('amenity') == 'clock': met('horloge', p, .3, .7)
        elif v('amenity') == 'drinking_water': met('fontaine', p, 1.)
    R = np.random.default_rng(5)
    for c, a, b, n in pb.TERRASSES:
        for i in range(n):
            for r in range(2): d = np.subtract(b, a) / np.hypot(*np.subtract(b, a)); p = np.add(a, np.subtract(b, a) * (i + .5) / n) + np.array([-d[1], d[0]]) * 27 * r + R.normal(0, 2, 2); met('table_' + c, tuple(p), R.uniform(0, 6.28), 1.8)
    for c in ((900, 5450), (1110, 5100), (1010, 3400)):
        for _ in range(12): met('pigeon', tuple(np.add(c, R.normal(0, 20, 2))), R.uniform(0, 6.28))
    mod = {k: (mr.MODELES[k] if k in mr.MODELES else getattr(cm, k))() for k in G}
    if getattr(pb, 'BASSINS', None): mod['bassins'], pos = bassins(alt); G['bassins'] = [(pos, 0.)]
    if getattr(pb, 'CABLES', None):  # à part : trop fins pour porter une ombre nette
        c_, pos = cables(alt); b = cb.nq('modeles_cables.bin'); T, n = cr.ecrire_modeles(dos + '/' + b, {'cables': c_}); cr.ecrire_case(dos + '/' + cb.nq('cables.glb'), b, T, n, {'cables': [(pos, 0.)]})
    b = cb.nq('modeles_mobilier.bin'); T, n = cr.ecrire_modeles(dos + '/' + b, mod); cr.ecrire_case(dos + '/' + cb.nq('mobilier.glb'), b, T, n, G); print({k: len(v) for k, v in G.items()}, round(n / 1e6, 1), 'Mo')
if __name__ == '__main__': main(*sys.argv[1:3])
