"""Sol de Bellecour en relief : chaussée en contrebas, bordures verticales, trottoirs, sable séparé net.
Usage : python creer_relief_sol.py DONNEES DOSSIER   (après creer_place.py)   ->  places.glb, bordures.glb, place_fin.png
Tracés relevés à la main sur donnees/place_brute.png (10 pixels par mètre)."""
import sys, os, json
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import Delaunay
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
X0, Y0, X1, Y1 = cb.ZONE_PHOTO; F = 2; PM = 10 / F; CREUX = .13
ROUTES = {
    'nord': [(1700, 1010), (1885, 1084), (2100, 1166), (2500, 1320), (2900, 1474), (3200, 1590), (3500, 1702), (3700, 1784), (3985, 1896), (4110, 1912), (4330, 1990), (4520, 2062), (4760, 2160), (5000, 2262), (4965, 2350), (4700, 2240), (4420, 2150), (4330, 2150), (4285, 2230), (4200, 2170), (4196, 2100), (4160, 2056), (3900, 1956), (3500, 1802), (3200, 1687), (2900, 1572), (2500, 1418), (2100, 1265), (1840, 1165), (1770, 1180), (1735, 1230), (1660, 1150)],
    'est': [(4196, 2100), (4180, 2170), (4100, 2300), (4000, 2595), (3900, 2890), (3800, 3110), (3700, 3330), (3640, 3520), (3600, 3570), (3600, 3700), (3700, 3790), (3760, 3640), (3800, 3400), (3890, 3170), (3985, 2895), (4085, 2610), (4190, 2330), (4290, 2210), (4300, 2130)],
    'sud': [(560, 2750), (800, 2815), (1000, 2892), (1105, 2880), (1200, 2955), (1700, 3105), (2100, 3216), (2400, 3300), (2800, 3405), (3000, 3470), (3300, 3550), (3500, 3602), (3620, 3580), (3760, 3640), (3740, 3800), (3400, 3695), (2890, 3560), (2700, 3508), (2270, 3392), (2140, 3352), (1960, 3310), (1480, 3182), (1140, 3098), (900, 3010), (560, 2890)],
    'ouest1': [(1610, 1060), (1590, 1115), (1500, 1310), (1405, 1520), (1290, 1770), (1175, 2040), (1120, 2160), (1140, 2215), (1235, 2160), (1262, 2060), (1390, 1770), (1500, 1510), (1560, 1360), (1630, 1190), (1690, 1100)],
    'ouest2': [(1680, 1180), (1600, 1320), (1545, 1500), (1420, 1760), (1340, 2000), (1265, 2180), (1185, 2340), (1090, 2560), (1012, 2790), (1000, 2900), (1110, 2900), (1112, 2780), (1200, 2500), (1290, 2290), (1345, 2170), (1430, 1990), (1530, 1700), (1615, 1490), (1700, 1330), (1745, 1185)]}
PLACE = [(1880, 1175), (2900, 1570), (3900, 1955), (4170, 2062), (4185, 2130), (4090, 2300), (3700, 3325), (3625, 3520), (3560, 3590), (3300, 3545), (2400, 3297), (1700, 3102), (1190, 2950), (1115, 2850), (1115, 2780), (1300, 2290), (1440, 1990), (1540, 1700), (1625, 1490), (1705, 1335), (1750, 1190)]
# Passages piétons : centre, direction de marche (px), longueur traversée en m, largeur en m
PASSAGES = [((1840, 1110), (35, -92), 9, 4.2), ((2135, 1235), (38, -92), 9, 4.2), ((2940, 1530), (35, -92), 9, 4.2), ((3580, 1780), (35, -92), 9, 4.2), ((3055, 1535), (92, 35), 5, 4), ((4055, 1892), (92, 35), 9, 4.2), ((4430, 2110), (20, 95), 10, 7), ((4205, 2160), (95, 20), 9, 4.5), ((3755, 3385), (95, 30), 8.5, 3.6), ((3655, 3620), (90, 40), 9, 4.5), ((2255, 3310), (-25, 95), 12, 7.5), ((1055, 2865), (95, 15), 9.5, 3.8), ((900, 2950), (-25, 95), 11, 4), ((1500, 3105), (-25, 95), 11, 4), ((1210, 2110), (80, 40), 8, 4), ((1300, 2185), (92, 40), 8, 4), ((1735, 1155), (90, 35), 8, 4), ((1600, 1100), (92, 40), 9, 4), ((2650, 3420), (-25, 95), 10, 4), ((3560, 3680), (-25, 95), 10, 4.5)]
# Lignes de voie : tracé, trait et vide en m, largeur en m
LIGNES = [([(1890, 1150), (2900, 1537), (3500, 1767), (3900, 1921)], 1.5, 1.33, .15), ([(1960, 1140), (2900, 1500), (3480, 1722)], 3, 4, .12), ([(4150, 2290), (4040, 2600), (3940, 2890), (3850, 3120), (3760, 3340)], 3, 1.33, .15), ([(1230, 3010), (1700, 3145), (2100, 3256), (2400, 3338), (2800, 3445), (3000, 3510), (3500, 3642)], 1.5, 1.33, .15), ([(600, 2822), (870, 2915)], 3, 4, .12), ([(1560, 3165), (2160, 3315)], 3, 4, .12), ([(2330, 3355), (2620, 3435)], 3, 4, .12), ([(2720, 3462), (3480, 3668)], 3, 4, .12), ([(1560, 1290), (1450, 1530), (1335, 1780), (1220, 2040)], 3, 4, .12), ([(1650, 1330), (1580, 1500), (1475, 1740), (1385, 1990)], 3, 4, .12)]
# Parkings souterrains : trou, axe de descente (début, fin en px), profondeur, début du tunnel (fraction)
RAMPES = [dict(trou=[(1690, 1397), (1745, 1389), (1800, 1391), (1876, 1397), (1862, 1438), (1843, 1481), (1795, 1467), (1745, 1451), (1712, 1428), (1687, 1419)], a=(1692, 1408), b=(1856, 1440), prof=3.0, tunnel=.74, entree=(9, 0)),
          dict(trou=[(1362, 2193), (1410, 2174), (1460, 2153), (1510, 2131), (1543, 2108), (1557, 2150), (1554, 2195), (1541, 2232), (1520, 2218), (1490, 2212), (1450, 2218), (1410, 2236), (1370, 2250)], a=(1366, 2221), b=(1550, 2170), prof=3.1, tunnel=.78, entree=(12, 0))]
