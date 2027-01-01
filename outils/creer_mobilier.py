"""Mobilier réel de Bellecour, placé d'après la photo aérienne 2018 (pixels de donnees/place_brute.png, 10 par mètre).
Usage : python creer_mobilier.py DONNEES DOSSIER   ->  mobilier.glb, modeles_mobilier.bin"""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb, creer_rues as cr, modeles_rue as mr, plan_bellecour as pb, vie_de_rue as vr
PIERRE, FER, BOIS, VERT, BLANC, ROUGE, VERRE = (.50, .46, .38), (.025, .035, .032), (.030, .075, .045), (.045, .085, .025), (.70, .70, .68), (.42, .012, .016), (.10, .13, .14)
# Contours lus sur la photo : chaque liste est une ligne de murets ou de garde-corps
MURETS = [[(2712, 2020), (2895, 2095)], [(2712, 2020), (2684, 2096)], [(2645, 2186), (2622, 2250), (2652, 2262)], [(2895, 2095), (2868, 2160), (2890, 2168), (2917, 2112)], [(2775, 2310), (2806, 2322), (2835, 2330), (2857, 2268), (2838, 2262), (2816, 2322)],
          [(2370, 1552), (2465, 1588), (2458, 1604), (2366, 1570), (2370, 1552)], [(1730, 1318), (1744, 1335), (1764, 1347), (1840, 1352), (1893, 1361), (1877, 1396)], [(1843, 1482), (1826, 1510), (1806, 1534), (1782, 1560), (1758, 1580), (1735, 1595), (1712, 1603)], [(1656, 1481), (1674, 1499), (1686, 1521), (1693, 1550), (1695, 1590)], [(1515, 2045), (1530, 2068), (1543, 2106)]]
RAMBARDES = [[(4180, 1940), (4380, 2005)]]
METRO = [(4125, 1912, .3), (4205, 1945, .8), (3912, 2232, -.5), (3950, 2308, .5)]
JARDINIERES = [(1920, 1320), (2018, 1358), (2118, 1398), (2216, 1436), (2315, 1474), (2413, 1513)]
CUBES = [((4100, 2345), (3942, 2770), 26), ((2850, 1622), (3010, 1660), 7), ((3890, 1985), (3860, 1975), 2)]
BASSINS = [[(1822, 2838), (1850, 2815), (1895, 2810), (1925, 2838), (1980, 2838), (2070, 2880), (2105, 2912), (2160, 2902), (2198, 2930), (2196, 2975), (2150, 2992), (2110, 2968), (2010, 2958), (1965, 2935), (1880, 2905), (1838, 2885)], [(2640, 3098), (2668, 3082), (2705, 3090), (2712, 3108), (2790, 3110), (2875, 3125), (2892, 3152), (2925, 3172), (2978, 3170), (2996, 3210), (2985, 3248), (2935, 3262), (2905, 3232), (2830, 3222), (2788, 3195), (2705, 3165), (2660, 3145)]]
def bancs():
    """Bancs face à la place, entre les arbres du côté nord (deux rangs)."""
    r = []
    for (x0, y0), (x1, y1), n in (((2478, 1518), (2835, 1680), 7), ((2320, 1385), (2900, 1600), 9), ((3040, 1755), (3260, 1840), 5), ((3365, 1790), (3890, 1950), 10)):
        for i in range(n): t = (i + .5) / n; r.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, math.atan2(-(y1 - y0), x1 - x0)))
    return r
def banc():
    m = cr.M()
    for x in (-.8, .8): m.boite((x - .03, -.26, 0), (x + .03, .26, .42), FER, .2); m.boite((x - .03, .20, .42), (x + .03, .27, .86), FER, .2)
    for k in range(4): m.boite((-1., -.25 + k * .125, .42), (1., -.15 + k * .125, .455), BOIS, .15)
    for k in range(3): m.boite((-1., .175, .54 + k * .12), (1., .205, .63 + k * .12), BOIS, .15)
    return m.fini()
def globe():
    m = cr.M(); m.tube((0, 0, 0), (0, 0, .5), .13, .10, FER, .2, 12); m.tube((0, 0, .5), (0, 0, 4.1), .055, .045, FER, .2, 10); m.tube((0, 0, 4.1), (0, 0, 4.2), .10, .14, FER, .2, 12, True); L = 7
    for i in range(L): a, b = math.pi * i / L, math.pi * (i + 1) / L; m.tube((0, 0, 4.46 - .30 * math.cos(a)), (0, 0, 4.46 - .30 * math.cos(b)), max(.002, .30 * math.sin(a)), max(.002, .30 * math.sin(b)), (.62, .60, .52), .3, 14)
    return m.fini()
