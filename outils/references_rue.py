"""Vraies rues lyonnaises comme matière : bitume, trottoirs et sols piétons pris sur la photo aérienne 2018 de la Métropole.
Usage : python references_rue.py DONNEES DOSSIER   (après creer_relief_sol.py, qu'il faut relancer ensuite)   ->  donnees/sol_reel.png
Les pixels propres sont gardés à leur place ; ceux qui sont cachés (ombre, véhicule, arbre,
passant, peinture) sont recousus avec des morceaux propres des mêmes rues, tournés dans le sens de la voie.
Produit aussi matieres/route_d.webp et matieres/pave_d.webp, tuiles sans raccord pour le reste du quartier."""
import os, sys, json, importlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
Image.MAX_IMAGE_PIXELS = None
P, PAS, K = 40, 26, 10  # morceau et pas en pixels, pixels par mètre
ROUTE = np.array([.128, .122, .115])  # teinte du bitume au soleil dans le jeu ; le reste garde son vrai rapport à celui-ci
FEN = np.minimum(np.arange(P) + .5, P - np.arange(P) - .5); FEN = np.clip(np.minimum(FEN[:, None], FEN[None]) / 9, 0, 1).astype(np.float32)
GR = np.stack(np.meshgrid(np.arange(P) - P / 2 + .5, np.arange(P) - P / 2 + .5, indexing='ij'))
def propres(L, zone, ref, bas, haut, clair=.13, sombre=.34, ecart=.30):
    """Pixels au soleil, sans objet ni peinture : teinte et clarté proches de la référence."""
    f = np.stack([nd.gaussian_filter(L[..., i], 1.2) for i in range(3)], -1); l = f.mean(2) / ref.mean(); t = f / (f.mean(2, keepdims=True) + 1e-5) - ref / ref.mean()
    lent = nd.gaussian_filter(l, 7); v = zone & (l > bas) & (l < haut) & (abs(t).max(2) < .13) & (abs(l / (lent + 1e-4) - 1) < ecart)
    brut = nd.gaussian_filter(L.mean(2) / ref.mean(), .6); trait = (brut - nd.grey_opening(brut, size=(9, 9)) > clair) | (nd.grey_closing(brut, size=(9, 9)) - brut > sombre)  # peinture, plaques, passants
    lab, n = nd.label(trait); trait = (np.bincount(lab.ravel()) > 7)[lab] & trait; v = nd.binary_opening(v & ~nd.binary_dilation(trait, iterations=3), np.ones((9, 9))); return nd.binary_erosion(v, iterations=2)
def unifier(L, ref, garde):
    """Même lumière partout : la couleur dérive d'une prise de vue à l'autre, on n'en garde qu'une part."""
    l = L.mean(2, keepdims=True); return l * (ref / ref.mean() * (1 - garde) + L / (l + 1e-5) * garde)