# Escaliers du métro et du jardin : haut, bas, largeur et profondeur en m
ESCALIERS = [((3925, 2178), (4009, 2127), 5.4, 4.2), ((3966, 2317), (4042, 2288), 4.6, 3.2), ((4147, 1806), (4158, 1914), 3.6, 4.2), ((4291, 1846), (4229, 1933), 4.6, 4.2), ((2499, 3059), (2563, 3083), 3.2, 3.2)]
PATIO = [(3926, 2030), (3990, 2052), (4022, 2066), (4030, 2092), (4000, 2112), (3936, 2150), (3906, 2094)]
PARVIS = [[(1690, 1340), (1727, 1318), (1762, 1348), (1840, 1354), (1890, 1362), (1876, 1397), (1745, 1389), (1690, 1397)]]  # enrobé devant la rampe nord
TERRE = [[(1716, 1434), (1748, 1457), (1840, 1487), (1808, 1530), (1758, 1578), (1712, 1600), (1698, 1590), (1696, 1548), (1688, 1518), (1660, 1480)], [(1420, 2160), (1512, 2122), (1540, 2100), (1514, 2048), (1470, 2060), (1400, 2120)]]
# Teintes de la place, lues dans chaque zone : contour en px
TEINTES = [('ouest', [(1880, 1390), (2985, 1815), (2650, 2625), (1600, 2260), (1565, 2060), (1800, 1560)]), ('allee', [(2985, 1815), (3060, 1850), (2735, 2655), (2650, 2625)]), ('est', [(3060, 1850), (3850, 2140), (3905, 2310), (3600, 2985), (2735, 2655)]), ('diag', [(3850, 2290), (3890, 2350), (3500, 2440), (2790, 2675), (2735, 2655), (2755, 2620), (3400, 2395)])]
def contour(sd):
    """Ligne de niveau zéro : points (mètres) et segments, sur des cases de 40 cm."""
    c = sd[::2, ::2]; h, w = c.shape; pos = {}; pts = []; seg = []
    def croise(y0, x0, y1, x1):
        k = (y0, x0, y1, x1)
        if k not in pos: a_, b_ = c[y0, x0], c[y1, x1]; f = float(np.clip(a_ / (a_ - b_), .04, .96)); pos[k] = len(pts); pts.append((X0 + (x0 + (x1 - x0) * f + .25) * 2 / PM, Y1 - (y0 + (y1 - y0) * f + .25) * 2 / PM))
        return pos[k]
    g = c > 0; code = g[:-1, :-1] * 1 + g[:-1, 1:] * 2 + g[1:, 1:] * 4 + g[1:, :-1] * 8
    for y, x in zip(*np.nonzero((code > 0) & (code < 15))):
        k = code[y, x]; ar = [(y, x, y, x + 1), (y, x + 1, y + 1, x + 1), (y + 1, x, y + 1, x + 1), (y, x, y + 1, x)]; b = [k & 1 > 0, k & 2 > 0, k & 4 > 0, k & 8 > 0]; co = [ar[z] for z, (p, q) in enumerate(((0, 1), (1, 2), (3, 2), (0, 3))) if b[p] != b[q]]
        for z in range(0, len(co) - 1, 2): seg.append((croise(*co[z]), croise(*co[z + 1])))
    return np.array(pts), np.array(seg)
def chaines(P, S, sigma):
    """Segments mis bout à bout, puis lissés le long du trottoir (sigma en mètres). Renvoie (points tous les 40 cm, fermée)."""
    V = {}; R = []
    for i, (a, b) in enumerate(S): V.setdefault(a, []).append((b, i)); V.setdefault(b, []).append((a, i))
    vu = set()
    for d in sorted(V, key=lambda k: len(V[k]) != 1):
        for n, i in V[d]:
            if i in vu: continue
            L = [d]; c, j = n, i
            while True:
                vu.add(j); L.append(c); q = [(n_, k) for n_, k in V[c] if k not in vu]
                if not q: break
                c, j = q[0]
            fe = L[0] == L[-1]; p = P[L]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            if s[-1] < 4: continue
            t = np.linspace(0, s[-1], max(8, int(s[-1] / .4)) + 1); q = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1); q = q[:-1] if fe else q; R.append((nd.gaussian_filter1d(q, sigma / .4, axis=0, mode='wrap' if fe else 'nearest'), fe))
    return R