def corbeille():
    m = cr.M(); m.tube((0, 0, 0), (0, 0, 1.0), .03, .03, FER, .2, 8); m.tube((.2, 0, .28), (.2, 0, .86), .17, .20, (.09, .16, .12), .25, 12); m.tube((.2, 0, .86), (.2, 0, .91), .215, .215, FER, .3, 12); return m.fini()
def cube(): m = cr.M(); m.boite((-.24, -.24, 0), (.24, .24, .46), PIERRE, .05); return m.fini()
def jardiniere():
    m = cr.M(); m.boite((-1.75, -1.75, 0), (1.75, 1.75, .30), FER, .1); R = np.random.default_rng(3)
    for _ in range(420): x, y = R.uniform(-1.6, 1.6, 2); h = R.uniform(.62, .98); t = R.uniform(.10, .19); m.boite((x - t, y - t, .28), (x + t, y + t, h), tuple(np.array(VERT) * R.uniform(.55, 1.5)), 0)
    return m.fini()
def metro():
    """Totem de station : mât, caisson rouge et M blanc sur les deux faces."""
    m = cr.M(); m.boite((-.07, -.07, 0), (.07, .07, 2.5), FER, .3); m.boite((-.55, -.10, 2.5), (.55, .10, 3.6), ROUGE, .4)
    for s in (-1, 1):
        y = sorted((s * .10, s * .115)); m.boite((-.36, y[0], 2.70), (-.22, y[1], 3.42), BLANC, .2); m.boite((.22, y[0], 2.70), (.36, y[1], 3.42), BLANC, .2)
        for k in range(8): z = 3.42 - k * .055; m.boite((-.30 + k * .037, y[0], z - .13), (-.18 + k * .037, y[1], z), BLANC, .2); m.boite((.18 - k * .037, y[0], z - .13), (.30 - k * .037, y[1], z), BLANC, .2)
    return m.fini()
