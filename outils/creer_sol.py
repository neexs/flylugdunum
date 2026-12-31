"""Sol propre de toute la zone, arbres oubliés et carte des lumières de rue.
Usage : python creer_sol.py arbres DONNEES DOSSIER            -> donnees/arbres_ajoutes.json (puis relancer creer_arbres et creer_rues)
        python creer_sol.py places ARCHIVE.zip DONNEES DOSSIER -> places.glb, photo fine des grandes places
        python creer_sol.py sol ARCHIVE.zip DONNEES DOSSIER   -> sol.glb, masque.png complété (rouge 70 = sol refait), lumieres.png"""
import sys, os, io, re, json, zipfile
from multiprocessing import Pool
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
Image.MAX_IMAGE_PIXELS = None
PAS = .25; RED = 3  # la photo d'origine est à 8 cm ; 24 cm suffisent avec le grain ajouté par le jeu

def donnees(don, dos):
    info = json.load(open(dos + '/infos.json')); mn = np.array([info['x0'], info['y0']]); z = np.load(don + '/objets_rue.npz')['z'].astype(np.float32); H, W = z.shape
    ext = lambda a: np.pad(a[:H, :W], ((0, max(0, H - a.shape[0])), (0, max(0, W - a.shape[1]))), 'edge')
    alt = ext(np.kron(np.load(don + '/altitude_sol.npy'), np.ones((4, 4), np.float32))); z = np.where(z < -90, nd.maximum_filter(z, 3), z); vu = (z > -90) & (alt > -900)
    return info, mn, ext, alt, np.where(vu, z - alt, 0).astype(np.float32), vu
def blocs(h, libre):
    """Volumes de plus de 2,2 m hors immeubles et arbres connus, séparés en lisses (bâtis) et rugueux (feuillage)."""
    m = nd.binary_opening((h > 2.2) & libre, np.ones((7, 7))); lab, n = nd.label(m); i = np.arange(n + 1); aire = np.bincount(lab.ravel(), minlength=n + 1) * PAS * PAS
    rug = nd.mean(np.abs(h - nd.median_filter(h, 7)) * nd.binary_erosion(m, np.ones((5, 5))), lab, i); plat = np.nan_to_num(rug) / np.maximum(1e-6, np.nan_to_num(nd.mean(nd.binary_erosion(m, np.ones((5, 5))).astype(np.float32), lab, i)))
    haut = np.nan_to_num(nd.mean(h, lab, i)); bati = (aire > 55) & (plat < .11); bati[0] = False; vert = (aire > 3) & ~bati & (haut > 2.6); vert[0] = False
    return lab, bati, vert
def cmd_arbres(don, dos):
    info, mn, ext, alt, h, vu = donnees(don, dos); r = ext(np.kron(np.asarray(Image.open(dos + '/masque_arbres.png'))[..., 0], np.ones((2, 2), np.uint8))); lib = vu & (r == 0)
    lab, bati, vert = blocs(h, lib & ~nd.binary_dilation(r > 200, np.ones((5, 5)))); v = vert[lab]; g = nd.gaussian_filter(np.where(v, h, 0), 3); yy, xx = np.nonzero((g == nd.maximum_filter(g, 19)) & (g > 2.4) & (h < 30)); L = []
    for y, x in zip(yy, xx): t = float(h[max(0, y - 6):y + 7, max(0, x - 6):x + 7].max()); L.append([float(mn[0] + (x + .5) * PAS), float(mn[1] + (y + .5) * PAS), t, float(np.clip(t * .62, 2.5, 9))])
    json.dump(L, open(don + '/arbres_ajoutes.json', 'w')); print(len(L), 'arbres hors inventaire,', int(bati.sum()), 'volumes bâtis gardés')