def tracer_net(route):
    """Retrace la chaussée d'après son contour lissé : bords droits et vrais arrondis, sans ondulation."""
    m = 80; g = np.pad(route, m, 'edge'); g[[0, 1, 2, 3, -1, -2, -3, -4]] = False; g[:, [0, 1, 2, 3, -1, -2, -3, -4]] = False; e = nd.distance_transform_edt; f = nd.gaussian_filter(np.where(g, e(g) - .5, .5 - e(~g)) / PM, 1.1); P, S = contour(f); H, W = route.shape; o = np.zeros((H * 2, W * 2), bool)
    for q, fe in chaines(P, S, 2.0):
        q = np.stack([((q[:, 0] - X0) * PM - m) * 2, ((Y1 - q[:, 1]) * PM - m) * 2], 1); a = abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2 / (4 * PM * PM)
        if a < 30: continue
        im = Image.new('1', (W * 2, H * 2)); ImageDraw.Draw(im).polygon([tuple(v) for v in q], fill=1); o ^= np.asarray(im)
    d = np.where(o, e(o) - .5, .5 - e(~o)).astype(np.float32) / PM / 2; return nd.gaussian_filter(d.reshape(H, 2, W, 2).mean((1, 3)), .8)
def lecteur(sd):
    H, W = sd.shape; return lambda p: nd.map_coordinates(sd, [np.clip((Y1 - np.atleast_2d(p)[:, 1]) * PM - .5, 0, H - 1), np.clip((np.atleast_2d(p)[:, 0] - X0) * PM - .5, 0, W - 1)], order=1)
def ecarter(q, SD, marge):
    """Repousse un objet hors de la chaussée, à « marge » mètres du bord."""
    q = np.array(q[:2], float)
    for _ in range(12):
        d = float(SD(q)[0])
        if d <= -marge: break
        g = np.array([SD(q + [.6, 0])[0] - SD(q - [.6, 0])[0], SD(q + [0, .6])[0] - SD(q - [0, .6])[0]]); q = q - g / (np.linalg.norm(g) + 1e-6) * min(2., d + marge + .05)
    return q
def caler_passages(SD):
    """Chaque passage est remis en travers de la chaussée : centré, perpendiculaire aux bords, à la bonne longueur."""
    w = lambda p: np.array([X0 + p[0] / 10, Y1 - p[1] / 10]); R = []
    for c, d, L, la in PASSAGES:
        c = w(c); d = np.array([d[0], -d[1]], float); d /= np.linalg.norm(d); t = np.arange(-9, 9.1, .2); v = SD(c + d * t[:, None]); k = int(np.argmax(np.where(v > .8, 20 - abs(t), v))); c = c + d * t[k]; best = None
        if v[k] < .8: print('passage sans chaussée', c.round()); continue
        for an in np.radians(np.arange(-36, 37, 3)):
            u = np.array([d[0] * np.cos(an) - d[1] * np.sin(an), d[0] * np.sin(an) + d[1] * np.cos(an)]); n = np.array([-u[1], u[0]])
            for o in np.arange(-3, 3.1, .5):
                p = c + n * o; s = np.arange(0, 22, .1); a, b = [SD(p + u * sg * s[:, None]) <= 0 for sg in (1, -1)]
                if SD(p)[0] < .5 or not a.any() or not b.any(): continue
                A, B = s[a.argmax()], s[b.argmax()]; l = A + B; co = np.concatenate([SD(p + n * f * la / 2 + u * sg * (e_ - .45))  for f in (-1, 1) for sg, e_ in ((1, A), (-1, B))]); note = l + .25 * abs(o) + 1.2 * abs(an) + 3 * np.abs(co - .45).sum()
                if best is None or note < best[0]: best = (note, p + u * (A - B) / 2, u, l)
        if best and 2.6 < best[3] < 22: R.append((best[1], best[2], best[3], la))
        else: print('passage retiré', c.round(), best and round(best[3], 1))
    return R