def main(don, dos):
    info = json.load(open(dos + '/infos.json')); S = np.load(don + '/altitude_sol.npy'); X0, Y0, X1, Y1 = cb.ZONE_PHOTO; ZR = np.load(don + '/sol_place.npy'); w = lambda p: np.array([X0 + p[0] / 10, Y1 - p[1] / 10])
    def alt(q, haut=False):
        if X0 < q[0] < X1 and Y0 < q[1] < Y1: k, l_ = min(ZR.shape[0] - 1, int((Y1 - q[1]) * 5)), min(ZR.shape[1] - 1, int((q[0] - X0) * 5)); return float(ZR[k, l_]) - .13
        i, j = int(q[0] - info['x0']), int(q[1] - info['y0']); b = S[j - 2:j + 3, i - 2:i + 3]; b = b[b > -900]; return float(b.max() if haut else np.median(b)) - .13
    mur = cr.M(); o = w((2800, 2100)); zo = alt(o)
    def ligne(L, fer):
        for a, b in zip(L, L[1:]):
            a, b = w(a), w(b); l = np.linalg.norm(b - a); u = (b - a) / l; n = np.array([-u[1], u[0]]); z = max(alt(a, True), alt(b, True)) - zo; e = .16 if not fer else .025
            def pave(s0, s1, z0, z1, e, c, g): 
                q = [np.array([*(a - o + u * s + n * t * e), z_ + z]) for z_ in (z0, z1) for s, t in ((s0, -1), (s1, -1), (s1, 1), (s0, 1))]
                for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)): k = np.cross(q[f[1]] - q[f[0]], q[f[3]] - q[f[0]]); mur.quad([q[i] for i in f], [k / np.linalg.norm(k)] * 4, c, g)
            if fer:
                pave(0, l, .98, 1.03, .03, FER, .3); pave(0, l, .10, .13, .02, FER, .3)
                for s in np.arange(0, l, .14): pave(s, s + .022, .1, 1., .011, FER, .3)
            else: pave(-.1, l + .1, -.5, .82, .17, PIERRE, .05); pave(-.14, l + .14, .82, .94, .23, tuple(np.array(PIERRE) * 1.12), .08)
    for L in MURETS: ligne(L, False)
    for L in RAMBARDES: ligne(L, True)
    import mapbox_earcut as earcut
    for L in BASSINS:
        q = np.array([w(p) for p in L]); q = np.concatenate([q[-1:] * .25 + q[:1] * .75] + [np.stack([a * .75 + b * .25, a * .25 + b * .75]) for a, b in zip(q, np.roll(q, -1, 0))]); z = max(alt(p) for p in q) - zo; t_ = earcut.triangulate_float64(q, np.array([len(q)], np.uint32)).reshape(-1, 3); ce = q.mean(0)
        for a, b, c in t_: mur.quad([np.array([*(q[k] - o), z + .22]) for k in (a, b, c, c)], [np.array([0, 0, 1.])] * 4, (.035, .062, .058), 1.)
        for a, b in zip(q, np.roll(q, -1, 0)):
            u = (b - a) / (np.linalg.norm(b - a) + 1e-9); n = np.array([-u[1], u[0]]); n = n if n @ (a - ce) > 0 else -n; P4 = lambda e0, h0, e1, h1: [np.array([*(p + n * e - o), z + h]) for p, e, h in ((a, e0, h0), (b, e0, h0), (b, e1, h1), (a, e1, h1))]
            for e0, h0, e1, h1, nn in ((0, .15, 0, .40, -n), (0, .40, .42, .40, None), (.42, .40, .42, -.3, n)): mur.quad(P4(e0, h0, e1, h1), [np.array([0, 0, 1.]) if nn is None else np.array([*nn, 0])] * 4, PIERRE, .08)
    import creer_relief_sol as rs
    G = poser(don, w, alt); SD = rs.lecteur(np.load(don + '/sd_place.npy')); CA = pb.carte(don); PL = vr.poser(G, don, dos, w, alt, SD, np.load(don + '/passages.npy'), CA['objets'], CA['rues'], cb.ZONE_PHOTO, [w(np.mean([a, b], 0)) for _, a, b, _ in TERRASSES] + [w(a) for _, a, _, _ in TERRASSES])
    mr.MODELES.update(vr.MODELES); mr.MODELES.update(PL); G['mur'] = [((o[0], o[1], zo), 0.)]
    for x, y, a in METRO: q = w((x, y)); G.setdefault('metro', []).append(((*q, alt(q, True)), a))
    G = {k: v for k, v in G.items() if v}; T, n = cr.ecrire_modeles(dos + '/modeles_mobilier.bin', {k: mur.fini() if k == 'mur' else (mr.MODELES[k] if k in mr.MODELES else globals()[k])() for k in G}); cr.ecrire_case(dos + '/mobilier.glb', 'modeles_mobilier.bin', T, n, G); print({k: len(v) for k, v in G.items()}, round(n / 1e6, 1), 'Mo')
# Feux des véhicules, relevés sur la carte : ligne d'arrêt, sens de marche, phase (a : est-ouest, b : nord-sud)
FEUX = [((3109, 1600), pb.N_, 'a'), ((3648, 1806), pb.N_, 'a'), ((1892, 1140), pb.N_, 'a'), ((4512, 2134), pb.N_, 'a'), ((3021, 1457), (-20, 100), 'b'), ((3527, 1689), (-20, 100), 'b'), ((4209, 2222), (36, -93), 'b'), ((3726, 3437), (36, -93), 'b'), ((3775, 3317), pb.E_, 'b'), ((3690, 3529), pb.E_, 'b'),
        ((860, 2895), pb.S_, 'a'), ((2196, 3275), pb.S_, 'a'), ((2633, 3394), pb.S_, 'a'), ((3542, 3647), pb.S_, 'a'), ((2713, 3543), (24, -97), 'b'), ((1696, 1247), (40, -92), 'b'), ((1604, 1170), (40, -92), 'b')]
