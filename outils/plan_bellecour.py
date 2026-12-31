"""Plan de Bellecour : bords de rue droits, terre-pleins, pistes cyclables et carte OpenStreetMap.
Coordonnées en pixels de donnees/place_brute.png (10 par mètre, nord en haut). Chaque bord est une droite mesurée en plusieurs points de la photo.
Carte : donnees/osm_bellecour.json (© contributeurs OpenStreetMap, ODbL), extraite par lire_osm.py."""
import json
import numpy as np
from PIL import Image, ImageDraw
N = lambda x: (x, 1082 + .3895 * (x - 1873))      # trottoir des immeubles, côté nord
P = lambda x: (x, 1173 + .388 * (x - 1839))       # bord de la place, côté nord (au sud de la piste cyclable)
SEP = lambda x: (x, 1150 + .392 * (x - 1847))     # muret entre chaussée et piste cyclable
EO = lambda y: (3700 - .4015 * (y - 3357), y)     # quai est, côté place
EE = lambda y: (3857 - .4035 * (y - 3232), y)     # quai est, côté immeubles
SP = lambda x: (x, 2991 + .2805 * (x - 1296))     # côté sud, bord de la place
SI = lambda x: (x, 3140 + .265 * (x - 1318))      # côté sud, trottoir des immeubles
ROUTES = {
    'nord': [N(1616), N(3976), (4106, 1934), (4540, 2064), (5000, 2240), (5349, 2374), (5349, 2497), (4965, 2348), (4428, 2140), (4290, 2087), P(4178), P(1839), (1765, 1172), (1680, 1130), (1575, 1075)],
    'chambonnet': [N(1620), (1120, 760), (895, 652), (700, 566), (640, 690), (860, 780), (1060, 872), (1575, 1075)],
    'herriot': [(4000, 1900), (4022, 1809), (4045, 1720), (4075, 1225), (4165, 1225), (4140, 1720), (4117, 1809), (4098, 1930)],
    'est': [(4176, 2050), EO(2127), EO(3560), (3600, 3600), EE(3590), EE(2130), (4300, 2080)],
    'sud': [(560, 2742), (1000, 2895), (1100, 2915), SP(1160), SP(3500), (3618, 3560), (3713, 3590), (3700, 3700), SI(3560), SI(1318), (1140, 3098), (560, 2890)],
    'sud_est': [(3618, 3560), (3713, 3590), (3718, 3700), (3762, 3790), (3840, 3868), (4260, 4020), (4230, 4100), (3800, 3945), (3700, 3850), (3640, 3760), (3560, 3700)],
    'ouest_bus': [(1700, 1100), (1687, 1175), (1305, 2102), (1265, 2202), (1217, 2310), (1012, 2800), (1000, 2900), (1150, 2960), (1122, 2902), (1096, 2843), (1092, 2790), (1244, 2426), (1327, 2206), (1747, 1204), (1775, 1160), (1770, 1110)],
    'ouest_immeubles': [(1640, 1090), (1634, 1156), (1240, 2106), (1197, 2193), (1130, 2230), (1148, 2189), (1172, 2140), (1590, 1089), (1600, 1040)],
    'ouest_carrefour': [(1172, 2140), (1146, 2186), (1090, 2180), (1050, 2225), (1115, 2285), (1220, 2300), (1290, 2290), (1327, 2206), (1265, 2202), (1240, 2106)],
    'ouest_passage': [(1577, 1322), (1628, 1335), (1600, 1400), (1545, 1385)]}
ILOTS = [[(1634, 1156), (1687, 1175), (1622, 1322), (1612, 1338), (1590, 1346), (1568, 1338), (1563, 1318)],
         [(1545, 1385), (1592, 1403), (1305, 2102), (1265, 2202), (1248, 2226), (1222, 2230), (1204, 2214), (1197, 2193)]]  # terre-pleins ouest
PLACE = [P(1839), P(4178), EO(2127), EO(3520), (3600, 3575), SP(3480), SP(1160), (1122, 2902), (1096, 2843), (1092, 2790), (1244, 2426), (1327, 2206), (1747, 1204), (1775, 1172)]
# Murets de granit qui protègent les pistes ; ils s'ouvrent aux passages et aux rues. Centre de la piste de Chambonnet : carte récente.
CHAMB = [(895, 674), (1031, 739), (1120, 782), (1579, 984), (1667, 1021), (1853, 1098)]
MURETS_PISTE = [[SEP(1850), SEP(2960)], [SEP(3068), SEP(3495)], [SEP(3610), SEP(3950)], [SEP(4030), SEP(4176)], [(1023, 756), (1113, 799), (1560, 996)], [(1672, 1043), (1815, 1103)]]
# Lignes de piste : tracé, trait et vide en m, largeur en m ; décalées du trottoir sud pour la bande cyclable vers l'est
BSUD = lambda x: (x, SI(x)[1] - 18)
LIGNES_PISTE = [(CHAMB, 1.5, 1.5, .10), ([BSUD(1380), BSUD(3180)], 1.5, 1.5, .12), ([BSUD(3190), BSUD(3520)], 40, 0, .12)]
N_, E_, S_ = (-93, -36), (-36, 93), (97, 26)
VELOS = [(x, SEP(x)[1] + 13 + (x < 3000) * 2, N_) for x in (1865, 2087, 2164, 2420, 2700, 3110, 3430, 3700, 3900, 4139)] + [(x, SI(x)[1] - 9, S_) for x in range(1420, 3560, 240)] + \
        [(980, 703, N_), (1300, 852, N_), (1750, 1048, N_), (1090, 780, (93, 40)), (1420, 922, (93, 40)), (1700, 1042, (93, 40))] + [(1597 - .398 * (y - 1089) + 11, y, (-41, 100)) for y in (1240, 1500, 1760, 2020)]
LAMPES_PHOTO = [(3982, 1893), (4210, 1968), (4345, 2000), (4470, 2160), (4335, 2125)]  # mâts du carrefour nord-est, absents de la carte ; positions déduites
def carte(don): return json.load(open(don + '/osm_bellecour.json', encoding='utf8'))
def rues_voisines(don, sd, faites, pm=5):
    """Autres rues : axe de la carte récente, recalé et élargi d'après l'ancien relevé, à largeur constante, donc à bords droits."""
    H, W = sd.shape; im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); lire = lambda q: sd[np.clip((q[:, 1] / 2).astype(int), 0, H - 1), np.clip((q[:, 0] / 2).astype(int), 0, W - 1)]
    for r in carte(don)['rues']:
        q = np.array(r['trace'], float); L = []
        for a, b in zip(q, q[1:]):
            l = np.linalg.norm(b - a)
            if l < 30: continue
            u = (b - a) / l; n = np.array([-u[1], u[0]]); s = np.arange(5, l, 10); o = np.arange(-40, 41, 2); v = np.array([lire(a + u * s[:, None] + n * k) for k in o]); m = v.max(0); g = m > .8
            if g.sum() * 10 < 60 or g.mean() < .3: continue
            L.append((a, b, n, float(np.median(o[v.argmax(0)][g])), float(np.median(m[g]))))
        if not L: continue
        de = np.median([x[3] for x in L]); w = float(np.clip(np.median([x[4] for x in L]), 1.6, 5)) * 10
        for a, b, n, *_ in L:
            a, b = a + n * de, b + n * de; u = (b - a) / np.linalg.norm(b - a); a, b = a - u * w * .4, b + u * w * .4; d.polygon([tuple(p / 2) for p in (a + n * w, b + n * w, b - n * w, a - n * w)], fill=1)
    return np.asarray(im) > 0