def main(don, dos):
    H, W = int((Y1 - Y0) * PM), int((X1 - X0) * PM); dess = lambda L, w=W, h=H, f=F: np.asarray((lambda im: (ImageDraw.Draw(im).polygon([(x / f, y / f) for x, y in L], fill=1), im)[1])(Image.new('L', (w, h)))) > 0
    main_ = np.any([dess(L) for L in ROUTES.values()], 0); place = dess(PLACE) & ~main_; plan = np.load(don + '/plan_rues.npy')[::-1]; up = lambda a, r=Image.NEAREST: np.asarray(Image.fromarray(a).resize((W, H), r))
    info = json.load(open(dos + '/infos.json')); mq = np.asarray(Image.open(dos + '/masque.png')); i, j = int((X0 - info['x0']) * 2), int((Y0 - info['y0']) * 2); m = mq[j:j + plan.shape[0], i:i + plan.shape[1]][::-1]; bat = up(m[..., 0] > 200); fait = up((m[..., 0] > 60))
    db = nd.distance_transform_edt(~bat) / PM; pr = up(plan.astype(np.float32), Image.BILINEAR) > 128; pr &= ~nd.binary_dilation(place, iterations=int(5 * PM)) & (nd.distance_transform_edt(~main_) / PM > 2.6)
    def lisse(r, s): return nd.gaussian_filter(r.astype(np.float32), s * PM) > .5
    e = nd.distance_transform_edt; pr = lisse(pr, 1.6); route = main_ | pr; route = e(e(~route) <= 3.2 * PM) > 3.2 * PM; route |= main_; route = lisse(route, .7) & (db > 1.7); route = lisse(route, 1.1) & (db > 1.7); route &= ~nd.binary_erosion(place, iterations=2)
    sd = tracer_net(route); route = sd > 0; np.save(don + '/sd_place.npy', sd)
    pieton = lisse((up(plan) == 16) & ~place, 1.6); lab_, n_ = nd.label(pieton); gr_ = np.bincount(lab_.ravel()) > 260 * PM * PM; gr_[0] = False; pieton = gr_[lab_] & (sd < -2) & ~place
    photo = lisse(nd.binary_dilation(place, iterations=3) & (sd < -2.6) & ~np.any([dess(L) for L in PARVIS], 0), .35)
    eau = ~fait
    # Marquages : passages relevés, le reste lu sur la photo
    a = np.asarray(Image.open(don + '/place_nette.png')).astype(np.float32) / 255; a = a[:H * F, :W * F].reshape(H, F, W, F, 3).mean((1, 3)); l = a.mean(2); fond = nd.gaussian_filter(l * route, 2.5 * PM) / (nd.gaussian_filter(route.astype(np.float32), 2.5 * PM) + 1e-3); t = (l - fond > .10) & (sd > .45) & (a.max(2) - a.min(2) < .12); lab, n = nd.label(t); mk = np.zeros((H, W), np.float32)
    for k, q in enumerate(nd.find_objects(lab), 1):
        b = lab[q] == k; ar = b.sum() / PM ** 2; y, x = np.nonzero(b)
        if not .12 < ar < 9 or len(x) < 5: continue
        s = np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov(np.stack([x, y]) / PM) + np.eye(2) * 1e-4), 1e-4)) * 3.46
        if s[0] < .30 and s[1] > 2.2 and not main_[q][b].any(): mk[q][b] = 1
    im = Image.fromarray((nd.gaussian_filter(mk, .5) * 255).astype(np.uint8)); im = im.resize((W * 2, H * 2), Image.BILINEAR); d = ImageDraw.Draw(im)
    for (cx, cy), v, L, la in PASSAGES:
        v = np.array(v, float); v /= np.linalg.norm(v); u = np.array([-v[1], v[0]]); c = np.array([cx, cy], float); q = lambda s, w: tuple((c + v * s * 10 + u * w * 10) / F * 2); d.polygon([q(-L / 2 - .3, -la / 2 - .5), q(L / 2 + .3, -la / 2 - .5), q(L / 2 + .3, la / 2 + .5), q(-L / 2 - .3, la / 2 + .5)], fill=0)
        for k in range(int(L)): s = -L / 2 + .25 + k; d.polygon([q(s, -la / 2), q(s + .5, -la / 2), q(s + .5, la / 2), q(s, la / 2)], fill=255)
    for L, tr, vi, la in LIGNES:
        for a_, b_ in zip(L, L[1:]):
            a_, b_ = np.array(a_, float), np.array(b_, float); lo = np.linalg.norm(b_ - a_) / 10; u = (b_ - a_) / lo; v = np.array([-u[1], u[0]]) / 10; s = 0
            while s + tr < lo:
                m_ = a_ + u * (s + tr / 2)
                if all(np.linalg.norm(m_ - np.array(c)) > 45 for c, *_ in PASSAGES): d.polygon([tuple((a_ + u * p + v * 10 * o * la / 2) / F * 2) for p, o in ((s, -1), (s + tr, -1), (s + tr, 1), (s, 1))], fill=255)
                s += tr + vi
    mk = np.zeros((H, W), np.uint8); cl = np.where(photo, 255, np.where(pieton, 0, 110))
    Image.fromarray(np.stack([np.clip(128 + sd * 40, 0, 255), nd.gaussian_filter(cl.astype(np.float32), 1.1), mk], -1).astype(np.uint8)[::-1]).save(dos + '/place_fin.png', optimize=True)
    apercu = np.stack([np.where(route, .30, np.where(photo, .85, .55)), np.where(route, .30, np.where(photo, .72, .55)), np.where(route, .32, np.where(photo, .58, .53))], -1); apercu[bat] = .15; apercu = np.maximum(apercu, (mk / 255.)[..., None]); Image.fromarray((apercu * 255).astype(np.uint8)).resize((W // 2, H // 2), Image.LANCZOS).save(don + '/relief_apercu.png')
    # Altitude sur le terrain nu
    T = np.load(don + '/place_sol.npz')['T']; idt = Image.new('I', (W, H)); di = ImageDraw.Draw(idt); Q = np.stack([(T[..., 0] - X0) * PM, (Y1 - T[..., 1]) * PM], -1)
    for k, q in enumerate(Q): di.polygon([tuple(p) for p in q], fill=k + 1)
    idt = np.asarray(idt); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.where(abs(N[:, 2:]) < 1e-6, 1e-6, N[:, 2:]); nid = idt[tuple(e(idt == 0, return_distances=False, return_indices=True))]
    yy, xx = np.mgrid[0:H, 0:W]; k_ = nid - 1; px_, py_ = X0 + (xx + .5) / PM, Y1 - (yy + .5) / PM; ZR = (T[k_, 0, 2] - (px_ - T[k_, 0, 0]) * N[k_, 0] - (py_ - T[k_, 0, 1]) * N[k_, 1]).astype(np.float32); del k_, px_, py_
    rect = lambda a, b, l, m=0: (lambda u, v: [tuple(np.array(a) - u * m * 10 + v * l * 5), tuple(np.array(b) + u * m * 10 + v * l * 5), tuple(np.array(b) + u * m * 10 - v * l * 5), tuple(np.array(a) - u * m * 10 - v * l * 5)])(*(lambda u: (u, np.array([-u[1], u[0]])))((np.array(b, float) - a) / np.linalg.norm(np.array(b, float) - a)))
    TROUS = [np.array(r['trou'], float) for r in RAMPES] + [np.array(rect(a, b, l), float) for a, b, l, _ in ESCALIERS] + [np.array(PATIO, float)]; creux = nd.binary_dilation(np.any([dess([tuple(q) for q in t]) for t in TROUS] + [dess(t) for t in TERRE], 0), iterations=int(3 * PM)); w_ = (~creux).astype(np.float32); Zf = np.zeros_like(ZR); re_ = np.ones_like(ZR)
    for s_ in (3, 8, 20, 50): q_ = nd.gaussian_filter(w_, s_); c_ = np.clip(q_ * 3 - .1, 0, 1) * re_; Zf += c_ * nd.gaussian_filter(ZR * w_, s_) / (q_ + 1e-5); re_ -= c_
    ZR = np.where(creux, Zf + re_ * np.median(ZR), ZR); ZR = np.where(nd.binary_dilation(creux, iterations=6), nd.gaussian_filter(ZR, 3), ZR); 
    pt_ = ZR[:H // 5 * 5, :W // 5 * 5].reshape(H // 5, 5, W // 5, 5).mean((1, 3)); fe_ = nd.grey_closing(np.pad(pt_, 20, 'edge'), size=(27, 27))[20:-20, 20:-20]; fe_ = np.asarray(Image.fromarray(nd.gaussian_filter(np.maximum(fe_, pt_), 1.5).astype(np.float32)).resize((W, H), Image.BILINEAR)); po_ = np.clip(nd.gaussian_filter(nd.binary_dilation(fe_ - ZR > .40, iterations=8).astype(np.float32), 3) * 1.4, 0, 1); ZR = ZR * (1 - po_) + fe_ * po_  # autres trous du terrain (rampes hors de la place) comblés
    np.save(don + '/sol_place.npy', ZR)
    def alt(p):
        x, y = np.clip((p[:, 0] - X0) * PM - .5, 0, W - 1.01), np.clip((Y1 - p[:, 1]) * PM - .5, 0, H - 1.01); return nd.map_coordinates(ZR, [y, x], order=1)
    def alt_brut(p): x, y = np.clip(((p[:, 0] - X0) * PM).astype(int), 0, W - 1), np.clip(((Y1 - p[:, 1]) * PM).astype(int), 0, H - 1); k = nid[y, x] - 1; return T[k, 0, 2] - (p[:, 0] - T[k, 0, 0]) * N[k, 0] - (p[:, 1] - T[k, 0, 1]) * N[k, 1]
    # Contour de chaussée : points de passage à zéro et segments (cases de 40 cm)
    P, seg = contour(sd); gx, gy = np.meshgrid(np.arange(X0, X1 + .1, 2.5), np.arange(Y0, Y1 + .1, 2.5)); G = np.stack([gx.ravel(), gy.ravel()], 1); SD = lambda p: sd[np.clip(((Y1 - p[:, 1]) * PM).astype(int), 0, H - 1), np.clip(((p[:, 0] - X0) * PM).astype(int), 0, W - 1)]; G = G[abs(SD(G)) > .6]
    mond = lambda t: np.stack([X0 + np.asarray(t, float)[:, 0] / 10, Y1 - np.asarray(t, float)[:, 1] / 10], 1); TM = [mond(t) for t in TROUS]
    def dans(p, t):
        x, y = p[:, 0], p[:, 1]; r = np.zeros(len(p), bool)
        for a, b in zip(t, np.roll(t, -1, 0)): r ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        return r
    bords = [np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / .35)), endpoint=False)[:, None] for a, b in zip(t, np.roll(t, -1, 0))]) for t in TM]; G = G[~np.any([dans(G, t) for t in TM], 0)]; G = np.concatenate([G] + bords)
    A = np.concatenate([P, G]); tri = Delaunay(A).simplices; z = alt(A); ce = A[tri].mean(1); g_ = ~np.any([dans(ce, t) for t in TM], 0); tri, ce = tri[g_], ce[g_]; bas = SD(ce) > 0; V = np.concatenate([A[tri], (z[tri] - CREUX * bas[:, None])[..., None]], -1); n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); s_ = np.sign(n[:, 2]); V[s_ < 0] = V[s_ < 0][:, ::-1]; n *= s_[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    nette = np.asarray(Image.open(don + '/place_nette.png')).copy()
    # Place : teinte du sol sans traces ; le grain vient de la vraie matière, les allées gardent leurs bords
    m4 = Image.fromarray(nette).reduce(4); b4 = np.asarray(m4).astype(np.float32); med = np.stack([nd.median_filter(b4[..., i], 11) for i in range(3)], -1); med = np.stack([nd.gaussian_filter(med[..., i], 1.2) for i in range(3)], -1); ve = (med[..., 1] > med[..., 0] * .99)[..., None]; so = np.median(med[nd.zoom(place, (med.shape[0] / H, med.shape[1] / W), order=0)[:med.shape[0], :med.shape[1]]], 0); med = np.where(ve, med.mean(2, keepdims=True) / so.mean() * so * .97, med)
    Hm, Wm = med.shape[:2]; net = lambda L: dess(L, Wm, Hm, 4); jar = np.median(med[(nd.zoom(place, (Hm / H, Wm / W), order=0)[:Hm, :Wm]) & ~ve[..., 0]], 0); pl_ = np.tile(jar, (Hm, Wm, 1)).astype(np.float32); COU = {}
    for nom, L in TEINTES: z_ = nd.binary_erosion(net(L), iterations=6); COU[nom] = np.median(b4[z_], 0); pl_[net(L)] = COU[nom]
    print({k: v.round().tolist() for k, v in COU.items()}); pl_ = np.stack([nd.gaussian_filter(pl_[..., i], .8) for i in range(3)], -1)
    for L in TERRE: pl_[net(L)] = (92, 84, 62)
    ecart = np.clip(np.stack([nd.gaussian_filter(med[..., i], 14) for i in range(3)], -1).mean(2, keepdims=True) - np.stack([nd.gaussian_filter(pl_[..., i], 14) for i in range(3)], -1).mean(2, keepdims=True), -9, 9); med = pl_ + ecart * .6
    med = np.asarray(Image.fromarray(np.clip(med, 0, 255).astype(np.uint8)).resize((nette.shape[1], nette.shape[0]), Image.BICUBIC)).astype(np.float32); mp = nd.gaussian_filter(np.asarray(Image.fromarray(place).resize((nette.shape[1], nette.shape[0]))).astype(np.float32), 6)[..., None]; nette = np.clip(nette * (1 - mp) + med * mp, 0, 255).astype(np.uint8)
    HH, WW = nette.shape[:2]; lots = []
    for a_ in (0, 1):
        for b_ in (0, 1):
            x0, x1, y0, y1 = max(0, WW // 2 * a_ - 6), min(WW, WW // 2 * (a_ + 1) + 6), max(0, HH // 2 * b_ - 6), min(HH, HH // 2 * (b_ + 1) + 6); U = np.stack([((V[..., 0] - X0) * 10 - x0) / (x1 - x0), ((Y1 - V[..., 1]) * 10 - y0) / (y1 - y0)], -1); k = (U.max(1) > 0).all(1) & (U.min(1) < 1).all(1); l_ = cb.Lot(); l_.ajouter(V[k].reshape(-1, 3), np.arange(k.sum() * 3), n[k].repeat(3, 0), (1, 1, 1), (0, 0, 1, 1), (8, 0, 0, 0), U[k].reshape(-1, 2)); lots.append((l_, cb.jpeg(nette[y0:y1, x0:x1], 87)))
    cb.glb(dos + '/places.glb', lots)
    B = cb.Lot(); lire = lecteur(sd); m_ = 0; PA = caler_passages(lire)
    for q, fe in chaines(P, seg, .25):  # bordure en pierre de 30 cm, face verticale et caniveau de deux rangs de pavés
        q = np.concatenate([q, q[:1]]) if fe else q; t_ = np.gradient(q, axis=0) if not fe else (np.roll(q[:-1], -1, 0) - np.roll(q[:-1], 1, 0))[np.r_[0:len(q) - 1, 0]]; t_ /= np.linalg.norm(t_, axis=1, keepdims=True) + 1e-9; r = np.stack([-t_[:, 1], t_[:, 0]], 1); r *= np.where(lire(q + r * .4) > lire(q - r * .4), 1, -1)[:, None]; u_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; z_ = alt(q); K = len(q); I = (np.arange(K - 1)[:, None] * 2 + [0, 2, 3, 0, 3, 1]).ravel(); haut = np.array([0, 0, 1.])
        for genre, (e0, h0), (e1, h1), nn in ((0, (0, -CREUX - .05), (0, -.02), r), (1, (0, -.02), (-.025, .006), r * .7), (1, (-.025, .006), (-.30, .008), r * 0), (2, (.30, -CREUX + .035), (.0, -CREUX + .022), r * 0)):
            V_ = np.stack([np.c_[q + r * e0, z_ + h0], np.c_[q + r * e1, z_ + h1]], 1).reshape(-1, 3); n_ = np.c_[nn, np.full(K, 0. if genre == 0 else 1.)]; n_ /= np.linalg.norm(n_, axis=1, keepdims=True); v0, v1 = (abs(e0), abs(e1)) if genre else (0, 1); f_ = np.stack([np.c_[u_, np.full(K, v0), np.full(K, genre), np.zeros(K)], np.c_[u_, np.full(K, v1), np.full(K, genre), np.zeros(K)]], 1).reshape(-1, 4); B.ajouter(V_, I, n_.repeat(2, 0), (.42, .41, .39), f_, (0, 0, 0, 0))
        m_ += K
    for c_, u, l_, la in PA:  # bandes podotactiles, à 45 cm de la bordure
        n_ = np.array([-u[1], u[0]])
        for sg in (1, -1):
            o = c_ + u * sg * (l_ / 2 + .75); v_ = np.array([o + n_ * a * la / 2 + u * sg * b * .30 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if (lire(v_) < -.3).all(): B.ajouter(np.c_[v_, alt(v_) + .012], [0, 1, 2, 0, 2, 3], (0, 0, 1), (.62, .61, .57), [[0, 0, 3, 0], [la, 0, 3, 0], [la, .6, 3, 0], [0, .6, 3, 0]], (0, 0, 0, 0))
    cb.glb(dos + '/bordures.glb', [(B, None)]); print(m_, 'éléments de bordure,', len(tri), 'triangles de sol')
    marquer(dos, alt, PA, lire); tremies(dos, alt, TM, mond, dans)

def marquer(dos, alt, PA, SD):
    """Passages piétons et lignes en vraie géométrie, posés sur la chaussée : bords parfaitement nets."""
    V, C = [], []; R = np.random.default_rng(6); w = lambda p: np.array([X0 + p[0] / 10, Y1 - p[1] / 10])
    def quad(c, u, L, l, us):
        v = np.array([-u[1], u[0]]); n = max(1, int(L / 2.5))
        for i in range(n): o = c + u * L * ((i + .5) / n - .5); q = np.array([o + u * L / n / 2 * a + v * l / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); V.append(np.concatenate([q, (alt(q) - CREUX + .045)[:, None]], 1)); C.append([(us, L, l)] * 4)
    for c, d, L, la in PA:
        v = np.array([-d[1], d[0]]); us = R.uniform(.05, .35); n = int((L - .1) // 1.0)
        for k in range(n):
            o = c + d * (k - (n - 1) / 2); l0 = la
            while l0 > 1.5 and (SD(np.array([o + v * f * l0 / 2 + d * g * .25 for f in (-1, 1) for g in (-1, 1)])) < .34).any(): l0 -= .2
            if l0 > 1.5: quad(o, v, l0, .5, us)
    for L, tr, vi, la in LIGNES:
        for a, b in zip(L, L[1:]):
            a, b = w(a), w(b); lo = np.linalg.norm(b - a); u = (b - a) / lo; s = 0
            while s + tr < lo:
                m = a + u * (s + tr / 2)
                if all(np.linalg.norm(m - c) > 4.8 for c, *_ in PA) and SD(m)[0] > .7: quad(m, u, tr, la, R.uniform(.1, .5))
                s += tr + vi
    V, C = np.array(V, np.float32).reshape(-1, 3), np.array(C, np.float32).reshape(-1, 3); m = len(V) // 4; l = cb.Lot(); l.ajouter(V, (np.arange(m)[:, None] * 4 + [0, 1, 2, 0, 2, 3]).ravel(), (0, 0, 1), C, np.tile([[0, 0, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0], [0, 1, 0, 0]], (m, 1)), (0, 0, 0, 0)); cb.glb(dos + '/marques_place.glb', [(l, None)])
def tremies(dos, alt, TM, mond, dans):
    """Rampes de parking, escaliers et patio du métro, avec murs, parapets et garde-corps."""
    l = cb.Lot(); BET, CLAIR, SOMBRE, BIT, FER, BLANC, BLEU, ROUGE = (.36, .34, .30), (.50, .47, .41), (.004, .004, .005), (.085, .085, .088), (.012, .013, .015), (.62, .62, .60), (.010, .060, .32), (.45, .02, .02)
    def face(P, col, g=3, f=None):
        P = np.array(P, float); n = np.cross(P[1] - P[0], P[2] - P[0]); k = np.linalg.norm(n)
        if k < 1e-9: n = np.cross(P[2] - P[0], P[3] - P[0]); k = np.linalg.norm(n) + 1e-9
        n = n / k; n = -n if n[2] < -.02 else n; l.ajouter(P, [0, 1, 2, 0, 2, 3], n, col, f if f is not None else [[0, 0, 1, 1], [1, 0, 1, 1], [1, 1, 1, 1], [0, 1, 1, 1]], (g, 0, .5, 0))
    p3 = lambda p, z: (p[0], p[1], z)
    def pan(a, b, z0a, z0b, z1a, z1b, col): face([p3(a, z0a), p3(b, z0b), p3(b, z1b), p3(a, z1a)], col)
    def bloc(c, u, L, la, z0, z1, col):
        v = np.array([-u[1], u[0]]); q = [c + u * L / 2 * a + v * la / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): pan(q[i], q[(i + 1) % 4], z0, z0, z1, z1, col)
        face([p3(k, z1) for k in q], tuple(min(1, x * 1.08) for x in col)); face([p3(k, z0) for k in q][::-1], tuple(x * .5 for x in col))
    def parapet(a, b, za, zb, fond_a, fond_b, h=.92, e=.30, col=CLAIR):
        """Mur : du fond du trou jusqu'au couronnement."""
        n = max(1, int(np.linalg.norm(b - a) / 1.5)); u = (b - a) / np.linalg.norm(b - a); v = np.array([-u[1], u[0]]) * e / 2
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n; p, q = a + (b - a) * t0, a + (b - a) * t1; m = lambda x, y, t: x + (y - x) * t; g0, g1, f0, f1 = m(za, zb, t0), m(za, zb, t1), m(fond_a, fond_b, t0), m(fond_a, fond_b, t1)
            pan(p + v, q + v, f0 - .1, f1 - .1, g0 + h, g1 + h, col); pan(p - v, q - v, f0 - .1, f1 - .1, g0 + h, g1 + h, col); k = 1.35; face([p3(p + v * k, g0 + h), p3(q + v * k, g1 + h), p3(q - v * k, g1 + h), p3(p - v * k, g0 + h)], tuple(x * 1.12 for x in col))
            for sg in (1, -1): pan(p + v * k * sg, q + v * k * sg, g0 + h - .09, g1 + h - .09, g0 + h, g1 + h, tuple(x * 1.05 for x in col))
    def barriere(a, b, z, h=1.02): lo = float(np.linalg.norm(b - a)); face([p3(a, z), p3(b, z), p3(b, z + h), p3(a, z + h)], FER, 8, [[0, 0, lo, 1.02], [lo, 0, lo, 1.02], [lo, 1.02, lo, 1.02], [0, 1.02, lo, 1.02]])
    def surface(t, fz, col, pas=.8, cond=None):
        x0, y0 = t.min(0); x1, y1 = t.max(0); g = np.stack(np.meshgrid(np.arange(x0, x1, pas), np.arange(y0, y1, pas)), -1).reshape(-1, 2); g = g[dans(g, t)]; bo = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / .5)), endpoint=False)[:, None] for a, b in zip(t, np.roll(t, -1, 0))]); A = np.concatenate([g, bo]); T = Delaunay(A).simplices; c = A[T].mean(1); T = T[dans(c, t) & (cond(c) if cond else True)]; z = fz(A)
        for q in T: P = np.array([p3(A[i], z[i]) for i in q]); n = np.cross(P[1] - P[0], P[2] - P[0]); P = P if n[2] > 0 else P[::-1]; n = n / (np.linalg.norm(n) + 1e-9) * (1 if n[2] > 0 else -1); l.ajouter(P, [0, 1, 2], n, col, (0, 0, 1, 1), (18, 0, .5, 0))
    for r, t in zip(RAMPES, TM):
        a, b = mond([r['a'], r['b']]); L = np.linalg.norm(b - a); u = (b - a) / L; v = np.array([-u[1], u[0]]); z0 = float(alt(a[None])[0]); tu = r['tunnel']; ax = lambda p: np.clip((p - a) @ u / L, 0, 1); fz = lambda p: alt(p) * (1 - np.clip(ax(p) / .12, 0, 1)) + z0 * np.clip(ax(p) / .12, 0, 1) - r['prof'] * np.clip((ax(p) - .04) / (tu - .02), 0, 1) ** 1.15; surface(t, fz, BIT)
        zt = z0 + .06; m = len(t)
        for i in range(m):
            p, q = t[i], t[(i + 1) % m]
            if {i, (i + 1) % m} == set(r['entree']): continue
            zp, zq = alt(np.array([p, q])); fp, fq = fz(np.array([p, q])); parapet(p, q, zp, zq, fp, fq)
        # Tunnel : dalle, linteau et fond noir
        larg = [(k - a) @ v for k in t if (k - a) @ u / L > tu - .22]; s0, s1 = min(larg) - .2, max(larg) + .2; o = a + u * L * tu; zf = float(fz(o[None])[0]); surface(t, lambda p: np.full(len(p), zt - .02), BET, 1., lambda c: (c - a) @ u / L > tu - .01); bloc(o + v * (s0 + s1) / 2, v, s1 - s0, .35, zf + 2.25, zt + .75, CLAIR); f_ = o + u * 1.6; pan(f_ + v * s0, f_ + v * s1, zf - .6, zf - .6, zt - .05, zt - .05, SOMBRE)
        for k in range(8): bloc(o - u * .19 + v * (s0 + (s1 - s0) * (k + .5) / 8), v, (s1 - s0) / 8, .03, zf + 2.27, zf + 2.47, ROUGE if k % 2 else BLANC)
        for k in range(int(L * tu / 3.4)): c = a + u * (2. + k * 3.4) + v * (s0 + s1) / 2; zz = fz(np.array([c - u * .8, c + u * .8])) + .02; w_ = v * .06; face([p3(c - u * .8 - w_, zz[0]), p3(c + u * .8 - w_, zz[1]), p3(c + u * .8 + w_, zz[1]), p3(c - u * .8 + w_, zz[0])], BLANC)
        e0 = t[r['entree'][0]]; c = e0 - u * .2 + v * (.9 if (e0 - a) @ v > 0 else -.9); z = float(alt(c[None])[0]) # panneau P
        bloc(c, v, .12, .12, z, z + 2.5, FER); bloc(c, v, 1.0, .16, z + 2.5, z + 3.5, BLEU)
        for sg in (1, -1): d = c + u * sg * .09; h = v * sg; [bloc(d + h * x, v, lx, .02, z + y0, z + y1, BLANC) for x, lx, y0, y1 in ((-.17, .13, 2.66, 3.34), (.02, .30, 3.22, 3.34), (.02, .30, 2.94, 3.06), (.20, .13, 2.98, 3.30))]
    for (a, b, la, pr), t in zip(ESCALIERS, TM[len(RAMPES):]):
        a, b = mond([a, b]); L = np.linalg.norm(b - a); u = (b - a) / L; v = np.array([-u[1], u[0]]); z0 = float(alt(a[None])[0]); n = int(pr / .165); run = min(.32, (L - 1.6) / n); h = pr / n
        for i in range(n): c = a + u * run * i; w_ = v * la / 2; face([p3(c - w_, z0 - h * i), p3(c + w_, z0 - h * i), p3(c + w_, z0 - h * (i + 1)), p3(c - w_, z0 - h * (i + 1))], tuple(x * .72 for x in BET)); face([p3(c - w_, z0 - h * (i + 1)), p3(c + u * run - w_, z0 - h * (i + 1)), p3(c + u * run + w_, z0 - h * (i + 1)), p3(c + w_, z0 - h * (i + 1))], CLAIR); face([p3(c + u * .0 - w_, z0 - h * i + .004), p3(c - u * .05 - w_, z0 - h * i + .004), p3(c - u * .05 + w_, z0 - h * i + .004), p3(c + w_, z0 - h * i + .004)], BLANC)
        c = a + u * run * n; w_ = v * la / 2; zb = z0 - pr; face([p3(c - w_, zb), p3(b - w_, zb), p3(b + w_, zb), p3(c + w_, zb)], BET)
        for sg in (1, -1):
            p, q = a + v * sg * la / 2, b + v * sg * la / 2; zp, zq = alt(np.array([p, q])); parapet(p, q, zp, zq, z0 - .2, zb, .55, .24); barriere(p, q, max(zp, zq) + .52, .55)
            for k in range(int(L / 1.4)): m_ = p + u * (k + .5) * 1.4 - v * sg * .12; bloc(m_, u, .03, .03, z0 - pr * min(1, (k + .5) * 1.4 / (run * n)) + .1, z0 - pr * min(1, (k + .5) * 1.4 / (run * n)) + .95, FER)
        p, q = b - v * la / 2, b + v * la / 2; zp, zq = alt(np.array([p, q])); parapet(p, q, zp, zq, zb + 2.35, zb + 2.35, .55, .24); barriere(p, q, max(zp, zq) + .52, .55); f_ = u * .5; pan(p + f_, q + f_, zb - .1, zb - .1, zb + 2.4, zb + 2.4, SOMBRE)
    t = TM[-1]; zb = float(alt(t.mean(0)[None])[0]) - 4.2; surface(t, lambda p: np.full(len(p), zb), CLAIR)
    for p, q in zip(t, np.roll(t, -1, 0)): zp, zq = alt(np.array([p, q])); parapet(p, q, zp, zq, zb, zb, .55, .26); barriere(p, q, max(zp, zq) + .52, .55)
    cb.glb(dos + '/tremies.glb', [(l, None)])
if __name__ == '__main__': main(*sys.argv[1:3])
