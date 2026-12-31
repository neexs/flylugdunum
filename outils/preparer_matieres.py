"""Prépare les matières photographiées (Poly Haven, ambientCG, CC0) pour le jeu.
Usage : python preparer_matieres.py DONNEES/matieres SORTIE
<nom>_d.webp : variation de couleur autour de la moyenne (racine de rapport / 2) ; <nom>_n.webp : normale x, y et hauteur."""
import sys, os
import numpy as np
from scipy import ndimage as nd
from PIL import Image
NOMS = {'asphalt_02': 'bitume', 'asphalt_04': 'trottoir', 'gravel_floor': 'gravier', 'plaster_grey_04': 'enduit', 'sandstone_blocks_08': 'pierre', 'roof_slates_03': 'ardoise', 'clay_roof_tiles_02': 'tuile'}
def main(src, dst):
    os.makedirs(dst, exist_ok=True); t = 0
    for n, nom in NOMS.items():
        lire = lambda k: Image.open(f'{src}/{n}_{k}.jpg'); d, no, h = lire('Diffuse').convert('RGB'), lire('nor_gl').convert('RGB'), lire('Displacement')
        if nom == 'ardoise': b = (0, 74, 1024, 1024); d, no, h = [x.crop(b).resize((1024, 1024), Image.LANCZOS) for x in (d, no, h)]
        if nom == 'bitume':  # tuile neuve, cousue de petits morceaux pris hors des fissures : aucun motif ne se répète
            h_ = np.asarray(h).astype(np.float32); h_ = h_ if h_.ndim == 2 else h_[..., 0]; h_ = (h_ - h_.min()) / np.ptp(h_) * 255; X = np.dstack([np.asarray(d), np.asarray(no), h_]).astype(np.float32); X -= np.stack([nd.gaussian_filter(X[..., i], 3.2, mode='wrap') for i in range(7)], -1); lu = np.asarray(d).astype(np.float32).mean(2); g = nd.gaussian_filter(lu, 2, mode='wrap'); fi = nd.binary_dilation(g < nd.gaussian_filter(g, 40, mode='wrap') - 7, iterations=5); T = 96; pf = nd.uniform_filter(fi.astype(np.float32), T, mode='wrap'); pf[:T // 2 + 1] = pf[-T // 2 - 1:] = 9; pf[:, :T // 2 + 1] = pf[:, -T // 2 - 1:] = 9; ok = np.argwhere(pf <= np.percentile(pf, 12)); print('bitume : part de fissures dans les morceaux', round(float(np.percentile(pf, 12)), 3)); R = np.random.default_rng(5); u = np.hanning(T); m = np.outer(u, u)[..., None]; S, W2 = np.zeros((1024, 1024, 7), np.float32), np.zeros((1024, 1024, 1), np.float32)
            for q in range(2600):
                y, x = ok[R.integers(len(ok))] - T // 2; b = X[y:y + T, x:x + T].copy(); tour = int(R.integers(4))
                for _ in range(tour): b = np.rot90(b); b[..., 3], b[..., 4] = -b[..., 4].copy(), b[..., 3].copy()  # la normale tourne avec le morceau
                iy, ix = (R.integers(1024) + np.arange(T)) % 1024, (R.integers(1024) + np.arange(T)) % 1024; S[np.ix_(iy, ix)] += b * m; W2[np.ix_(iy, ix)] += m * m
            S = S / np.sqrt(W2 + 1e-6) + np.array([105, 104, 102, 128, 128, 255, 128]); S = np.clip(S, 0, 255); d, no, h = Image.fromarray(S[..., :3].astype(np.uint8)), Image.fromarray(S[..., 3:6].astype(np.uint8)), S[..., 6]
        if nom == 'trottoir':  # sans les grandes taches, qui se voyaient se répéter
            x_ = np.asarray(d).astype(np.float32); d = Image.fromarray(np.clip(np.stack([x_[..., i] - nd.gaussian_filter(x_[..., i], 14, mode='wrap') + x_[..., i].mean() for i in range(3)], -1), 0, 255).astype(np.uint8))
        a = np.power(np.asarray(d).astype(np.float32) / 255, 2.2); lisse = np.stack([nd.gaussian_filter(a[..., i], 170, mode='wrap') for i in range(3)], -1); f = {'enduit': .75, 'gravier': .5, 'bitume': .6}.get(nom, .35)
        r = a / (lisse * f + a.mean((0, 1)) * (1 - f)); r = r / r.mean((0, 1)); r = r * .75 + r.mean(2, keepdims=True) * .25 if nom != 'tuile' else r
        hh = np.asarray(h).astype(np.float32); hh = (hh - hh.min()) / max(1e-6, np.ptp(hh)); hh = hh if hh.ndim == 2 else hh[..., 0]; q = np.asarray(no).astype(np.float32); im = np.stack([q[..., 0], q[..., 1], hh * 255], -1)
        for k, x in (('d', np.sqrt(np.clip(r, 0, 4)) / 2 * 255), ('n', im)): p = f'{dst}/{nom}_{k}.webp'; Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(p, quality=84, method=6); t += os.path.getsize(p)
    print(len(NOMS), 'matières,', round(t / 1e6, 1), 'Mo')
if __name__ == '__main__': main(*sys.argv[1:3])
