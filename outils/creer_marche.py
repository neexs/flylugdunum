"""Carte de marche : hauteur du sol et murs infranchissables, lues par lyon-vol/marche.js.
Usage : python outils/creer_marche.py donnees lyon-vol/batiments   ->  marche.png (1 m), marche_<quartier>.png (40 cm)
Rouge et vert : hauteur du sol en millimètres, +20 m. Bleu de marche.png : bits 0 à 3, mur dans chaque quart de case de 50 cm ; bit 4, sol connu."""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
Image.MAX_IMAGE_PIXELS = None
def coder(z): v = np.clip(np.rint((z + 20) * 1000), 0, 65535).astype(np.uint16); return (v >> 8).astype(np.uint8), (v & 255).astype(np.uint8)
def main(don, dos):
    i = json.load(open(dos + '/infos.json')); S = np.load(don + '/altitude_sol.npy'); H, W = S.shape; su = S > -900; B = np.asarray(Image.open(dos + '/masque_batiments.png'))[..., 0] > 127
    lab, n = nd.label(B); t = np.bincount(lab.ravel()); B &= t[lab] > 6  # miettes de moins de 1,5 m²
    b = np.zeros((H * 2, W * 2), bool); h, l = min(H * 2, B.shape[0]), min(W * 2, B.shape[1]); b[:h, :l] = B[:h, :l]
    j = nd.distance_transform_edt(~su, return_distances=False, return_indices=True); z = S[tuple(j)] - .14; r, v = coder(z); bl = su.astype(np.uint8) << 4
    for k, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))): bl |= b[dy::2, dx::2].astype(np.uint8) << k
    Image.fromarray(np.stack([r, v, bl], -1)).save(dos + '/marche.png', optimize=True); print('marche.png', W, H, os.path.getsize(dos + '/marche.png') // 1024, 'Ko')
    for q in cb.QUARTIERS:
        Z = np.load((don if q == 'bellecour' else f'{don}/{q}') + '/sol_place.npy')[::2, ::2] - .12; r, v = coder(Z); x0, y0, x1, y1 = cb.QUARTIERS[q]['photo']; f = f'{dos}/marche_{q}.png'
        Image.fromarray(np.stack([r, v, np.zeros_like(r)], -1)).save(f, optimize=True); print(q, Z.shape, (x0, y0, x1, y1), os.path.getsize(f) // 1024, 'Ko')
if __name__ == '__main__': main(*sys.argv[1:3])