def bibliotheque(L, v, sd, gx, gy, n, R, seuil=.985):
    plein = nd.uniform_filter(v.astype(np.float32), P + 14) > seuil; y, x = np.nonzero(plein[::3, ::3]); k = R.permutation(len(y))[:n]; B, D = [], []
    for y0, x0 in zip(y[k] * 3, x[k] * 3):
        a = np.array([gy[y0 // 2, x0 // 2], gx[y0 // 2, x0 // 2]]); a /= np.linalg.norm(a) + 1e-6; c = GR[0][None] * a[:, None, None] + GR[1][None] * np.array([-a[1], a[0]])[:, None, None] + np.array([y0, x0])[:, None, None]
        m = P; u = L[max(0, y0 - m):y0 + m, max(0, x0 - m):x0 + m]; c = c - np.array([max(0, y0 - m), max(0, x0 - m)])[:, None, None]; B.append(np.stack([nd.map_coordinates(u[..., i], c, order=3, mode='nearest') for i in range(3)], -1)); D.append(sd[y0 // 2, x0 // 2])
    return np.array(B, np.float32), np.array(D, np.float32), int(plein.sum())
def recoudre(L, v, zone, sd, gx, gy, B, D, R, poids=2e-6):
    """Remplit zone & ~v, morceau par morceau : celui qui prolonge le mieux ce qui est déjà posé."""
    H, W = v.shape; o = L.copy(); cert = np.clip(nd.gaussian_filter(nd.binary_erosion(v, iterations=4).astype(np.float32), 2) * 1.02, 0, 1) * v; o[cert < .01] = 0; vide = zone & ~v; b2 = B[:, ::2, ::2].reshape(len(B), -1); bb = (B[:, ::2, ::2] ** 2).sum(-1).reshape(len(B), -1); moy = B.mean((1, 2)); n = 0
    m = int(P * .75)
    for y00 in range(m, H - m, PAS):
        for x00 in range(m, W - m, PAS):
            y0, x0 = y00 + int(R.integers(-3, 4)), x00 + int(R.integers(-3, 4));  # décalage propre à chaque morceau
            y0, x0 = min(max(y0, m), H - m), min(max(x0, m), W - m); s = np.s_[y0 - m:y0 + m, x0 - m:x0 + m]
            if not vide[s].any(): continue
            a = np.array([gy[y0 // 2, x0 // 2], gx[y0 // 2, x0 // 2]]); a /= np.linalg.norm(a) + 1e-6; q = np.array([-a[1], a[0]]); c = (GR[0][None] * a[:, None, None] + GR[1][None] * q[:, None, None])[:, ::2, ::2]; iy, ix = np.rint(c[0] + y0).astype(int), np.rint(c[1] + x0).astype(int)
            w = cert[iy, ix].ravel(); w = w * (w > .5); t = o[iy, ix]; e = bb @ w - 2 * b2 @ (t * w.reshape(P // 2, P // 2)[..., None]).ravel() + (w * (t ** 2).sum(-1).ravel()).sum(); sw = w.sum()
            e = e / (sw + 1) + poids * np.minimum(abs(D - sd[y0 // 2, x0 // 2]), 6) ** 2; k = R.choice(np.argsort(e)[:(14 if poids < 1e-3 else 45) if sw > 20 else 300 if poids < 1e-3 else 60])
            g = np.ones(3, np.float32)
            if sw > 20: mc = (t * w.reshape(P // 2, P // 2)[..., None]).sum((0, 1)) / sw; mb = (B[k, ::2, ::2] * w.reshape(P // 2, P // 2)[..., None]).sum((0, 1)) / sw; g = np.clip((mc / mb) ** .8, .8, 1.25)
            yy, xx = np.mgrid[y0 - m:y0 + m, x0 - m:x0 + m]; r = np.stack([(yy - y0) * a[0] + (xx - x0) * a[1], (yy - y0) * q[0] + (xx - x0) * q[1]]) + P / 2 - .5
            f = nd.map_coordinates(FEN, r, order=1, cval=0); z = np.stack([nd.map_coordinates(B[k, ..., i], r, order=1, mode='nearest') for i in range(3)], -1); cs = cert[s]; p = f * (1 - cs); o[s] = np.where((p > 0)[..., None], (o[s] * np.maximum(cs, 1e-4)[..., None] + z * g * p[..., None]) / (np.maximum(cs, 1e-4) + p)[..., None], o[s]); cert[s] = np.minimum(1, cs + p); n += 1
    lib = np.median(moy, 0); return np.where(cert[..., None] > .02, o, lib), n
def tuile(B, R, dst, T=1024):
    """Tuile sans raccord cousue avec les morceaux, enregistrée en rapport à la moyenne."""
    S = np.zeros((T, T, 3), np.float32); W = np.zeros((T, T), np.float32); d = B - B.mean((1, 2), keepdims=True) * .75 - B.mean((0, 1, 2)) * .25; w = FEN ** 1.0
    for q in range(6000):
        b = np.rot90(d[R.integers(len(d))], int(R.integers(4))); iy, ix = np.ix_((R.integers(T) + np.arange(P)) % T, (R.integers(T) + np.arange(P)) % T); S[iy, ix] += b * w[..., None]; W[iy, ix] += w ** 2
    r = 1 + S / np.sqrt(W + 1e-3)[..., None] / B.mean((0, 1, 2)); Image.fromarray(np.clip(np.sqrt(np.clip(r, 0, 4)) / 2 * 255, 0, 255).astype(np.uint8)).save(dst, quality=88, method=6)
def profil(L, zones, axe, r, champ):
    """Rue dallée surtout à l'ombre : son profil réel en travers (caniveaux, bandes), lu au soleil tous les 10 cm, est étiré sur sa longueur."""
    H, W = L.shape[:2]; ch = np.asarray(Image.fromarray(champ).resize((W, H), Image.BILINEAR)); o = np.zeros_like(L); R = np.random.default_rng(4); l = nd.gaussian_filter(L.mean(2), .8) / r.mean(); k = np.clip((ch * 10).astype(int), 0, 299)
    for lire, poser_ in zones:
        v = lire & (l > .62) & (l < 1.5); p = np.full((300, 3), np.nan); idx = np.argsort(k[v], kind='stable'); kv, C = k[v][idx], L[v][idx]; b = np.searchsorted(kv, np.arange(301))
        for i in range(300):
            if b[i + 1] - b[i] > 400: p[i] = np.median(C[b[i]:b[i + 1]], 0)
        ok = np.isfinite(p[:, 0]); x = np.arange(300); p = np.stack([np.interp(x, x[ok], p[ok, c]) for c in range(3)], 1); lisse = np.stack([nd.gaussian_filter1d(p[:, c], 9, mode='nearest') for c in range(3)], 1); p = r * (.35 * lisse / r + .65) * np.clip(p / lisse, .6, 1.3) ** 1.2  # bandes nettes, dérives adoucies
        o[poser_] = p[k[poser_]]; print('profil lu sur', int(ok.sum()), 'bandes de 10 cm')
    b1, b2, b3 = [nd.zoom(R.normal(0, 1, (H // s + 3, W // s + 3)), s, order=1)[:H, :W] for s in (4, 14, 60)]; return o * np.clip(1 + .035 * b1 + .04 * b2 + .05 * b3, .7, 1.3)[..., None]
def emprunter(r, f='donnees/morceaux_route.npz'):
    """Morceaux de vrai bitume relevés autour de Bellecour, ramenés à l'exposition de la photo en cours."""
    if not os.path.exists(f):
        L = np.power(np.asarray(Image.open('donnees/place_brute.png')).astype(np.float32) / 255, 2.2); sd = np.load('donnees/sd_place.npy'); H, W = sd.shape; L = L[:H * 2, :W * 2]; rb = np.median(L[3130:3200, 3815:3850].reshape(-1, 3), 0); gy, gx = np.gradient(nd.gaussian_filter(sd, 5))
        v = propres(L, np.kron(sd > .15, np.ones((2, 2), bool)), rb, .70, 1.28); B, D, _ = bibliotheque(unifier(L, rb, .35), v, sd, gx, gy, 700, np.random.default_rng(12)); np.savez_compressed(f, B=B / rb, D=D)
    z = np.load(f); return (z['B'] * r).astype(np.float32), z['D']
def un_sol(L, sd, nom, z, zl, r, b, h, poids, secours, mat):
    gy, gx = np.gradient(nd.gaussian_filter(sd, 5)); R = np.random.default_rng(12); dur = cb.Q == 'bellecour'; L0 = L; v = propres(L, z, r, b, h, .13 if nom == 'route' and dur else .3 if nom == 'route' else .5 if dur or poids > 1e-3 else .9, *(() if dur or nom == 'route' else (.16, .3) if poids > 1e-3 else (.8, .6))); L = unifier(L, r, .35 if dur else .2); l = L.mean(2); f = nd.gaussian_filter(l * v, 25) / (nd.gaussian_filter(v.astype(np.float32), 25) + 1e-3); L = L * np.clip((r.mean() / np.maximum(f, 1e-3)) ** .35, .7, 1.4)[..., None]; B, D, n = bibliotheque(L, v, sd, gx, gy, 700 if dur else 1500, R, .985 if dur else .90 if poids > 1e-3 else .955)
    if len(B) < 60 and nom == 'route' and not dur: B, D = emprunter(r); n = 0  # rue à l'ombre : bitume propre de Bellecour, même prise de vue
    elif len(B) < 60: vb = propres(L0, secours, r, .5, 1.8, .9, .8, .6); B, D, n = bibliotheque(L, vb, sd, gx, gy, 700, R, .955)
    B = np.concatenate([B, B[:, :, ::-1]]); D = np.concatenate([D, D]); q, m = recoudre(L, v, zl, sd, gx, gy, B, D, R, poids)
    c = 2.1 if nom == 'route' else 1.8 if dur else .95 if poids > 1e-3 else 1.15; rel = lambda x: (lambda l: x / np.maximum(l, 1e-4) * r.mean() * np.exp(np.clip(np.log(np.maximum(l, 1e-4) / r.mean()) * c, -1.1, .8)))(x.mean(-1, keepdims=True)); q = rel(q); B = rel(B)  # la photo aérienne est voilée : contraste rendu
    if nom in ('route', 'pave') and cb.Q == 'bellecour': tuile(B, R, os.path.join(mat, nom + '_d.webp'))
    return q.astype(np.float32), B.mean((0, 1, 2)), f'{nom} : propre {v.sum() / z.sum():.2f}, {len(B)} morceaux, {m} posés'
def poser(nette, sd, garde, bat, pieton, don, dos):
    """nette : photo nettoyée (10 px/m). garde : la place, laissée telle quelle. Renvoie l'image complétée et les teintes moyennes."""
    H, W = nette.shape[:2]; gros = lambda a: np.kron(a, np.ones((2, 2), bool))[:H, :W]; L = np.power(np.asarray(Image.open(cb.dq(don) + '/place_brute.png'))[:H, :W].astype(np.float32) / 255, 2.2)
    route = gros(sd > .15); large = gros(nd.binary_dilation(sd > 0, iterations=3)); utile = gros(~nd.binary_erosion(bat, iterations=8) & ~garde); libre = gros(~nd.binary_dilation(bat, iterations=2)); pi = gros(pieton); o = np.zeros_like(L); T = {}
    ref = lambda z: np.median(L[z][(lambda l: (l > np.percentile(l, 55)) & (l < np.percentile(l, 92)))(L[z].mean(1))], 0)
    def clair(y0, y1, x0, x1): return np.median(L[y0:y1, x0:x1].reshape(-1, 3), 0)
    pb = importlib.import_module('plan_' + cb.Q); RF = getattr(pb, 'REFERENCES', {'bitume': (3130, 3200, 3815, 3850), 'dalle': (3150, 3230, 3900, 3990)}); rb, rt = clair(*RF['bitume']), clair(*RF['dalle']); rd = rt; ch = pb.champ(*sd.shape) if hasattr(pb, 'champ') else sd
    rt = rt.mean() * (.45 * rt / rt.mean() + .55 * rb / rb.mean()); gain = ROUTE / rb; print('bitume réel', rb.round(3), 'trottoir réel', rt.round(3), 'rapport', (rt / rb).round(2))
    dalles = [('dalle', pi & libre, pi & utile, rd, .60, 1.8, 2e-6 if ch is sd else 2e-2, ch)]
    if hasattr(pb, 'DALLES'):  # sols dallés distincts, chacun avec ses morceaux et son sens de pose
        zone = lambda G: np.any([np.asarray((lambda im: (ImageDraw.Draw(im).polygon([(x, y) for x, y in g], fill=1), im)[1])(Image.new('L', (W, H)))) > 0 for g in G], 0)
        ex_ = zone(pb.EXCLUS); profils = [(n, [((lambda a, b: (pi & libre & zone([a]) & ~ex_, pi & utile & zone([b])))(a, b)) for a, b in z], clair(*rf), pb.champ(*sd.shape, axe)) for n, z, rf, axe in getattr(pb, 'PROFILS', [])]; dalles = [(n, pi & libre & zone(z) & ~ex_, pi & utile & zone(z), clair(*rf), .62, 1.5, po, pb.champ(*sd.shape, axe)) for n, z, rf, po, axe in pb.DALLES]
    lots = [('route', route, large & utile, rb, .70, 1.28, 2e-6), ('pave', ~route & libre & ~pi & utile, ~route & utile & ~pi, rt, .62, 1.4, 2e-6)]; lots = [(*l, sd) for l in lots] + dalles
    with ProcessPoolExecutor(3) as ex: F = [ex.submit(un_sol, L, l[7], *l[:7], ~route & libre & utile, os.path.join(dos, '..', 'matieres')) for l in lots]; res = [f.result() for f in F]
    for (nom, z, zl, *_), (q, moy, txt) in zip(lots, res): ci = getattr(pb, 'CLARTES', {}).get(nom); k_ = ci / (moy * gain).mean() if ci else 1.; print(txt); o = np.where((zl if nom != 'route' else route)[..., None], q * k_, o); T[nom] = moy * gain * k_
    if hasattr(pb, 'PROFILS'):
        for n, z, r_, c_ in profils: q = profil(L, z, pb.AXE, r_, c_); m = np.any([b for _, b in z], 0) & ~route; k_ = pb.CLARTES[n] / (q[m].mean(0) * gain).mean(); o = np.where(m[..., None], q * k_, o); T[n] = q[m].mean(0) * gain * k_
    vide = o.sum(2) == 0; o = np.clip(o * gain, 0, 1); im = np.where((utile & ~vide)[..., None], np.power(o, 1 / 2.2) * 255, np.where(gros(garde)[..., None], nette, np.power(T['pave'], 1 / 2.2) * 255)); return np.clip(im, 0, 255).astype(np.uint8), T
def main(don, dos):
    sd = np.load(cb.dq(don) + '/sd_place.npy'); H, W = sd.shape; cl = np.asarray(Image.open(dos + '/' + cb.nq('place_fin.png')))[::-1][..., 1]; info = json.load(open(dos + '/infos.json')); mq = np.asarray(Image.open(dos + '/masque.png')); x0, y0, x1, y1 = cb.ZONE_PHOTO
    i, j = int((x0 - info['x0']) * 2), int((y0 - info['y0']) * 2); m = mq[j:j + int((y1 - y0) * 2), i:i + int((x1 - x0) * 2)][::-1]; bat = np.asarray(Image.fromarray(m[..., 0]).resize((W, H), 0)) > 200
    o, T = poser(np.asarray(Image.open(cb.dq(don) + '/place_nette.png')).copy(), sd, cl > 190, bat, cl < 50, don, dos); Image.fromarray(o).save(cb.dq(don) + '/sol_reel.png'); print({k: v.round(3).tolist() for k, v in T.items()})
if __name__ == '__main__': main(*sys.argv[1:3])
