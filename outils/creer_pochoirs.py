"""Pochoirs routiers français (BUS, vélo, flèches) dessinés d'après ceux de la place Bellecour. Usage : python creer_pochoirs.py lyon-vol/matieres"""
import sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
N, K = 256, 4  # case finale et suréchantillonnage ; le haut de la case est l'avant
def case(f):
    im = Image.new('L', (N * K, N * K)); d = ImageDraw.Draw(im); f(d, lambda *p: [(x * N * K, y * N * K) for x, y in p], N * K); a = np.asarray(im) > 0; e = nd.distance_transform_edt; s = np.where(a, e(a), -e(~a)) / K
    return np.clip(128 + s.reshape(N, K, N, K).mean((1, 3)) * 10, 0, 255).astype(np.uint8)
def bus(d, p, n):
    t = .062
    for x in (.04,): d.polygon(p((x, .03), (x + 2 * t, .03), (x + 2 * t, .97), (x, .97)), fill=1)  # B
    for y0, y1 in ((.03, .53), (.47, .97)):
        d.rounded_rectangle([.04 * n, y0 * n, .32 * n, y1 * n], radius=.12 * n, fill=1)
    d.rectangle([.04 * n, .03 * n, .14 * n, .97 * n], fill=1)
    for y0, y1 in ((.15, .43), (.57, .85)): d.rounded_rectangle([.135 * n, y0 * n, .225 * n, y1 * n], radius=.05 * n, fill=0)
    d.rounded_rectangle([.37 * n, .03 * n, .64 * n, .97 * n], radius=.13 * n, fill=1); d.rectangle([.37 * n, .03 * n, .64 * n, .5 * n], fill=1); d.rounded_rectangle([.462 * n, -.2 * n, .548 * n, .85 * n], radius=.05 * n, fill=0)
    d.rounded_rectangle([.69 * n, .03 * n, .97 * n, .97 * n], radius=.13 * n, fill=1); d.rounded_rectangle([.785 * n, .15 * n, .875 * n, .43 * n], radius=.05 * n, fill=0); d.rounded_rectangle([.785 * n, .57 * n, .875 * n, .85 * n], radius=.05 * n, fill=0); d.rectangle([.875 * n, .28 * n, n, .43 * n], fill=0); d.rectangle([.68 * n, .57 * n, .785 * n, .72 * n], fill=0)
def velo(d, p, n):
    l = int(.05 * n)
    for x in (.23, .77): d.ellipse([(x - .19) * n, .50 * n, (x + .19) * n, .88 * n], outline=1, width=l)
    for a, b in (((.23, .69), (.38, .40)), ((.38, .40), (.66, .40)), ((.66, .40), (.77, .69)), ((.23, .69), (.50, .69)), ((.50, .69), (.38, .40)), ((.50, .69), (.66, .40)), ((.38, .40), (.35, .30)), ((.27, .30), (.45, .30)), ((.66, .40), (.63, .24)), ((.63, .24), (.76, .24))): d.line(p(a, b), fill=1, width=l)
def fleche(d, p, n): d.polygon(p((.5, 0), (.97, .42), (.64, .38), (.60, 1), (.40, 1), (.36, .38), (.03, .42)), fill=1)
def virage(d, p, n):
    d.polygon(p((.36, 0), (.62, .34), (.43, .31), (.41, 1), (.30, 1), (.29, .31), (.10, .34)), fill=1); d.polygon(p((.36, .82), (.36, .72), (.70, .55), (.68, .46), (.98, .54), (.80, .74), (.76, .65)), fill=1)
if __name__ == '__main__': Image.fromarray(np.concatenate([case(f) for f in (bus, velo, fleche, virage)], 1)).save(sys.argv[1] + '/pochoirs.png', optimize=True)
