"""Vraies façades et vrais toits, sur murs droits, d'après les photos de la maquette 2018.
Usage : python creer_facades.py ARCHIVE.zip DONNEES DOSSIER   (après convertir_batiments.py)   ->  facades.glb"""
import sys, os, io, math, pickle, zipfile
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
import mapbox_earcut as earcut
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb, nettoyer_facades as nf_
AT = 4096; PXM = {'mur': 19., 'toit': 13.}
def lire(job):
    """Redresse chaque pan : une image à plat, du bon côté, à l'échelle PXM."""
    arch, fic, L = job; im = Image.open(io.BytesIO(zipfile.ZipFile(arch).read(fic))).convert('RGB'); w, h = im.size; r = []
    for cle, genre, ab, uv in L:
        k = PXM[genre]; mn = ab.min(0); W, H = np.maximum(3, np.ceil((ab.max(0) - mn) * k)).astype(int)
        if max(W, H) > AT - 8: k *= (AT - 9) / max(W, H); W, H = np.maximum(3, np.floor((ab.max(0) - mn) * k)).astype(int)
        S = np.stack([(ab[:, 0] - mn[0]) * k, H - (ab[:, 1] - mn[1]) * k, np.ones(len(ab))], 1); M = np.linalg.lstsq(S, np.stack([uv[:, 0] * w, (1 - uv[:, 1]) * h], 1), rcond=None)[0]
        ech = math.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0])); src = im
        if ech > 1.5: f = int(round(ech)); src = im.reduce(f); M = M / f
        a = np.asarray(src.transform((int(W), int(H)), Image.AFFINE, (M[0, 0], M[1, 0], M[2, 0], M[0, 1], M[1, 1], M[2, 1]), Image.BICUBIC)).copy(); r.append((cle, genre, k, a))
    return r
def toit_devant(a, k):
    """Le toit d'en face cache-t-il le rez-de-chaussée ? (tuiles orangées en bas de la photo)"""
    h, w = a.shape[:2]
    if h < 8 * k or w < 2 * k: return False
    f = a.astype(np.float32); q = nd.uniform_filter(((f[..., 0] > 1.46 * f[..., 1]) & (f[..., 0] - f[..., 2] > 48)).astype(np.float32), int(k * 1.1)) > .45; n = 0
    for x in range(w):
        i = np.nonzero(q[int(h * .22):, x])[0]; n += len(i) > 0 and q[int(h * .22) + i[0]:, x].mean() > .5
    return n / w >= .12 and q[:int(h * .22)].mean() <= .35
def ombres(a, k):
    """Éclaire les parties à l'ombre : la teinte du mur, lue localement, est ramenée à celle du mur au soleil."""
    x = np.power(a.astype(np.float32) / 255, 2.2); h, w = x.shape[:2]; p = x[::4, ::4]; t = (max(3, int(1.5 * k / 4) * 2 + 1), max(3, int(1.9 * k / 4) * 2 + 1)); f = np.stack([nd.percentile_filter(p[..., i], 74, size=t, mode='nearest') for i in range(3)], -1); l = f.mean(2)
    h1, h2 = int(l.shape[0] * .06), max(4, int(l.shape[0] * .36)); hb = f[h1:h2].reshape(-1, 3); lh = hb.mean(1); hb = hb[lh >= np.percentile(lh, 45)]; sat = hb[:, 0] / (hb[:, 2] + .01); calme = hb[sat <= np.percentile(sat, 55)]; cible = np.median(calme, 0)  # teinte lue en haut du mur, jamais sur un toit voisin
    g = np.clip(cible / (f + .004), .75, 7); g = 1 + (g - 1) * np.clip((1 - l / cible.mean() - .10) / .18, 0, 1)[..., None]
    g = np.stack([np.asarray(Image.fromarray(nd.gaussian_filter(g[..., i], .06 * k).astype(np.float32)).resize((w, h), Image.BILINEAR)) for i in range(3)], -1); return (np.power(np.clip(x * g, 0, 1), 1 / 2.2) * 255).astype(np.uint8), np.power(cible, 1 / 2.2) * 255
