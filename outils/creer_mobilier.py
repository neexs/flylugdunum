"""Mobilier réel de Bellecour, placé d'après la photo aérienne 2018 (pixels de donnees/place_brute.png, 10 par mètre).
Usage : python creer_mobilier.py DONNEES DOSSIER   ->  mobilier.glb, modeles_mobilier.bin"""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb, creer_rues as cr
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
    SD = rs.lecteur(np.load(don + '/sd_place.npy')); hors = lambda q, m=.75: rs.ecarter(q, SD, m)
    PA = rs.caler_passages(SD); libre = lambda q: all(np.linalg.norm(np.array(q[:2]) - c) > l / 2 + 2.4 or abs((np.array(q[:2]) - c) @ np.array([-u[1], u[0]])) > la / 2 + .5 for c, u, l, la in PA)  # rien devant les passages piétons
    G = {'mur': [((o[0], o[1], zo), 0.)], 'banc': [], 'corbeille': [], 'cube': [], 'jardiniere': [], 'metro': [], 'globe': []}
    B = bancs()
    for i, (x, y, a) in enumerate(B):
        q = hors(w((x, y)), 1.6); G['banc'].append(((*q, alt(q)), a)); 
        if i % 3 == 1: q = q + np.array([math.cos(a), math.sin(a)]) * 1.9; G['corbeille'].append(((*q, alt(q)), a))
    for (a, b, n) in CUBES:
        for i in range(n): q = w(np.array(a) + (np.array(b) - np.array(a)) * i / max(1, n - 1)); q = hors(q); G['cube'].append(((*q, alt(q)), .35))
    pass  # jardinières : voir HAIES dans creer_arbres.py
    for x, y, a in METRO: q = w((x, y)); G['metro'].append(((*q, alt(q, True)), a))
    f = don + '/lampes_place.npy'
    if os.path.exists(f): 
        import creer_relief_sol as rs
        from PIL import Image, ImageDraw
        ex = Image.new('L', (6000, 5000)); de = ImageDraw.Draw(ex)
        for t in [r['trou'] for r in rs.RAMPES] + rs.PARVIS + rs.TERRE + [rs.PATIO]: de.polygon([tuple(p) for p in t], fill=1)
        G['globe'] = [((*q, alt(q)), 0.) for q in (hors((x, y), .9) for x, y, z in np.load(f) if not ex.getpixel((int((x - X0) * 10), int((Y1 - y) * 10))))]
    G = {k: [i for i in v if k in ('mur', 'metro') or libre(i[0])] for k, v in G.items()}; G = {k: v for k, v in G.items() if v}; T, n = cr.ecrire_modeles(dos + '/modeles_mobilier.bin', {k: mur.fini() if k == 'mur' else globals()[k]() for k in G}); cr.ecrire_case(dos + '/mobilier.glb', 'modeles_mobilier.bin', T, n, G); print({k: len(v) for k, v in G.items()}, round(n / 1e6, 1), 'Mo')
if __name__ == '__main__': main(*sys.argv[1:3])
