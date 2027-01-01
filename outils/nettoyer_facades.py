"""Efface des photos de façades ce qui n'est pas le mur : feuillages, morceaux du toit d'en face, ombres et coulures.
Appelé par creer_facades.py une fois les fenêtres repérées. Rien n'est inventé : le mur vient du reste de la même façade, une fenêtre souillée vient de sa voisine."""
import numpy as np
from scipy import ndimage as nd
from PIL import Image
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def teintes(a):
    f = a.astype(np.float32); s = f.sum(2) + 6; return f[..., 0] / s, f[..., 1] / s, f.mean(2) / 255
def nettoyer(a, F, k):
    """a : photo à plat (k pixels par mètre) ; F : fenêtres (gauche, droite, bas, haut) en mètres. Renvoie la photo et la part du mur repeinte."""
    h, w = a.shape[:2]
    if h < 6 * k or w < 2.4 * k or not len(F): return a, 0., 0
    o = a.astype(np.float32).copy(); r, g, l = teintes(a); baie = np.zeros((h, w), bool); m_ = lambda f, e, ec: (slice(max(0, int(h - (f[3] + e) * k)), max(0, int(h - (f[2] - e) * k))), slice(max(0, int((f[0] - ec) * k)), int((f[1] + ec) * k)))
    for f in F: baie[m_(f, .30, .20)] = True
    mur = ~baie; M = np.where(mur[..., None], o, np.nan); rm, gm, lm = (np.median(v[mur]) for v in (r, g, l)) if mur.sum() > 50 else (0, 0, 0)
    if not lm: return a, 0., 0
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore')
        vert = (g - r > .012 + max(0, gm - rm)) & (g - gm > .010) & (l < lm * .95); tuile = (r - rm > .055) & (l > .22) & (l < .95); ind = vert | tuile  # teintes étrangères au mur
        clair = np.nanpercentile(np.where((mur & ~ind)[..., None], o, np.nan)[:, ::3], 58, axis=1)  # couleur de chaque rang : bandeaux et corniches gardés
        gl = np.nanmedian(clair, 0); clair = np.where(np.isnan(clair), gl, clair); ecart = clair / gl; lisse = nd.median_filter(clair, size=(int(3.2 * k) | 1, 1)); clair = np.where(clair.mean(1, keepdims=True) < .74 * lisse.mean(1, keepdims=True), lisse * np.clip(ecart / np.maximum(lisse / gl, .01), .80, 1.12), clair)
        col = np.nanpercentile(np.where(mur & ~ind, l / (clair.mean(1)[:, None] / 255 + .02), np.nan)[::3], 55, axis=0); col = np.where(np.isnan(col), 1, col); col = np.clip(nd.median_filter(col, int(.25 * k) | 1), .86, 1.12)
    modele = clair[:, None] * col[None, :, None]; d = l / (modele.mean(2) / 255 + .02); sombre = (d < .74) & mur
    # Taches : d'une teinte étrangère, ou trop grandes et trop irrégulières pour être une fenêtre oubliée
    lab, n = nd.label(nd.binary_opening(sombre, iterations=2)); tache = np.zeros((h, w), bool)
    for i, s in enumerate(nd.find_objects(lab), 1):
        q = lab[s] == i; ha, la = q.shape[0] / k, q.shape[1] / k; aire = q.sum() / k / k; plein = q.mean()
        if aire < .18: continue
        fen = .6 < la < 2.2 and 1.0 < ha < 3.4 and plein > .58; bandeau = la > 2.2 and ha < .55
        if not fen and not bandeau: tache[s] |= q
    etr = nd.uniform_filter((ind & mur).astype(np.float32), int(.45 * k) | 1) > .30; tache |= etr & mur; tache = nd.binary_dilation(tache, iterations=max(1, int(.10 * k))) & nd.binary_dilation(mur, iterations=1)
    part = float(tache[mur].mean())
    if part > .55: tache = etr & mur  # façade vraiment sombre ou très ornée : on n'ôte que les corps étrangers
    al = nd.gaussian_filter(tache.astype(np.float32), .07 * k)[..., None] * np.where(baie, 0, 1)[..., None]; R = np.random.default_rng(h * 7 + w); grain = nd.gaussian_filter(R.normal(0, 1, (h, w)), .8) * 3.2 + nd.gaussian_filter(R.normal(0, 1, (h, w)), .35 * k) * .35 * k * 1.1
    o = o * (1 - al) + np.clip(modele + grain[..., None], 0, 255) * al
    # Fenêtres : chacune comparée à ses voisines d'étage
    ch, rg = 0, {}
    for f in F: rg.setdefault((round(f[2], 1), round(f[3], 1)), []).append(f)
    src = o.copy()
    for L in rg.values():
        if len(L) < 3: continue
        t = (24, 14); V = []
        for f in L: z = src[m_(f, .22, .14)]; V.append(np.asarray(Image.fromarray(z.clip(0, 255).astype(np.uint8)).resize((t[1], t[0]), Image.BOX), np.float32) if min(z.shape[:2]) > 4 else np.full((*t, 3), np.nan))
        V = np.array(V); med = np.nanmedian(V, 0); e = np.nanmean(np.abs(V - med), (1, 2, 3)); et = np.array([(ind & baie)[m_(f, .1, .05)].mean() if f[1] > f[0] else 0 for f in L]); mauvais = (e > max(24, 1.9 * np.nanmedian(e))) | (et > .30); bon = np.flatnonzero(~mauvais)
        if not len(bon) or mauvais.mean() > .7: continue
        for i in np.flatnonzero(mauvais):
            j = min(bon, key=lambda j: (e[j] + 3 * abs(i - j))); A, B = m_(L[i], .28, .18), m_(L[j], .28, .18); z = src[B]; cible = o[A]
            if min(*z.shape[:2], *cible.shape[:2]) < 5: continue
            z = np.asarray(Image.fromarray(z.clip(0, 255).astype(np.uint8)).resize((cible.shape[1], cible.shape[0]), Image.BICUBIC), np.float32); b = np.zeros(cible.shape[:2], np.float32); b[1:-1, 1:-1] = 1; b = nd.gaussian_filter(b, .05 * k)[..., None]; b = np.clip(b * 1.15, 0, 1); o[A] = cible * (1 - b) + z * b; ch += 1
    return o.clip(0, 255).astype(np.uint8), part, ch
def affiner(a):
    """Rend du mordant aux arêtes, sans halo : la photo fait 5 cm par pixel."""
    f = a.astype(np.float32); d = f - nd.gaussian_filter(f, (1.3, 1.3, 0)); d = np.sign(d) * np.clip(np.abs(d) - 1.5, 0, 26); return np.clip(f + .85 * d, 0, 255).astype(np.uint8)
def _net(j): c, a, F, k = j; o, p, n = nettoyer(a, F, k); return c, affiner(o), p, n