def reparer(a, k):
    """Étages cachés par le toit d'en face : chaque travée est comparée à l'étage du dessus, et reprise de lui si elle n'y ressemble pas.
    Renvoie l'image, la part du bas reconstruite et une note de ressemblance (-1 : façade illisible)."""
    h, w = a.shape[:2]; a, mur = ombres(a, k)
    if h < 8.5 * k or w < 2.6 * k: return a, 0., 0., mur
    D = 3; petite = lambda im: im[:im.shape[0] // D * D, :w // D * D].astype(np.float32).mean(2).reshape(im.shape[0] // D, D, w // D, D).mean((1, 3)); l = petite(a); c = nd.uniform_filter(a.astype(np.float32), (int(.5 * k), int(.5 * k), 1)); te = c / (c.mean(2, keepdims=True) + 1); tm = mur / mur.mean(); faux = (np.linalg.norm(te - tm, axis=2) > .15) & (c.mean(2) > 62) & (te[..., 0] > tm[0] + .065); blanc = c.mean(2) > min(1.30 * mur.mean(), 236); faux |= nd.uniform_filter(blanc.astype(np.float32), (int(.5 * k), int(1.6 * k))) > .60; vert = (te[..., 1] > tm[1] + .035) & (te[..., 1] > te[..., 0] + .015) & (te[..., 1] > te[..., 2] + .06) & (c.mean(2) > 30); faux |= nd.binary_dilation(nd.uniform_filter(vert.astype(np.float32), int(.7 * k)) > .30, iterations=int(.25 * k));  # feuillage devant le mur
     # tuiles : plus orangées que le mur, jamais une vitre sombre
    B = max(1, round(w / (1.5 * k))); X = np.linspace(0, w, B + 1).astype(int)
    def ncc(y0, y1, n):
        """Ressemblance, travée par travée, entre la bande qui commence en y1 et celle de y0."""
        n //= D; p, q = l[y0 // D:y0 // D + n], l[y1 // D:y1 // D + n]; n = min(len(p), len(q)); p, q = p[:n], q[:n]; r = []
        for u, v in zip(X, X[1:]):
            u, v = max(0, u - int(.3 * k)) // D, min(w, v + int(.3 * k)) // D; P, Q = p[:, u:v] - p[:, u:v].mean(), q[:, u:v] - q[:, u:v].mean(); r.append(float((P * Q).sum() / (np.sqrt((P * P).sum() * (Q * Q).sum()) + n * (v - u) * 6.)))
        return np.array(r)
    best = (-9,)
    for y0 in range(int(.4 * k), int(h * .5), int(.4 * k)):
        for e in range(int(2.7 * k), int(4.5 * k), max(1, int(.12 * k))):
            if y0 + 2 * e > h - 2 * k: break
            r = ncc(y0, y0 + e, e); q = float(np.sort(r)[-max(1, int(np.ceil(B * .6))):].mean()) - .05 * y0 / h - 2.2 * faux[y0:y0 + e].mean()
            if q > best[0]: best = (q, y0, e)
    if best[0] < .22: return a, 1., -1., mur
    _, y0, e = best; o = a.copy(); mal = np.array([faux[y0:y0 + e, u:v].mean() > .13 for u, v in zip(X, X[1:])])
    if mal.mean() > .6: return a, 1., -1., mur
    for b in np.flatnonzero(mal):  # travée de référence elle-même cachée : on prend la bonne la plus proche
        d = min(np.flatnonzero(~mal), key=lambda z: abs(z - b)); n = X[b + 1] - X[b]; m = min(n, X[d + 1] - X[d]); y1 = h
        o[y0:y0 + e, X[b]:X[b] + m] = a[y0:y0 + e, X[d]:X[d] + m]
        if n > m: o[y0:y0 + e, X[b] + m:X[b + 1]] = o[y0:y0 + e, X[b] + m - 1:X[b] + m]
    y = y0 + e; ref = y0; perdu = mal.copy(); part = 0.
    while y < h - 2:
        c_ = [(float(np.sort(np.where(perdu, -1, ncc(y - d, y, min(e, h - y))))[-max(1, int(np.ceil((~perdu).sum() * .7))):].mean()), d) for d in range(int(.86 * e), int(1.2 * e), max(1, int(.08 * k))) if y - d >= 0] if h - y > 1.5 * k and (~perdu).any() else []
        d = max(c_)[1] if c_ and max(c_)[0] > .3 else e; n = min(d, h - y); avant = perdu.copy(); r = ncc(y - d, y, n) if n > .8 * k else np.zeros(B); perdu |= (r < np.where(perdu, .36, .14)) | np.array([faux[y:y + n, u:v].mean() > .12 for u, v in zip(X, X[1:])]) | np.array([(c[y:y + n, u:v].mean(2) < .50 * mur.mean()).mean() > .55 for u, v in zip(X, X[1:])])
        m = np.zeros((n, w), np.float32)
        for z in np.flatnonzero(perdu): m[:, X[z]:X[z + 1]] = 1
        sol = max(0, h - int(5.1 * k) - y)  # rez-de-chaussée visible : vraies vitrines et enseignes conservées
        for z in np.flatnonzero(perdu & ~avant):
            if faux[max(y, h - int(5.1 * k)):, X[z]:X[z + 1]].mean() < .30: m[sol:, X[z]:X[z + 1]] = 0
        m = nd.gaussian_filter(m, (.01, .12 * k))[..., None]; s_ = o[y - d:y - d + n]; o[y:y + n] = (s_ * m[:len(s_)] + o[y:y + n] * (1 - m)).astype(np.uint8); part = float(perdu.mean()); z0 = y // D * D; b = petite(o[z0:min(h, y + n)]); l[z0 // D:z0 // D + len(b)] = b[:len(l) - z0 // D]; y += n
    return o, part, best[0], mur
def neuve(w, h, k, mur, graine):
    """Façade illisible sur la photo : mur à la teinte de l'immeuble et fenêtres régulières, le relief est ajouté ensuite."""
    R = np.random.default_rng(graine); b = nd.gaussian_filter(R.normal(0, 1, (h, w)), .8 * k); b /= b.std() + 1e-6; im = np.clip(np.asarray(mur) * .97 * (1 + .025 * b[..., None] + R.normal(0, .012, (h, w, 1))), 0, 255); W_, H_ = w / k, h / k; F = []
    if W_ >= 2.2 and H_ > 5:
        n = max(1, round((W_ - .8) / 2.75)); lt = W_ / n; ne = max(1, round((H_ - 1.2 - 4.7) / 3.35)); he = (H_ - 1.2 - 4.7) / ne
        for i in range(ne):
            b0 = 4.7 + i * he + .35; ha = min(2.2 - .12 * i, he - .95)
            for q in range(n): F.append(((q + .5) * lt - .54, (q + .5) * lt + .54, b0, b0 + ha)); y1, y2 = int(h - b0 * k), int(h - (b0 + ha) * k); im[y2:y1, int(F[-1][0] * k):int(F[-1][1] * k)] = (74, 78, 82)
    return im.astype(np.uint8), F
def _rep(j):
    c, a, k, nom = j; o, part, note, mur = reparer(a, k)
    if note < 0: im, F = neuve(a.shape[1], a.shape[0], k, mur, c); return c, im, 1., F
    return c, o, part, None
def bandes(v, seuil, mini, maxi):
    """Intervalles où v dépasse le seuil, de longueur plausible."""
    m = np.r_[False, v > seuil, False]; d = np.flatnonzero(m[1:] != m[:-1]).reshape(-1, 2); return [(a, b) for a, b in d if mini <= b - a <= maxi]
def fenetres(a, k):
    """Plusieurs lectures de la photo ; on garde la grille la plus complète et la plus régulière."""
    def note(F):
        r = {}
        for f in F: r[(f[2], f[3])] = r.get((f[2], f[3]), 0) + 1
        return sum(n for n in r.values() if n >= 3) + .3 * sum(n for n in r.values() if n < 3)
    return max((lire_fenetres(a, k, m) for m in ('sombre', 'couleur', 'contour')), key=note)
def lire_fenetres(a, k, mode):
    """Baies lues sur la photo : rangées, puis colonnes dans chaque rangée, largeurs et hauteurs régularisées. Mètres, depuis le bas gauche."""
    l = nd.gaussian_filter(a.astype(np.float32).mean(2) / 255, 1.2); h, w = l.shape
    if h < 5 * k or w < 2.2 * k: return []
    fond = nd.percentile_filter(l[::4, ::4], 72, size=(int(1.2 * k / 4) * 2 + 1, int(3.4 * k / 4) * 2 + 1)); fond = np.asarray(Image.fromarray(fond).resize((w, h), Image.BILINEAR)); D = np.clip((fond - l) / (fond + .05), 0, 1)
    ch = a.astype(np.float32) / 255; ch = np.stack([nd.gaussian_filter(ch[..., i], 1.5) for i in range(3)], -1); ch = ch / (ch.mean(2, keepdims=True) + .04); mc = np.median(ch.reshape(-1, 3)[::7], 0)
    if mode == 'couleur': D = np.maximum(D, np.clip(np.linalg.norm(ch - mc, axis=2) * 1.5 - .14, 0, .8) * (l > .1))  # vitres claires sur enduit coloré
    D = np.where(D > .18, D, 0); F = []
    if mode == 'contour':  # montants verticaux proches l'un de l'autre, écart à la teinte du mur
        sat = np.clip(np.abs(l - np.median(l)) * 1.3, 0, 1); g = np.abs(nd.gaussian_filter(a.astype(np.float32).mean(2) / 255, (2.5, .8), order=(0, 1))) * 9; D = np.clip(nd.maximum_filter1d(g, int(.35 * k), axis=1) + .5 * sat - .12, 0, 1); D = nd.grey_opening(D, size=(int(.6 * k), int(.45 * k)))
    R = nd.gaussian_filter1d(np.sort(D, 1)[:, int(w * .45):].mean(1), .12 * k); t = R.min() + .42 * (np.percentile(R, 93) - R.min()); rang = bandes(R, t, 1.0 * k, 4.3 * k)
    for y0, y1 in rang:
        if y0 < .15 * k or y1 > h - .1 * k: y0, y1 = max(y0, int(.15 * k)), min(y1, h - int(.1 * k))
        C = nd.gaussian_filter1d(D[y0:y1].mean(0), .05 * k); s_ = max(.10, .45 * np.percentile(C, 92)); cols = bandes(nd.grey_closing(C, int(.35 * k)), s_, .55 * k, 2.4 * k); cols = [(x0, x1) for x0, x1 in cols if x0 > .12 * k and x1 < w - .12 * k]
        if not cols: continue
        lg = np.median([x1 - x0 for x0, x1 in cols]); g = []
        for x0, x1 in cols:
            if x1 - x0 > 1.65 * lg: continue
            c = (x0 + x1) / 2; la = np.clip(x1 - x0, .85 * lg, 1.15 * lg)
            if g and c - la / 2 < g[-1][1] + .18 * k: continue
            g.append((c - la / 2, c + la / 2))
        F += [(x0 / k, x1 / k, (h - y1) / k, (h - y0) / k) for x0, x1 in g]
    # Rangées manquées : mêmes colonnes que la rangée la plus complète, contraste colonnes / trumeaux
    if not F: return F
    par = {}
    for f in F: par.setdefault((f[2], f[3]), []).append(f)
    best = sorted(max(par.values(), key=len))
    if len(best) < 3: return F
    D2 = np.clip(np.abs(fond - l) / (fond + .05) + 2.2 * np.abs(nd.sobel(l, 1)) / 8, 0, 1); ix = lambda a, b: slice(max(0, int(a * k)), min(w, int(b * k))); pl_ = np.concatenate([D2[:, ix(f[0], f[1])] for f in best], 1).mean(1); vi = [D2[:, ix(a[1] + .1, b[0] - .1)] for a, b in zip(best, best[1:]) if b[0] - a[1] > .5]
    if not vi: return F
    Q = nd.gaussian_filter1d(pl_ - np.concatenate(vi, 1).mean(1), .14 * k); pris = np.zeros(h, bool)
    for f in F: pris[max(0, int(h - (f[3] + .25) * k)):int(h - (f[2] - .25) * k)] = True
    hm = float(np.median([f[3] - f[2] for f in F])); Q[pris] = 0
    for y0, y1 in bandes(Q, max(.035, .30 * np.percentile(Q, 96)), 1.2 * k, 3.6 * k):
        if h - y1 < 2.8 * k or y0 < .2 * k: continue
        F += [(f[0], f[1], (h - y1) / k, (h - y0) / k) for f in best if D2[y0:y1, ix(f[0], f[1])].mean() > .05]
    return F
BOIS = [(.030, .050, .040), (.150, .022, .028), (.022, .040, .085), (.018, .018, .020), (.210, .140, .080), (.060, .075, .080), (.300, .270, .210)]
def lecture(im, F, k, z0, W_, H_):
    """Mansarde, hauteur du rez-de-chaussée et balcons filants, lus sur la photo."""
    h, w = im.shape[:2]; l = im.astype(np.float32).mean(2) / 255; m = np.ones((h, w), bool)
    for a0, a1, b0, b1 in F: m[max(0, int(h - (b1 + .2) * k)):int(h - (b0 - .2) * k), max(0, int((a0 - .2) * k)):int((a1 + .2) * k)] = False
    r = np.array([np.median(l[y][m[y]]) if m[y].sum() > w * .15 else np.nan for y in range(h)]); r = np.where(np.isnan(r), np.nanmedian(r), r); r = nd.median_filter(r, int(.5 * k)); mur = np.median(r[int(h * .3):int(h * .7)]); bm = None
    y = 0
    while y < min(h * .32, 5.5 * k) and r[y] < .66 * mur: y += 1
    if y > 1.6 * k: bm = H_ - y / k
    rangs = sorted({round(f[2] + z0, 1) for f in F}); hr = next((b for b in rangs if b > 3.3), None); hr = float(np.clip((hr or 4.75) - .40, 3.5, 5.3))
    fil, pierre = [], []
    g = np.abs(nd.sobel(l, 0)) + np.abs(nd.sobel(l, 1)); par = {}
    for f in F: par.setdefault(round(f[2], 1), []).append(f)
    for b, L in par.items():
        L.sort()
        if len(L) < 3 or b + z0 < hr: continue
        tr = [(p[1] + .15, q[0] - .15) for p, q in zip(L, L[1:]) if q[0] - p[1] > .6]; z = lambda v0, v1, t: g[max(0, int(h - v1 * k)):max(1, int(h - v0 * k)), int(t[0] * k):int(t[1] * k)]
        n = sum(z(b + .05, b + .95, t).mean() > 1.35 * z(b + 1.15, b + 2.0, t).mean() + .02 for t in tr if z(b + 1.15, b + 2.0, t).size)
        nb = sum(z(b - 1.0, b - .12, t).mean() > 1.45 * z(b + 1.15, b + 2.0, t).mean() + .03 for t in tr if z(b + 1.15, b + 2.0, t).size and z(b - 1.0, b - .12, t).size)
        if tr and nb >= .7 * len(tr) and b + z0 - 1.1 > hr: pierre.append((b, L[0][0], L[-1][1]))
        elif tr and n >= .6 * len(tr): fil.append((b, L[0][0], L[-1][1]))
    return bm, hr, fil, pierre
def _fen(j): return j[0], fenetres(j[1], j[2])
def main(arch, don, dos):
    PH = pickle.load(open(cb.dq(don) + '/facades.pickle', 'rb')); jobs, G = {}, {}
    for c, (genre, i, gr, n, p, fic, zb) in enumerate(PH):
        t, s = cb.axes(n); ab = np.stack([p[0][0] @ t, p[0][0] @ s], 1); G[c] = (t, s, ab.min(0)); jobs.setdefault(fic, []).append((c, genre, ab, p[0][1]))
    A, CACHE_ = {}, {}
    with Pool(4) as pool:
        for r in pool.imap_unordered(lire, [(arch, f, L) for f, L in jobs.items()], 2):
            for c, g, k, a in r: A[c] = (g, k, a)
    # Lumière : même exposition pour toutes les façades d'un immeuble tournées du même côté
    L = {}
    for c, (g, k, a) in A.items():
        if g == 'mur' and a.shape[0] > 60 and a.shape[1] > 30:
            n = PH[c][3]; x = a.reshape(-1, 3)[::17].astype(float) / 255; l = x.mean(1); x = x[(l > np.percentile(l, 45)) & (l > .04)]
            if len(x) > 30: L.setdefault((PH[c][1], round(math.atan2(n[1], n[0]) / .5)), []).append((len(x), np.median(x, 0)))
    L = {k: np.average([m for _, m in v], 0, [w for w, _ in v]) for k, v in L.items()}; M = np.array(list(L.values())); lum = M.mean(1); omb = lum < .50
    lin = lambda v: np.power(v, 2.2); ref = np.array([1.10, 1.0, .82]); mur = M.max(1) - M.min(1) < .16  # murs clairs, pour lire la dominante de chaque éclairage
    wb = {o: ref / ref.mean() / (lin(M[(omb == o) & mur]) / lin(M[(omb == o) & mur]).mean(1, keepdims=True)).mean(0) if ((omb == o) & mur).any() else np.ones(3) for o in (True, False)}; print(len(L), "pans de façade, dont", int(omb.sum()), "photographiés à l'ombre", wb)
    def corriger(c, a):
        n = PH[c][3]; m = L.get((PH[c][1], round(math.atan2(n[1], n[0]) / .5))); x = lin(a.astype(np.float32) / 255); m = np.array([.62] * 3) if m is None else m; o = m.mean() < .50
        k = np.clip(lin(.70 if not o else .67) / lin(m.mean()), .45, 6.5); k = k ** (.80 if o else .85); y = x * k * wb[o]; y = np.where(y < .55, y, .55 + .45 * (1 - np.exp(-(y - .55) / .45)))
        g = y @ np.array([.3, .59, .11]); y = g[..., None] + (y - g[..., None]) * 1.12; return (np.power(np.clip(y, 0, 1), 1 / 2.2) * 255).astype(np.uint8)
    FIXE, BAS, nrep = {}, {}, 0
    for c, (g, k, a) in A.items():
        if g == 'mur': CACHE_[c] = toit_devant(a, k); BAS[c] = corriger(c, a[-int(6.5 * k):])
    with Pool(5) as pool:
        for c, o, part, F in pool.imap_unordered(_rep, ((c, corriger(c, a), k, 0) for c, (g, k, a) in list(A.items()) if g == 'mur'), 4):
            A[c] = (*A[c][:2], o); nrep += part > .3
            if F is not None: FIXE[c] = F
    print(nrep, 'façades au bas reconstruit, dont', len(FIXE), 'refaites entièrement')
    pl, x, y, hl, pos = [np.zeros((AT, AT, 3), np.uint8)], 2, 2, 0, {}
    for c in sorted(A, key=lambda c: -A[c][2].shape[0]):
        g, k, a = A[c]; h, w = a.shape[:2]
        if x + w + 4 > AT: x = 2; y += hl + 4; hl = 0
        if y + h + 4 > AT: pl.append(np.zeros((AT, AT, 3), np.uint8)); x = y = 2; hl = 0
        pl[-1][y - 2:y + h + 2, x - 2:x + w + 2] = np.pad(a, ((2, 2), (2, 2), (0, 0)), 'edge'); pos[c] = (len(pl) - 1, x, y, w, h, k); x += w + 4; hl = max(hl, h)
    with Pool(5) as pool: FEN = dict(pool.imap_unordered(_fen, ((c, pl[q][y:y + h, x:x + w].copy(), k) for c, (q, x, y, w, h, k) in pos.items() if PH[c][0] == 'mur' and c not in FIXE), 6)); FEN.update(FIXE)
    if os.environ.get('ESSAI'): pickle.dump((pl, pos, FEN, {c: PH[c][0] for c in pos}), open(cb.dq(don) + '/essai_facades.pickle', 'wb')); return
    with Pool(4) as pool:  # taches et fenêtres souillées
        P_, N_ = [], 0
        for c, o, part, n in pool.imap_unordered(nf_._net, ((c, pl[q][y:y + h, x:x + w].copy(), FEN[c], k) for c, (q, x, y, w, h, k) in pos.items() if PH[c][0] == 'mur'), 6):
            q, x, y, w, h, k = pos[c]; pl[q][y - 2:y + h + 2, x - 2:x + w + 2] = np.pad(o, ((2, 2), (2, 2), (0, 0)), 'edge'); P_.append(part); N_ += n
    print(f'murs repeints à {100 * np.mean(P_):.0f} % en moyenne,', N_, 'fenêtres reprises de leur voisine')
    lots = [cb.Lot() for _ in pl]; fers = cb.Lot(); nf = ns = nbf = nv = npo = nst = npi = 0
    for c, (q, x, y, w, h, k) in pos.items():
        genre, i, gr, n, p, _, zb = PH[c]; t, s, mn = G[c]; L_ = lots[q]
        UV = lambda ab: np.stack([(x + ab[:, 0] * k) / AT, (y + h - ab[:, 1] * k) / AT], 1)
        if genre == 'toit':
            v, tri = cb.trianguler(p, n)
            if len(tri): ab = np.stack([v @ t, v @ s], 1) - mn; L_.ajouter(v, tri, n, (1, 1, 1), np.concatenate([ab, np.ones((len(v), 2))], 1), (11, 0, gr, 0), UV(ab))
            continue
        # Repère du mur : a le long, b vers le haut, e vers la rue
        off = float(p[0][0][0] @ n); n = np.array(n, float); P3 = lambda ab, e: np.outer(ab[:, 0] + mn[0], t) + np.outer(ab[:, 1] + mn[1], s) + n * (off + e); an = [np.stack([r[0] @ t, r[0] @ s], 1) - mn for r in p]; W_, H_ = w / k, h / k; z0 = mn[1] - zb
        im = pl[q][y:y + h, x:x + w]; F = FEN[c]; bord = Image.new('L', (w, h)); dr = ImageDraw.Draw(bord); dr.polygon([(u * k, h - v * k) for u, v in an[0]], fill=1); bord = np.asarray(bord)
        dedans = lambda f, o=.08: bord[max(0, int(h - (f[3] + o) * k)):int(h - (f[2] - o) * k), max(0, int((f[0] - o) * k)):int((f[1] + o) * k)].mean() > .995 if f[3] > f[2] and f[1] > f[0] else False
        F = [f for f in F if dedans(f) and f[3] - f[2] > .8 and int(f[1] * k) > int(f[0] * k)]; bm, hr, fil, pie = lecture(im, F, k, z0, W_, H_); bas_ = H_ < 8.5  # pavillons : la photo suffit, sans balcons ni moulures
        if bas_: bm, fil, pie = None, [], []
        hz_ = lambda *v: cb.hasard(PH[c][1], round(sum(e * m for e, m in zip(v, (31, 77, 13)))))
        # Rez-de-chaussée : travées calées sur les fenêtres du premier étage
        rdc = abs(z0) < 1.2 and W_ > 3.4 and H_ > 8.5 and bord[-int(hr * k):].mean() > .97; y0 = -z0 + .04; T_ = []
        if rdc:
            ce = sorted({round((f[0] + f[1]) / 2, 2) for f in F if hr < f[2] + z0 < hr + 4.5}) or list(np.arange(W_ / max(1, round(W_ / 3)) / 2, W_, W_ / max(1, round(W_ / 3)))); g_ = [ce[0]]
            for v in ce[1:]:
                if v - g_[-1] > 1.5: g_.append(v)
            B_ = [max(.3, g_[0] - 1.7)] + [(u + v) / 2 for u, v in zip(g_, g_[1:])] + [min(W_ - .3, g_[-1] + 1.7)]; F = [f for f in F if f[2] + z0 >= hr - .15]; pc = min(range(len(g_)), key=lambda i: hz_(i, 5)) if len(g_) > 2 else -1
            for i, (u0, u1) in enumerate(zip(B_, B_[1:])):
                if u1 - u0 < 1.3: continue
                T_.append((max(u0 + .24, (u0 + u1) / 2 - 1.35), min(u1 - .24, (u0 + u1) / 2 + 1.35), y0, y0 + hr - .55, 'porte') if i == pc else (u0 + .24, u1 - .24, y0, y0 + hr - 1.08, 'vitrine'))
            T_ = [t_ for t_ in T_ if t_[1] - t_[0] > .9 and dedans(t_[:4], .02)]
        nf += len(F); tr = [np.array([(f[0], f[2]), (f[0], f[3]), (f[1], f[3]), (f[1], f[2])]) for f in F + [t_[:4] for t_ in T_]]; R = an + tr; V = np.concatenate(R); tri = earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1, 3)
        if not len(tri): continue
        fac = lambda ab: np.stack([ab[:, 0], ab[:, 1] + z0, np.full(len(ab), hr if rdc else 0.), np.full(len(ab), H_ + z0)], 1); L_.ajouter(P3(V, 0), tri, n, (1, 1, 1), fac(V), (10, 0, gr, 0), UV(V))
        def face(ab, e, nn, g_=10, f4=None, inf=None, teinte=1., lot=None, col=None):
            ab = np.array(ab, float); lot = lot or L_; lot.ajouter(P3(ab, np.array(e, float)[:, None] if np.ndim(e) else e), [0, 1, 2, 0, 2, 3], nn, col or (teinte,) * 3, fac(ab) if f4 is None else f4, inf or (g_, 0, gr, 0), UV(np.clip(ab, .06, [W_ - .06, H_ - .06])) if lot is L_ else None)
        def saillie(a0, a1, b0, b1, e, e0=0., lot=None, col=None, g_=10, bouts=True):
            """Volume en avant du mur ; sur la photo, il reprend l'image au même endroit."""
            K = dict(lot=lot, col=col, g_=g_); c_ = lambda v: None if col is None else tuple(q * v for q in col)
            face([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], e, n, **K); face([(a0, b1), (a1, b1), (a1, b1), (a0, b1)], (e, e, e0, e0), s, teinte=1.05, **K); K['col'] = c_(.6); face([(a0, b0), (a1, b0), (a1, b0), (a0, b0)], (e0, e0, e, e), -s, teinte=.55, **K)
            if bouts: K['col'] = c_(.9); face([(a0, b0), (a0, b0), (a0, b1), (a0, b1)], (e0, e, e, e0), -t, teinte=.9, **K); face([(a1, b0), (a1, b0), (a1, b1), (a1, b1)], (e, e0, e0, e), t, teinte=.9, **K)
        def creux(a0, a1, b0, b1, d, teinte=.86):
            """Tableau : les quatre faces entre le mur et le fond, à la couleur du bord voisin."""
            o = .07; k_ = len(L_.v); face([(a0 - o, b0), (a0 - o, b0), (a0 - o, b1), (a0 - o, b1)], (0, d, d, 0), t, teinte=teinte); face([(a1 + o, b0), (a1 + o, b0), (a1 + o, b1), (a1 + o, b1)], (d, 0, 0, d), -t, teinte=teinte); face([(a0, b1 + o), (a1, b1 + o), (a1, b1 + o), (a0, b1 + o)], (0, 0, d, d), -s, teinte=.6); face([(a0, b0 - o), (a1, b0 - o), (a1, b0 - o), (a0, b0 - o)], (d, d, 0, 0), s, teinte=1.05)
            for z_, v_ in enumerate((t * o, -t * o, -s * o, s * o)): L_.v[k_ + z_][:, :3] += v_
        def rambarde(a0, a1, b0, e, haut=.98):
            for q_, ee, nn, lo in (([(a0, b0), (a1, b0), (a1, b0 + haut), (a0, b0 + haut)], e, n, a1 - a0),) + ((([(a0, b0), (a0, b0), (a0, b0 + haut), (a0, b0 + haut)], (0, e, e, 0), -t, e), ([(a1, b0), (a1, b0), (a1, b0 + haut), (a1, b0 + haut)], (e, 0, 0, e), t, e)) if e > .3 else ()): face(q_, ee, nn, f4=[[0, 0, lo, 1.02], [lo, 0, lo, 1.02], [lo, 1.02, lo, 1.02], [0, 1.02, lo, 1.02]], inf=(8, 0, gr, 0), lot=fers, col=(.012, .013, .015))
        mw = np.power(np.clip(np.median(im[int(h * .25):int(h * .75)].reshape(-1, 3)[::11], 0) / 255., .2, .9), 2.2); mw = tuple(mw * 1.02)
        zinc = (.20, .215, .23); filant = lambda f: any(abs(f[2] - b) < .12 and f[0] > u - .1 and f[1] < v + .1 for b, u, v in fil + pie)
        for a0, a1, b0, b1 in F:
            d = -.27; la, ha = a1 - a0, b1 - b0; m = im[int(h - b1 * k):int(h - b0 * k), int(a0 * k):int(a1 * k)].astype(np.float32); hz = hz_(a0, b0); clair = float(m.size > 0 and m.mean() / 255 > .42); luc = bm is not None and b0 > bm - .4
            if bas_: face([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], -.12, n); creux(a0, a1, b0, b1, -.12); continue
            face([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], d, n, f4=[[0, 0, la, ha], [la, 0, la, ha], [la, ha, la, ha], [0, ha, la, ha]], inf=(12, clair, hz, 0.)); creux(a0, a1, b0, b1, d)
            hl = min(H_ - .03, b1 + (.42 if luc else .30)); el = .38 if luc else .065; lj = .20 if luc else .17
            saillie(a0 - lj, a0, b0 - .02, b1, el); saillie(a1, a1 + lj, b0 - .02, b1, el)
            if hl > b1 + .1: saillie(a0 - lj - .05, a1 + lj + .05, b1, hl - .1, el + .03); saillie(a0 - lj - .14, a1 + lj + .14, hl - .1, hl, el + .14)
            if not filant((a0, a1, b0, b1)):
                saillie(a0 - .22, a1 + .22, max(0, b0 - .16), b0 - .02, .20 if not luc else .42)
                if ha > 1.75 and not luc: rambarde(a0 - .04, a1 + .04, b0, .14, .95); ns += 1
        for b, u, v in pie: # balustrade de pierre : la photo elle-même, avancée de 60 cm
            u, v = max(.05, u - .40), min(W_ - .05, v + .40); saillie(u, v, b - 1.0, b - .06, .60, .46); saillie(u - .04, v + .04, b - .08, b + .02, .68, .40); saillie(u, v, b - 1.16, b - 1.0, .72); npi += 1
        for b, u, v in fil: # balcon filant : dalle moulurée, consoles et garde-corps continus
            u, v = max(.05, u - .45), min(W_ - .05, v + .45); saillie(u, v, b - .20, b - .04, .82); saillie(u + .04, v - .04, b - .30, b - .20, .70); rambarde(u + .04, v - .04, b - .04, .77); nbf += 1
            for q_ in np.linspace(u + .3, v - .3, max(2, int((v - u) / 1.35) + 1)): saillie(q_ - .09, q_ + .09, b - .72, b - .30, .30); saillie(q_ - .09, q_ + .09, b - .50, b - .30, .55)
        # Corniche moulurée et gouttière, le long des vrais bords hauts du mur
        P_ = an[0]; sens = 1 if cb.newell(np.c_[P_, np.zeros(len(P_))])[2] > 0 else -1
        for p_, q_ in zip(P_, np.roll(P_, -1, 0)):
            dv = q_ - p_; lo = np.linalg.norm(dv)
            if lo < 1.2 or abs(dv[1]) > .32 * lo or min(p_[1], q_[1]) < H_ - 3.2 or dv[0] * sens > 0 or min(p_[1], q_[1]) + z0 < 5: continue
            A_, D_ = (p_, q_) if p_[0] < q_[0] else (q_, p_); prof = [(-.80, 0), (-.72, .10), (-.56, .13), (-.50, .27), (-.34, .33), (-.28, .50), (-.10, .56), (-.06, .60)]
            for (o0, e0), (o1, e1) in zip(prof, prof[1:]): nn = n * (o1 - o0) - s * (e1 - e0); nn = nn / np.linalg.norm(nn); face([(A_[0], A_[1] + o0), (D_[0], D_[1] + o0), (D_[0], D_[1] + o1), (A_[0], A_[1] + o1)], (e0, e0, e1, e1), nn, lot=fers, col=tuple(v * (.80 if e1 - e0 > .08 else 1.05) for v in mw), g_=3)
            for (o0, e0), (o1, e1) in (((-.06, .56), (-.08, .72)), ((-.08, .72), (.04, .74)), ((.04, .74), (.05, 0.))): nn = n * abs(o1 - o0) + s * (.2 if e1 < e0 else 0) + 1e-4 * n; face([(A_[0], A_[1] + o0), (D_[0], D_[1] + o0), (D_[0], D_[1] + o1), (A_[0], A_[1] + o1)], (e0, e0, e1, e1), nn / np.linalg.norm(nn), lot=fers, col=zinc, g_=3)
            for a_, e_ in ((A_, -t), (D_, t)): # retours de corniche aux extrémités
                for (o0, e0), (o1, e1) in zip(prof, prof[1:]): face([(a_[0], a_[1] + o0), (a_[0], a_[1] + o0), (a_[0], a_[1] + o1), (a_[0], a_[1] + o1)], (0, e0, e1, 0), e_, lot=fers, col=tuple(v * .85 for v in mw), g_=3)
        if bm is not None and bord[int(h - bm * k) - 2:int(h - bm * k) + 2].mean() > .97: saillie(0, W_, bm - .16, bm, .52); saillie(0, W_, bm - .40, bm - .16, .30); saillie(0, W_, bm - .58, bm - .40, .14)
        if W_ > 6 and H_ > 8.5:
            ht = (bm or H_) - .75
            for u in (0, W_ - .48): 
                if bord[int(h - ht * k):, int(u * k):max(1, int((u + .48) * k))].mean() > .97: saillie(u, u + .48, y0 if rdc else 0, ht, .075)
            saillie(W_ - .20, W_ - .09, y0 if rdc else 0, H_ - .8, .19, .08, lot=fers, col=zinc, g_=3)
        if rdc:
            saillie(0, W_, y0 + hr - .30, y0 + hr - .16, .20); saillie(0, W_, y0 + hr - .16, y0 + hr - .04, .30)
            for i, (a0, a1, b0, b1, ty) in enumerate(T_):
                la, ha = a1 - a0, b1 - b0; f4 = [[0, 0, la, ha], [la, 0, la, ha], [la, ha, la, ha], [0, ha, la, ha]]; hz = hz_(a0, 3); hb_ = len(BAS[c]); z_ = BAS[c][max(0, int(hb_ - (y0 + hr - .25) * k)):max(1, int(hb_ - (y0 + hr - 1.15) * k)), int(a0 * k):int(a1 * k)].reshape(-1, 3).astype(float) / 255; col = BOIS[int(cb.hasard(PH[c][1], 40 + i // 2) * 6.99)]
                sat = (z_.max(1) - z_.min(1)) / (z_.max(1) + .05); vif = sat > .42
                if len(z_) and not CACHE_.get(c) and (vif.mean() > .25 or z_.mean() < .30): col = tuple(np.power(np.median(z_[vif] if vif.mean() > .25 else z_, 0), 2.2) * .8 + .004)
                if ty == 'porte': creux(a0, a1, b0, b1, -.42); face([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], -.42, n, f4=f4, inf=(16, 0, hz, 0), lot=fers, col=BOIS[int(hz * 4.99)]); saillie(a0 - .26, a0, y0, b1, .10); saillie(a1, a1 + .26, y0, b1, .10); saillie(a0 - .3, a1 + .3, b1, b1 + .22, .17); npo += 1; continue
                creux(a0, a1, b0, b1, -.34); face([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], -.34, n, f4=f4, inf=(13, cb.hasard(PH[c][1], i + 60), hz, 0), lot=fers, col=col); nv += 1
                if CACHE_.get(c): saillie(a0 - .10, a1 + .10, b1 + .05, b1 + .62, .15, lot=fers, col=col, g_=3)
                else: saillie(a0 - .10, a1 + .10, b1 + .05, b1 + .62, .15)
                if vif.mean() > .30 or (hz < .16 and not CACHE_.get(c)): # store en toile
                    toile = col if vif.mean() > .30 else BOIS[int(hz * 30) % 3]; h0, h1, e1 = b1 + .02, b1 - .62, 1.25; nn = s * 1.1 + n * .64; nn = nn / np.linalg.norm(nn); K = dict(lot=fers, col=toile); q4 = [[0, 0, la, 1], [la, 0, la, 1], [la, 1, la, 1], [0, 1, la, 1]]
                    face([(a0 - .1, h1), (a1 + .1, h1), (a1 + .1, h0), (a0 - .1, h0)], (e1, e1, .16, .16), nn, f4=q4, inf=(14, float(hz > .5), hz, 0), **K); face([(a0 - .1, h1 - .22), (a1 + .1, h1 - .22), (a1 + .1, h1), (a0 - .1, h1)], e1, n, f4=q4, inf=(14, float(hz > .5), hz, 0), **K); nst += 1
    print(nf, 'fenêtres creusées,', ns, 'garde-corps,', nbf, 'balcons filants,', nv, 'vitrines,', npo, 'portes cochères,', nst, 'stores,', npi, 'balustrades de pierre')
    print(len(pl), 'planches'); cb.glb(dos + '/' + cb.nq('facades.glb'), [(l, cb.jpeg(a, 88)) for l, a in zip(lots, pl)] + [(fers, None)]); im = Image.fromarray(pl[0]); d = ImageDraw.Draw(im)
    for c, (q, x, y, w, h, k) in pos.items():
        if q == 0 and PH[c][0] == 'mur':
            for a0, a1, b0, b1 in FEN[c]: d.rectangle([x + a0 * k, y + h - b1 * k, x + a1 * k, y + h - b0 * k], outline=(255, 0, 255), width=5)
    im.reduce(3).save(cb.dq(don) + '/planche.jpg', quality=88); Image.fromarray(pl[-1]).reduce(3).save(cb.dq(don) + '/planche2.jpg', quality=88)
if __name__ == '__main__': main(*sys.argv[1:4])