def flou_rapide(x, s):
    x = x.astype(np.float32); f = 1 if s < 4 else 2 if s < 10 else 8 if s < 30 else 16
    if f == 1: return nd.gaussian_filter(x, s, truncate=2.5)
    h, w = x.shape; y = np.pad(x, ((0, -h % f), (0, -w % f)), 'edge'); y = y.reshape(y.shape[0] // f, f, y.shape[1] // f, f).mean((1, 3)); y = nd.gaussian_filter(y, s / f, truncate=2.5)
    return np.asarray(Image.fromarray(y).resize((y.shape[1] * f, y.shape[0] * f), Image.BILINEAR))[:h, :w]
def eclaircir(a):
    """Photo à 24 cm sans ombres ni feuillage : ce qui est nettement plus sombre que le sol éclairé voisin prend sa couleur."""
    a = a.astype(np.float32); l = a.mean(2); g = flou_rapide; m = g(l, 45); cl = l > m; w = g(cl, 45) + 1e-3; ref = g(l * cl, 45) / w
    mal = (l < .76 * ref) | (a[..., 1] - (a[..., 0] + a[..., 2]) / 2 > 3.5); mal = nd.binary_dilation(mal, np.ones((3, 3)), 2); bon = ~mal; o = a.copy(); w1, w2, w3 = g(bon, 5), g(bon, 18), g(bon, 60)
    for c in range(3):
        x = a[..., c] * bon; f = (g(x, 60) + .5) / (w3 + .004); f = (g(x, 18) + f * .04) / (w2 + .04); f = (g(x, 5) + f * .06) / (w1 + .06); o[..., c] = f
    d = np.clip(g(mal, 1.2) * 1.4, 0, 1)[..., None]; return a * (1 - d) + o * d, mal, o
def photo(job):
    """Photo aérienne sans feuillage, ombres, passants ni voitures ; marquages au sol conservés."""
    arch, nom, M, rue, mn = job; im = Image.open(io.BytesIO(zipfile.ZipFile(arch).read(nom))).convert('RGB'); T = im.size[1]; a = np.asarray(im.reduce(RED)).astype(np.float32); hh, ww = a.shape[:2]
    # rue vue depuis la photo
    inv = np.linalg.inv(M[:2]); jx, jy = np.meshgrid((np.arange(ww) + .5) * RED, T - (np.arange(hh) + .5) * RED); p = (np.stack([jx, jy], -1) - M[2]) @ inv; q = ((p - mn) / .5).astype(int)
    ok = (q[..., 0] >= 0) & (q[..., 1] >= 0) & (q[..., 0] < rue.shape[1]) & (q[..., 1] < rue.shape[0]); R = np.zeros((hh, ww), bool); R[ok] = rue[q[..., 1][ok], q[..., 0][ok]]
    o = eclaircir(a)[0]
    return nom, cb.jpeg(np.clip(o, 0, 255).astype(np.uint8), 86)
def cmd_sol(arch, don, dos):
    info, mn, ext, alt, h, vu = donnees(don, dos); H, W = alt.shape; mq = np.asarray(Image.open(dos + '/masque_rues.png')).copy(); r = ext(np.kron(mq[..., 0], np.ones((2, 2), np.uint8)))
    lab, bati, vert = blocs(h, vu & (r < 100) & ~nd.binary_dilation(r > 200, np.ones((5, 5)))); garde = nd.binary_dilation(bati[lab], np.ones((3, 3)), 5) & (r < 200)
    eau = Image.new('L', (W, H)); d = ImageDraw.Draw(eau)
    for o in json.load(open(dos + '/../eau.json')):
        for k, an in enumerate(o['r']):
            q = np.radians(np.array(an, float)); q = ((cb.ecef(q[:, 0], q[:, 1], cb.ORIG[2]) - cb.O) @ cb.ROT.T)[:, :2]; q = (q - mn) / PAS
            if len(q) > 2: d.polygon([tuple(v) for v in q], fill=0 if k else 255)
    plein = (alt > -900) & ~garde & (np.asarray(eau) == 0); print('sol refait', round(float(plein.mean()) * W * H * PAS * PAS / 1e4), 'ha ; maillage gardé', round(float((garde & (alt > -900)).sum()) * PAS * PAS / 1e4, 1), 'ha')
    P = plein[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2).mean((1, 3)) > .5; c = mq[:P.shape[0], :P.shape[1], 0]; mq[:P.shape[0], :P.shape[1], 0] = np.where(P & (c < 70), 70, np.where(~P & (c < 200), 0, c)); Image.fromarray(mq).save(dos + '/masque.png', optimize=True)
    # Sol
    z = zipfile.ZipFile(arch); f = next(n for n in z.namelist() if n.endswith('.gml') and '_TIN_' in n); base = f.rsplit('/', 1)[0] + '/'; s = z.read(f).decode('utf8', 'replace'); uv, G = {}, {}
    for t in re.findall(r'<app:ParameterizedTexture>.*?</app:ParameterizedTexture>', s, re.S):
        img = re.search(r'<app:imageURI>([^<]+)', t)[1]
        for k, v in re.findall(r'ring="#([^"]+)">([^<]+)', t): uv[k] = (img, v)
    for k, v in re.findall(r'<gml:LinearRing gml:id="([^"]+)">\s*<gml:posList[^>]*>([^<]+)', s):
        if k in uv: g = G.setdefault(uv[k][0], ([], [])); g[0].append(np.array(v.split()[:9], float).reshape(3, 3)); g[1].append(np.array(uv[k][1].split()[:6], float).reshape(3, 2))
    rue = np.load(don + '/objets_rue.npz')['rue']; jobs, geo = [], {}
    for g, (v, t) in G.items():
        v = cb.local(np.concatenate(v)); t = np.concatenate(t); q = (v[:, :2] - mn); dans = ((q > -10) & (q < np.array([W, H]) * PAS + 10)).all(1).reshape(-1, 3).any(1).repeat(3)
        if not dans.any(): continue
        t0 = Image.open(io.BytesIO(z.read(base + g))).size; M = np.linalg.lstsq(np.c_[v[:, :2], np.ones(len(v))], t * t0, rcond=None)[0]; geo[base + g] = (v[dans], t[dans]); jobs.append((arch, base + g, M, rue, mn))
    lots = []
    with Pool(3) as pool:
        for nom, jpg in pool.imap_unordered(photo, jobs):
            v, t = geo[nom]; l = cb.Lot(); T = v.reshape(-1, 3, 3); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; n *= np.where(n[:, 2:] < 0, -1, 1)
            l.ajouter(v, np.arange(len(v)), n.repeat(3, 0), (1, 1, 1), (0, 0, 1, 1), (8, 0, 0, 0), np.stack([t[:, 0], 1 - t[:, 1]], 1)); lots.append((l, jpg))
    cb.glb(dos + '/sol.glb', lots)
    # Lumières : éclairement des lampadaires au sol (rouge) et altitude du sol (bleu), tous les 2 m
    A = alt[:H // 8 * 8, :W // 8 * 8].reshape(H // 8, 8, W // 8, 8).max((1, 3)); I = np.zeros(A.shape, np.float32); yy, xx = np.mgrid[-14:15, -14:15]
    for x, y, zz, haut in np.load(don + '/lampes.npy'):
        fx, fy = (x - mn[0]) / 2 - .5, (y - mn[1]) / 2 - .5; i, j = int(round(fx)), int(round(fy))
        if not (14 < j < I.shape[0] - 15 and 14 < i < I.shape[1] - 15): continue
        d2 = ((xx + i - fx) ** 2 + (yy + j - fy) ** 2) * 4; I[j - 14:j + 15, i - 14:i + 15] += (haut ** 2 / (haut ** 2 + d2)) ** 1.6 * np.clip(1 - np.sqrt(d2) / 27, 0, 1)
    plusbas = nd.minimum_filter(np.where(A > -900, A, 999), 9); A = np.where(A > -900, A, np.where(plusbas < 900, plusbas, 2)); Image.fromarray(np.stack([np.clip(I * 170, 0, 255), np.zeros_like(I), np.clip((A + 20) * 4, 0, 255)], -1).astype(np.uint8)).save(dos + '/lumieres.png', optimize=True)
PLACES = [(-405, -590, -50, -335)]  # Bellecour : photo gardée à 8 cm
def cmd_places(arch, don, dos):
    z = zipfile.ZipFile(arch); f = next(n for n in z.namelist() if n.endswith('.gml') and '_TIN_' in n); base = f.rsplit('/', 1)[0] + '/'; s = z.read(f).decode('utf8', 'replace'); uv, G = {}, {}
    for t in re.findall(r'<app:ParameterizedTexture>.*?</app:ParameterizedTexture>', s, re.S):
        img = re.search(r'<app:imageURI>([^<]+)', t)[1]
        for k, v in re.findall(r'ring="#([^"]+)">([^<]+)', t): uv[k] = (img, v)
    for k, v in re.findall(r'<gml:LinearRing gml:id="([^"]+)">\s*<gml:posList[^>]*>([^<]+)', s):
        if k in uv: g = G.setdefault(uv[k][0], ([], [])); g[0].append(np.array(v.split()[:9], float).reshape(3, 3)); g[1].append(np.array(uv[k][1].split()[:6], float).reshape(3, 2))
    lots = []
    for g, (v, t) in G.items():
        v = cb.local(np.concatenate(v)); t = np.concatenate(t); T = v.reshape(-1, 3, 3)
        for x0, y0, x1, y1 in PLACES:
            k = ((T[:, :, 0].max(1) > x0) & (T[:, :, 0].min(1) < x1) & (T[:, :, 1].max(1) > y0) & (T[:, :, 1].min(1) < y1)).repeat(3)
            if not k.any(): continue
            im = Image.open(io.BytesIO(z.read(base + g))).convert('RGB'); S = np.array(im.size); M = np.linalg.lstsq(np.c_[v[:, :2], np.ones(len(v))], t * S, rcond=None)[0]; q = np.array([(x, y, 1) for x in (x0, x1) for y in (y0, y1)]) @ M; q[:, 1] = S[1] - q[:, 1]
            a, b = np.clip(q.min(0), 0, S).astype(int), np.clip(q.max(0), 0, S).astype(int); a -= a % 3; b -= (b - a) % 3
            if (b - a).min() < 300: continue
            h = np.asarray(im.crop((*a, *b))).astype(np.float32); print(g, h.shape); l = h.mean(2)
            _, m3, bas = eclaircir(np.asarray(im.crop((*a, *b)).reduce(3))); gd = lambda x, mode: np.asarray(Image.fromarray(x).resize((h.shape[1], h.shape[0]), mode)).astype(np.float32); bas = gd(np.clip(bas, 0, 255).astype(np.uint8), Image.BICUBIC)
            petit = nd.grey_closing(l, size=(17, 17)) - l > 30; mal = (gd((m3 * 255).astype(np.uint8), Image.BILINEAR) > 100) | nd.binary_dilation(petit, np.ones((3, 3)), 2)
            w = np.clip(nd.gaussian_filter(mal.astype(np.float32), 2.5) * 1.4, 0, 1)[..., None]; gr = np.random.default_rng(1).normal(0, 4.5, h.shape[:2])[..., None]; h = h * (1 - w) + (bas + gr) * w
            uvp = np.stack([(t[k, 0] * S[0] - a[0]) / (b - a)[0], ((1 - t[k, 1]) * S[1] - a[1]) / (b - a)[1]], 1); l = cb.Lot(); l.ajouter(v[k], np.arange(k.sum()), (0, 0, 1), (1, 1, 1), (0, 0, 1, 1), (8, 0, 0, 0), uvp); lots.append((l, cb.jpeg(np.clip(h, 0, 255).astype(np.uint8), 87)))
    cb.glb(dos + '/places.glb', lots)
if __name__ == '__main__': {'places': cmd_places, 'arbres': cmd_arbres, 'sol': cmd_sol}[sys.argv[1]](*sys.argv[2:])