FEUX_VELO = [(2908, 1578), (3466, 1800), (4170, 2070), (2108, 1262)]
# Barrières croisées et potelets visibles sur la photo : début, fin en px
CROIX = [((1953, 1104), (2009, 1127)), ((2025, 1132), (2072, 1152)), ((2086, 1157), (2137, 1181)), ((2183, 1196), (2234, 1220)), ((2281, 1234), (2337, 1255)), ((2350, 1262), (2406, 1287)), ((2456, 1302), (2506, 1321)), ((3166, 1579), (3216, 1606)), ((3264, 1620), (3297, 1632)), ((3316, 1638), (3369, 1660)), ((3389, 1668), (3456, 1696)), ((3606, 1753), (3662, 1778)), ((3700, 1790), (3930, 1880)), ((3778, 3416), (3718, 3580))]
POTELETS = [((1775, 1172), (1750, 1204)), ((1744, 1215), (1700, 1318)), ((1097, 2845), (1140, 2925)), ((1640, 1160), (1684, 1178)), ((1568, 1330), (1618, 1335)), ((4000, 1885), (3985, 1897)), ((3832, 3290), (3800, 3365)), ((4110, 1890), (4110, 1930)), ((4390, 2030), (4520, 2070)), ((4300, 2095), (4420, 2145))]
TERRASSES = [('rouge', (1132, 2085), (1172, 1990), 7), ('rouge', (1118, 2150), (1150, 2165), 3), ('creme', (4300, 3360), (4540, 3455), 12), ('creme', (4305, 1870), (4420, 1905), 6), ('rouge', (2030, 2660), (2085, 2682), 4), ('creme', (2930, 2930), (3080, 2985), 6), ('rouge', (3640, 1772), (3850, 1852), 9)]
def poser(don, w, alt):
    """Tout le mobilier de la carte récente, à sa vraie place, tenu hors de la chaussée et des passages."""
    import creer_relief_sol as rs
    from PIL import Image, ImageDraw
    SD = rs.lecteur(np.load(don + '/sd_place.npy')); PA = np.load(don + '/passages.npy'); O = pb.carte(don)['objets']; G = {}; hors = lambda q, m=.55: rs.ecarter(q, SD, m); an = lambda d: math.atan2(-d[1], d[0]); X0, Y0, X1, Y1 = cb.ZONE_PHOTO
    sol = Image.open(don + '/../lyon-vol/batiments/masque.png') if False else None; ex = Image.new('L', (5350, 4350)); de = ImageDraw.Draw(ex)
    for t in [r['trou'] for r in rs.RAMPES] + rs.TERRE + [rs.PATIO] + BASSINS + [[(2712, 2020), (2895, 2095), (2840, 2322), (2622, 2250)]]: de.polygon([tuple(p) for p in t], fill=1)
    libre = lambda q: all(abs((q - p[:2]) @ np.array([-p[3], p[2]])) > p[5] / 2 + .3 or abs((q - p[:2]) @ p[2:4]) > p[4] / 2 + 3 for p in PA); dedans = lambda p: 20 < p[0] < 5330 and 20 < p[1] < 4330 and not ex.getpixel((int(p[0]), int(p[1])))
    COTES = [((1839, 1173), (4178, 2081)), ((4194, 2127), (3618, 3560)), ((1160, 2953), (3480, 3604)), ((1747, 1204), (1092, 2790))]
    def cote(p):  # angle du bord de place le plus proche ; le jardin suit le nord
        best = min(COTES, key=lambda c: abs(np.cross(np.subtract(c[1], c[0]), np.subtract(p, c[0]))) / np.linalg.norm(np.subtract(c[1], c[0]))); d = abs(np.cross(np.subtract(best[1], best[0]), np.subtract(p, best[0]))) / np.linalg.norm(np.subtract(best[1], best[0])); best = best if d < 260 else COTES[0]; return an(np.subtract(best[1], best[0]))
    def met(k, p, a, marge=.55, pres=False):
        if not dedans(p): return
        q = hors(w(p), marge)
        if pres or libre(q): G.setdefault(k, []).append(((*q, alt(q)), a))
    for o in O:
        p = o['p']; v = lambda k, d='': o.get(k, d); h = float((v('height') or v('est_height') or '0').split()[0].replace(',', '.'))
        if v('barrier') == 'block': met('cube', p, cote(p), .6)
        elif v('amenity') == 'bench': met('banc', p, cote(p) + (math.pi if (int(p[0]) // 50) % 2 else 0), .8)
        elif v('amenity') == 'waste_basket': met('corbeille', p, cote(p))
        elif v('barrier') == 'bollard': met('potelet', p, 0)
        elif v('highway') == 'street_lamp':
            if h > 11: met('grand_mat', p, 0, 1.2)
            elif h <= 5 and 1090 < p[0] < 4250 and rs_place(p): met('globe', p, 0, .7)
        elif v('highway') == 'bus_stop' and v('shelter') == 'yes': q = w(p); g = np.array([SD(q + [1, 0])[0] - SD(q - [1, 0])[0], SD(q + [0, 1])[0] - SD(q - [0, 1])[0]]); met('abribus', p, math.atan2(g[1], g[0]), 1.7)
        elif v('advertising') == 'column': met('morris', p, 0, 1.4)
        elif v('advertising') == 'poster_box': met('sucette', p, cote(p), .7)
        elif v('advertising') == 'totem': met('totem', p, cote(p) + 1.57, .7)
        elif v('amenity') == 'bicycle_rental': met('velov', p, cote(p) - math.pi / 2 if p[0] > 2000 else math.atan2(100, 41) - math.pi / 2, 1.6)
        elif v('amenity') == 'bicycle_parking' and v('bicycle_parking') in ('stands', 'safe_loops'): met('arceaux', p, cote(p) + 1.57, 1.0)
        elif v('man_made') == 'street_cabinet': met('armoire', p, cote(p) - 1.57, .6)
        elif v('emergency') == 'fire_hydrant': met('hydrant', p, 0) if v('fire_hydrant:type') == 'pillar' else None
        elif v('amenity') == 'clock' and dedans(p) and rs_place(p, 200): met('horloge', p, .4, .7)
        elif v('amenity') == 'drinking_water': met('fontaine', p, 1.)
    for p, d, f in FEUX:  # au bord droit de la voie, tourné vers les conducteurs
        q = w(p); dr = np.array([-d[1], -d[0]], float); dr /= np.linalg.norm(dr); av = np.array([d[0], -d[1]]) / np.hypot(*d)
        t = next((t for t in np.arange(0, 14, .1) if SD(q + dr * t)[0] < -.45), None)
        if t is not None: q = q + dr * t; G.setdefault('feu_' + f, []).append(((*q, alt(q)), math.atan2(-av[1], -av[0])))
    S_ = [w(o['p']) for o in O if o.get('crossing') == 'traffic_signals']; EO = np.array([.932, -.362])
    for p in PA:
        if min(np.linalg.norm(p[:2] - s) for s in S_) > 7: continue
        u = p[2:4]; n_ = np.array([-u[1], u[0]]); f = 'b' if abs(u @ EO) > .7 else 'a'
        for s in (1, -1): q = hors(p[:2] + u * s * (p[4] / 2 + .6) + n_ * s * (p[5] / 2 + .35), .5); G.setdefault('pieton_' + f, []).append(((*q, alt(q)), math.atan2(-s * u[1], -s * u[0])))
    for p in FEUX_VELO: q = hors(w((p[0], pb.P(p[0])[1] + 3)), .3); G.setdefault('feu_velo', []).append(((*q, alt(q)), math.atan2(-pb.N_[1] * -1, -pb.N_[0])))
    for L, k, pas in ((CROIX, 'croix', 1.80), (POTELETS, 'potelet', 1.5)):
        for a, b in L:
            A, B = w(a), w(b); l = np.linalg.norm(B - A); u = (B - A) / l
            for i in range(max(1, int(round(l / pas)))): q = hors(A + u * (i + .5) * pas, .38); G.setdefault(k, []).append(((*q, alt(q)), math.atan2(u[1], u[0]) - math.pi / 2)) if libre(q) else None
    R = np.random.default_rng(8)
    for c, a, b, n in TERRASSES:
        for i in range(n):
            for r_ in range(2): t = (i + .5) / n; d = np.subtract(b, a) / np.hypot(*np.subtract(b, a)); p = np.add(a, np.subtract(b, a) * t) + np.array([-d[1], d[0]]) * 27 * r_ + R.normal(0, 2, 2); q = w(p); G.setdefault('table_' + c, []).append(((*q, alt(q)), R.uniform(0, 6.28))) if SD(q)[0] < -1.7 and dedans(p) else None
    for c in ((3300, 2300), (2500, 1800), (2350, 3180), (3600, 2700), (2980, 2150)):
        for _ in range(14): p = np.add(c, R.normal(0, 22, 2)); met('pigeon', p, R.uniform(0, 6.28))
    return G
def rs_place(p, m=0):
    """Vrai si le point est sur la place ou ses abords directs (marge en px)."""
    P = [np.array(q, float) for q in pb.PLACE]; c = np.mean(P, 0); P = [c + (q - c) * (1 + (60 + m) / np.linalg.norm(q - c)) for q in P]; r = False
    for a, b in zip(P, P[1:] + P[:1]): r ^= ((a[1] > p[1]) != (b[1] > p[1])) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]
    return r
if __name__ == '__main__': main(*sys.argv[1:3])
