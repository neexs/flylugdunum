"""Vrai sol du quartier de Bellecour : photo aérienne 2018 redressée à 10 cm, puis nettoyée.
Usage : python creer_place.py ARCHIVE.zip DONNEES DOSSIER   ->  places.glb"""
import sys, os, io, re, json, zipfile
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
Image.MAX_IMAGE_PIXELS = None
X0, Y0, X1, Y1 = cb.ZONE_PHOTO; K = 10  # pixels par mètre
def mosaique(arch, don):
    f = cb.dq(don) + '/place_brute.png'; g = cb.dq(don) + '/place_sol.npz'
    if os.path.exists(f): return np.asarray(Image.open(f)).copy(), np.load(g)['T']
    z = zipfile.ZipFile(arch); n = next(n for n in z.namelist() if n.endswith('.gml') and '_TIN_' in n); base = n.rsplit('/', 1)[0] + '/'; s = z.read(n).decode('utf8', 'replace'); uv, G = {}, {}
    for t in re.findall(r'<app:ParameterizedTexture>.*?</app:ParameterizedTexture>', s, re.S):
        img = re.search(r'<app:imageURI>([^<]+)', t)[1]
        for k, v in re.findall(r'ring="#([^"]+)">([^<]+)', t): uv[k] = (img, v)
    for k, v in re.findall(r'<gml:LinearRing gml:id="([^"]+)">\s*<gml:posList[^>]*>([^<]+)', s):
        if k in uv: q = G.setdefault(uv[k][0], ([], [])); q[0].append(np.array(v.split()[:9], float).reshape(3, 3)); q[1].append(np.array(uv[k][1].split()[:6], float).reshape(3, 2))
    W, H = int((X1 - X0) * K), int((Y1 - Y0) * K); M = np.zeros((H, W, 3), np.uint8); T = []
    for img, (v, t) in G.items():
        v = cb.local(np.concatenate(v)); t = np.concatenate(t); R = v.reshape(-1, 3, 3); k = (R[:, :, 0].max(1) > X0) & (R[:, :, 0].min(1) < X1) & (R[:, :, 1].max(1) > Y0) & (R[:, :, 1].min(1) < Y1)
        if not k.any(): continue
        T.append(R[k]); im = Image.open(io.BytesIO(z.read(base + img))).convert('RGB'); S = np.array(im.size); A = np.linalg.lstsq(np.c_[v[:, :2], np.ones(len(v))], np.stack([t[:, 0] * S[0], (1 - t[:, 1]) * S[1]], 1), rcond=None)[0]
        D = np.array([[1 / K, 0, 0], [0, -1 / K, 0], [X0, Y1, 1]]) @ A; o = np.asarray(im.transform((W, H), Image.AFFINE, (D[0, 0], D[1, 0], D[2, 0], D[0, 1], D[1, 1], D[2, 1]), Image.BICUBIC)); m = (M.max(2) < 8); M[m] = o[m]
    T = np.concatenate(T); Image.fromarray(M).save(f); np.savez_compressed(g, T=T); return M, T
