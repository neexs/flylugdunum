"""Plan de la rue de la République, de Bellecour à la rue Neuve. Pixels de donnees/republique/place_brute.png (10 par mètre, nord en haut).
Au nord de la rue Grenette : chaussée des bus entre deux trottoirs dallés. Au sud : sol piéton de mur à mur, puis la place et son bassin.
Carte : donnees/osm_republique.json (© contributeurs OpenStreetMap, ODbL)."""
import json
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
O_ = lambda y: (1120 - .0397 * (y - 230), y)   # bordure ouest de la chaussée, alignée à 30 cm près sur 200 m
E_ = lambda y: (1214 - .0395 * (y - 240), y)   # bordure est
def bande(axe, l, l2=None):
    """Rue à bords droits autour d'un axe : largeurs en pixels de part et d'autre."""
    a = np.array(axe, float); d = np.gradient(a, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([-d[:, 1], d[:, 0]], 1); return [tuple(p) for p in np.concatenate([a + n * l, (a - n * (l2 or l))[::-1]])]
ROUTES = {
    'republique_nord': [O_(-30), E_(-30), E_(2130), (1172, 2205), (1240, 2245), (1240, 2345), O_(2345)],
    'grenette': [(-60, 2430), (946, 2351), (1050, 2342), (1240, 2245), (1955, 2245), (1955, 2400), (1337, 2402), (1088, 2412), (946, 2423), (-60, 2502)],
    'gentil': bande([(-40, 822), (104, 811), (1960, 671)], 27),
    'ferrandiere': bande([(-60, 3910), (144, 3895), (713, 3862), (1039, 3843), (1960, 3803)], 29),
    'henri_germain': bande([(-60, 1982), (985, 1957)], 26)}
ILOTS, PLACE, MURETS_PISTE, LIGNES_PISTE, VELOS = [], [], [], [], []
# Sol dallé, de façade à façade
PIETON = [[(1066, -20), (1301, -20), (1218, 1800), (1212, 2230), (1182, 2470), (1150, 2950), (1122, 3920), (1088, 4870), (1196, 4905), (1193, 5000), (1169, 5350), (1153, 5925), (1140, 6060), (925, 6265), (846, 6470), (636, 6470), (650, 6330), (712, 6040), (655, 5860), (665, 5550), (690, 5300), (742, 5010), (852, 4900), (862, 4830), (882, 4400), (905, 4250), (916, 3600), (922, 3500), (957, 2450), (976, 2330)]]
AXE = [(1177, -20), (1088, 2230), (1070, 2470), (970, 4870), (930, 5400), (905, 5900), (830, 6050), (745, 6470)]
REFERENCES = {'bitume': (2230, 2290, 1080, 1130), 'dalle': (900, 1000, 1190, 1230)}  # zones propres et au soleil : y0, y1, x0, x1
# Morceaux de dallage : nom, zone, référence au soleil, attachement à la place dans la largeur, axe de pose
DALLES = [('dalle_place', [[(600, 4880), (1300, 4880), (1300, 6035), (560, 6035)]], (5150, 5350, 1090, 1160), 2e-6, [(1196, 4905), (1193, 5000), (1169, 5350), (1153, 5925), (1149, 6040)])]
# Rue dallée : (zone lue au soleil, zone à couvrir) ; au nord de Grenette, au sud, puis vers Bellecour
NORD_, SUD_ = [(600, -20), (1400, -20), (1400, 2350), (840, 2350)], [(840, 2350), (1400, 2350), (1400, 4880), (840, 4880)]
PROFILS = [('dalle', [(NORD_, NORD_), (SUD_, SUD_), (SUD_, [(560, 6035), (1200, 6035), (1200, 6470), (560, 6470)])], (900, 1000, 1190, 1230), AXE)]
CLARTES = {'pave': .185, 'dalle': .27, 'dalle_place': .29}
EXCLUS = [[(815, 5505), (1066, 5515), (1052, 5905), (812, 5895)], [(1070, 4990), (1182, 4990), (1182, 5062), (1070, 5062)], [(740, 4980), (1085, 4900), (1070, 5410), (740, 5410)], [(890, 6040), (1060, 6040), (1060, 6240), (890, 6240)], [(1185, 2150), (1295, 2150), (1295, 2210), (1185, 2210)]]
BASSINS = [[(841, 5525), (1054, 5533), (1041, 5887), (827, 5877)]]
RELIEF = dict(ROUTES=ROUTES, PLACE=PLACE, PASSAGES=[], RAMPES=[], PATIO=None, PARVIS=[], TERRE=[], TEINTES=[], FIXES=[], POCHOIRS=[], DAMIERS=[],
              LIGNES=[([(1177, 0), (1168, 314), (1154, 663)], 60, 0, .30), ([(1149, 775), (1139, 957), (1128, 1300), (1114, 1586), (1105, 1757), (1101, 1850)], 200, 0, .30)],
              ESCALIERS=[((1200, 2178), (1284, 2178), 3.6, 4.2), ((1113, 3108), (1113, 3036), 2.9, 4.0), ((1162, 5033), (1084, 5033), 3.2, 4.0)],
              ZIGZAGS=[[(1183, 560), (1200, 583), (1180, 611)], [(1139, 1534), (1159, 1563), (1142, 1591), (1155, 1611)], [(1127, 1811), (1147, 1837), (1125, 1860), (1145, 1889), (1125, 1909)]])
# Trolleybus : axes des voies, d'après la carte ; deux fils par voie, tenus par des haubans entre façades
CABLES = [[(1144, -30), (1055, 2230), (1052, 2375)], [(1190, -30), (1101, 2230), (1130, 2330), (1240, 2300)], [(-40, 2448), (946, 2370), (1088, 2359), (1337, 2334), (1940, 2318)], [(-40, 2482), (946, 2404), (1088, 2393), (1337, 2368), (1940, 2352)]]
HAUBANS = [((O_(y)[0] - 50, y), (E_(y)[0] + 78, y)) for y in range(90, 2200, 260)] + [((x, 2322 + (946 - x) * .078), (x, 2455 + (946 - x) * .078)) for x in range(100, 950, 260)]
TERRASSES = [('creme', (985, 2480), (965, 2690), 9), ('creme', (1060, 2480), (1050, 2680), 8), ('rouge', (1160, 5545), (1150, 5860), 6), ('creme', (925, 3960), (915, 4110), 6), ('rouge', (1240, 1420), (1250, 1250), 5)]
def carte(don): return json.load(open(don + '/osm_republique.json', encoding='utf8'))
def pietons(H, W): im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); [d.polygon([(x / 2, y / 2) for x, y in L], fill=1) for L in PIETON]; return np.asarray(im) > 0
def champ(H, W, axe=AXE):
    """Distance à l'axe de la rue (m) : les morceaux de dallage restent à leur place dans la largeur, caniveaux alignés."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); xx, yy = (xx + .5) * 2, (yy + .5) * 2; d = np.full((H, W), 1e9, np.float32)
    for (ax, ay), (bx, by) in zip(axe, axe[1:]): t = np.clip(((xx - ax) * (bx - ax) + (yy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1); d = np.minimum(d, np.hypot(xx - ax - t * (bx - ax), yy - ay - t * (by - ay)))
    return d / 10
def rues_voisines(don, bat, pm=5):
    """Autres rues : axe de la carte et largeur constante, mesurée entre les immeubles moins deux trottoirs."""
    H, W = bat.shape; db = nd.distance_transform_edt(~bat) / pm; im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); lire = lambda q: db[np.clip((q[:, 1] / 2).astype(int), 0, H - 1), np.clip((q[:, 0] / 2).astype(int), 0, W - 1)]
    for r in carte(don)['rues']:
        q = np.array(r['trace'], float); g = [(a, b) for a, b in zip(q, q[1:]) if np.linalg.norm(b - a) > 25]
        if not g: continue
        v = np.concatenate([lire(a + (b - a) * np.linspace(0, 1, 12)[:, None]) for a, b in g]); w = float(np.clip(np.median(v) - 1.7, 1.5, 4.2)) * 10
        for a, b in g:
            u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); a, b = a - u * w * .4, b + u * w * .4; d.polygon([tuple(p / 2) for p in (a + n * w, b + n * w, b - n * w, a - n * w)], fill=1)
    return (np.asarray(im) > 0) & ~pietons(H, W)