def hauteurs(don, dos, pas=.5):
    """Relief (immeubles, arbres) et sol, nord en haut, à 50 cm."""
    info = json.load(open(dos + '/infos.json')); i, j = int((X0 - info['x0']) * 4), int((Y0 - info['y0']) * 4); w, h = int((X1 - X0) * 4), int((Y1 - Y0) * 4)
    z = np.load(don + '/objets_rue.npz')['z'][j:j + h, i:i + w].astype(np.float32); s = np.kron(np.load(don + '/altitude_sol.npy'), np.ones((4, 4), np.float32))[j:j + h, i:i + w]
    s = np.where(s < -900, np.nan, s); s = np.where(np.isnan(s), np.nanmedian(s), s); z = np.where(z < -90, s, z); r = lambda a, f: f(a.reshape(h // 2, 2, w // 2, 2), (1, 3))[::-1]
    mq = np.asarray(Image.open(dos + '/masque.png'))[j // 2:(j + h) // 2, i // 2:(i + w) // 2][::-1]; mq = mq.copy(); mq[..., 1] = np.load(cb.dq(don) + '/plan_rues.npy')[::-1] if os.path.exists(cb.dq(don) + '/plan_rues.npy') else mq[..., 1]; return r(z, np.max), r(s, np.mean), mq
def ombre(z, s, az, el, pas=.5):
    o = np.zeros(z.shape, bool); dx, dy, t = np.sin(az), -np.cos(az), np.tan(el)
    for k in range(1, 95):
        d = k * pas; a = nd.shift(z, (-dy * k, -dx * k), order=0, mode='nearest'); o |= a > s + d * t + .4
    return o
def eclaircir(M, don, dos):
    """Retire les ombres portées : gain par couleur mesuré de part et d'autre de leur bord, détails conservés."""
    z, s, mq = hauteurs(don, dos); L = np.power(M.astype(np.float32) / 255, 2.2); H, W = z.shape; l = L.mean(2)[:H * 5, :W * 5].reshape(H, 5, W, 5).mean((1, 3)); sol = (z - s < .5) & (mq[..., 0] < 200); ll = np.log(l + .01); best = (-9,)
    c = np.s_[::2, ::2]
    for az in range(200, 246, 5):
        for el in range(38, 63, 4):
            o = ombre(z[c], s[c], np.radians(az), np.radians(el), 1.); v = sol[c]; q = np.corrcoef(o[v], -ll[c][v])[0, 1]
            if q > best[0]: best = (q, az, el)
    print('soleil de la photo : azimut', best[1], 'hauteur', best[2], 'accord', round(float(best[0]), 2)); o = ombre(z, s, np.radians(best[1]), np.radians(best[2])) & sol
    dedans, dehors = nd.distance_transform_edt(o) * .5, nd.distance_transform_edt(~o) * .5; route = nd.binary_erosion(mq[..., 1] > 140); m1, m2 = route & (dedans > 1.2) & (dedans < 7), route & (dehors > 1.2) & (dehors < 7); c3 = L[:H * 5, :W * 5].reshape(H, 5, W, 5, 3).mean((1, 3)); G = np.median(c3[m2], 0) / np.median(c3[m1], 0); print('gain mesuré sur le bitume', G.round(1))
    up = lambda a, r=Image.BILINEAR: np.asarray(Image.fromarray(a.astype(np.float32)).resize((W * 5, H * 5), r)); g = lambda x, s_: nd.gaussian_filter(x.astype(np.float32), s_)
    L = L[:H * 5, :W * 5]; lf = nd.gaussian_filter(L.mean(2), 2.); lit = sol & (dehors > .8); ref = g(l * lit, 14) / (g(lit, 14) + 1e-4); ref = np.where(g(lit, 14) > .01, ref, np.median(l[lit])); som = sol & (dedans > .6); osc = g(l * som, 3) / (g(som, 3) + 1e-4); osc = np.where(g(som, 3) > .02, osc, np.median(l[m1]))
    seuil = np.sqrt(np.clip(osc, .004, 1) * np.clip(ref, .02, 1)); w = 1 / (1 + (lf / (up(seuil) * (1 + .6 * up(np.clip(dedans / 3, 0, 1))))) ** 6) * np.clip(up(np.clip(1 - dehors / 2.2, 0, 1)) * 2.5, 0, 1) * up(nd.binary_dilation(sol, iterations=2), Image.NEAREST); w = nd.gaussian_filter(w, 1.2)
    e = np.clip(np.log(np.clip(ref * .97 / np.maximum(osc, .003), 1.05, 60)) / np.log(G.mean()), .1, 1.12); L = L * np.exp(np.log(G)[None, None] * (up(e) * w)[..., None]); lx = L.mean(2); rue = up(nd.gaussian_filter((mq[..., 1] > 33).astype(np.float32), 1)); q = lx / up(ref) ; borne_ = 1.12 + rue * 5  # hors chaussée, une ombre éclaircie ne dépasse pas le sol voisin
    k = np.where(w > .05, np.minimum(1, borne_ / np.maximum(q, 1e-3)), 1)[..., None]; L = L * (1 + (k - 1) * np.clip(w * 2, 0, 1)[..., None]); lx = L.mean(2)[..., None]; g_ = (np.clip(w * 1.4, 0, 1) * rue)[..., None]; L = L * (1 - .88 * g_) + lx * np.array([1.03, 1.0, .97]) * .88 * g_; del lf, lx, q, k, g_
    # Ce qui n'est pas du sol (houppiers, débords de toits, passants) prend la couleur du sol voisin
    bat = mq[..., 0] > 200; db = nd.distance_transform_edt(~bat) * .5; hors = nd.binary_dilation((z - s > 1.6) & ~bat, iterations=2) | (nd.distance_transform_edt(bat) * .5 > 0); hors = up(hors, Image.NEAREST) > .5
    orange = (L[..., 0] > 1.75 * L[..., 1]) & (up(db) < 5.5) & (L[..., 0] > .05); vert = (L[..., 1] > 1.06 * L[..., 0]) & (up(mq[..., 0] == 140) > .5) & (up(z - s > 1.2) > .4); hors |= nd.binary_dilation(orange, iterations=3) | nd.binary_dilation(vert, iterations=2)
    creux = up(s < nd.median_filter(s[::4, ::4], 41).repeat(4, 0).repeat(4, 1)[:H, :W] - .7) > .5; hors &= ~creux  # trémies du métro : photo gardée telle quelle
    lum = np.power(np.clip(L.mean(2), 0, 1), 1 / 2.2) * 255; pet = nd.grey_closing(lum, size=(15, 15)) - lum > 34; lab, n = nd.label(pet); aire = np.bincount(lab.ravel(), minlength=n + 1); bon = np.zeros(n + 1, bool)
    for i, q in enumerate(nd.find_objects(lab), 1): d = max(q[0].stop - q[0].start, q[1].stop - q[1].start); bon[i] = 6 < aire[i] < 260 and d < 26 and aire[i] / d ** 2 > .2
    hors |= nd.binary_dilation(bon[lab], iterations=3); return L, hors, z, s, mq
def boucher(L, hors):
    """Remplissage du fin au large, avec un peu de grain."""
    r = 2; h, w = (L.shape[0] // r) * r, (L.shape[1] // r) * r; p = L[:h, :w].reshape(h // r, r, w // r, r, 3).mean((1, 3)); b = (~hors[:h, :w]).reshape(h // r, r, w // r, r).mean((1, 3)); o = np.zeros_like(p); reste = np.ones(b.shape, np.float32)
    for s_ in (2, 5, 12, 30, 80):
        k = max(1, s_ // 4); H, W = b.shape; H2, W2 = H // k * k, W // k * k; red = lambda x: x[:H2, :W2].reshape(H2 // k, k, W2 // k, k).mean((1, 3)); gro = lambda x: np.asarray(Image.fromarray(x.astype(np.float32)).resize((W, H), Image.BILINEAR)); q = nd.gaussian_filter(red(b), s_ / k); c = np.clip(gro(q) * 3 - .15, 0, 1) * reste
        for i in range(3): o[..., i] += c * gro(nd.gaussian_filter(red(p[..., i] * b), s_ / k) / (q + 1e-5))
        reste = reste - c
    o += reste[..., None] * np.median(p[b > .9], 0); o = np.stack([np.asarray(Image.fromarray(o[..., i].astype(np.float32)).resize((L.shape[1], L.shape[0]), Image.BILINEAR)) for i in range(3)], -1); m = np.clip(nd.gaussian_filter(nd.binary_dilation(hors, iterations=2).astype(np.float32), 1.8) * 1.3, 0, 1)[..., None]
    o *= 1 + np.random.default_rng(2).normal(0, .07, m.shape); return L * (1 - m) + o * m
def voitures(L, mq, z, s):
    """Véhicules peints sur la chaussée : position, sens, gabarit et couleur ; la chaussée est rebouchée dessous."""
    H, W = mq.shape[:2]; up = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((W * 5, H * 5), Image.BILINEAR)); route = up(mq[..., 1] > 122) > .5; S = np.power(np.clip(L, 0, 1), 1 / 2.2) * 255; f = S.reshape(H, 5, W, 5, 3).mean((1, 3)); r2 = mq[..., 1] > 128
    fond = np.stack([nd.percentile_filter(np.where(r2, f[..., i], np.nanmedian(f[r2][:, i])), 45, size=17) for i in range(3)], -1); d = np.abs(S - np.stack([up(fond[..., i]) for i in range(3)], -1)).max(2); m = route & (d > 26); fin = nd.binary_opening(m, np.ones((7, 7))); m = nd.binary_closing(nd.binary_opening(nd.binary_closing(m, np.ones((5, 5))), np.ones((9, 9))), np.ones((9, 9))); lab, n = nd.label(m); V = []; eff = np.zeros(m.shape, bool)
    for i, q in enumerate(nd.find_objects(lab), 1):
        k = lab[q] == i; ar = k.sum() / 100
        if not 3.2 < ar < 34: continue
        y, x = np.nonzero(k); P = np.stack([x, y], 1) / 10.; c = P.mean(0); u = np.linalg.svd((P - c)[::7], full_matrices=False)[2]; a = (P - c) @ u.T; lo, hi = np.percentile(a, 1.5, 0), np.percentile(a, 98.5, 0); l, w = hi - lo; c = c + (lo + hi) / 2 @ u; plein = ar / (l * w + 1e-6)
        if l < 3 or w < 1.25 or plein < .55: continue
        nb = max(1, int(round(l / 5.3))) if w < 2.7 else 0; coul = np.median(S[q][nd.binary_erosion(k, iterations=3)], 0) if ar > 5 else np.median(S[q][k], 0)
        if not nb or l / nb > 6.6: continue  # bus, files collées : laissés sur la photo
        for j in range(nb): p_ = c + u[0] * ((j + .5) / nb - .5) * l; V.append([X0 + p_[0], Y1 - p_[1], np.arctan2(-u[0][1], u[0][0]), min(l / nb, 5.1), w, *coul])
        eff[q] |= k
    print(len(V), 'véhicules relevés sur la photo'); return np.array(V), nd.binary_dilation(eff, iterations=5)
def main(arch, don, dos):
    M, T = mosaique(arch, don); L, hors, z, s, mq = eclaircir(M, don, dos); L = boucher(L, hors); V, eff = voitures(L, mq, z, s); np.save(cb.dq(don) + '/voitures_place.npy', V); L = boucher(L, eff); bi = nd.gaussian_filter(np.kron((mq[..., 1] > 120).astype(np.float32), np.ones((5, 5), np.float32)), 3)[..., None]; lu = L.mean(2)[..., None]; fo = nd.gaussian_filter(lu[..., 0], 40)[..., None]; L = L * (1 - bi) + bi * (lu * np.array([.98, 1., 1.05]) * np.clip(.55 + .5 * (lu > 1.7 * fo), 0, 1)); a = (np.power(np.clip(L, 0, 1), 1 / 2.2) * 255).astype(np.uint8); Image.fromarray(a).reduce(4).save(don + '/place_apercu.jpg', quality=90)
    Image.fromarray(a).save(cb.dq(don) + '/place_nette.png')  # suite : creer_relief_sol.py
    H, W = a.shape[:2]; lots = []; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; N *= np.where(N[:, 2:] < 0, -1, 1)
    for i in (0, 1):
        for j in (0, 1):
            x0, x1, y0, y1 = max(0, W // 2 * i - 6), min(W, W // 2 * (i + 1) + 6), max(0, H // 2 * j - 6), min(H, H // 2 * (j + 1) + 6); U = np.stack([((T[..., 0] - X0) * K - x0) / (x1 - x0), ((Y1 - T[..., 1]) * K - y0) / (y1 - y0)], -1); k = (U.max(1) > 0).all(1) & (U.min(1) < 1).all(1); l = cb.Lot(); l.ajouter(T[k].reshape(-1, 3), np.arange(k.sum() * 3), N[k].repeat(3, 0), (1, 1, 1), (0, 0, 1, 1), (8, 0, 0, 0), U[k].reshape(-1, 2)); lots.append((l, cb.jpeg(a[y0:y1, x0:x1], 87)))
    cb.glb(dos + '/' + cb.nq('places.glb'), lots)
if __name__ == '__main__': main(*sys.argv[1:4])
