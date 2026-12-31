"""Pavillons jumeaux de Tony Desjardins (1852) et kiosques de la place Bellecour, modélisés à l'échelle.
Usage : python creer_pavillons.py DONNEES DOSSIER   (après creer_relief_sol.py)   ->  pavillons.glb
Emprises : maquette 2018. Proportions et décor : photos aériennes 2018 et photos de Wikimedia Commons (observées, non reprises)."""
import sys, os, math
import numpy as np
import mapbox_earcut as earcut
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
X0, Y0, X1, Y1 = cb.ZONE_PHOTO
PIERRE, CLAIR, OMBRE, FER, GRAVIER, ZINC, CUIVRE, OR, BLANC = (.52, .47, .38), (.56, .51, .42), (.40, .36, .30), (.012, .013, .015), (.30, .28, .24), (.085, .090, .098), (.20, .36, .29), (.55, .38, .08), (.70, .70, .68)
w = lambda p: np.array([X0 + p[0] / 10, Y1 - p[1] / 10])
L_ = cb.Lot()
def poser(P, n, col, g=3, f=None, info=None, tri=None):
    P = np.array(P, float); L_.ajouter(P, [0, 1, 2, 0, 2, 3] if tri is None else tri, n, col, f if f is not None else (0, 0, 1, 1), info or (g, 0, .5, 0))
class Face:
    """Plan vertical : a le long du mur, z vers le haut, e vers l'extérieur."""
    def __init__(s, o, u, n, z0): s.o, s.u, s.n, s.z0 = np.array(o, float), np.array(u, float), np.array(n, float), z0
    def pt(s, a, z, e=0.): q = s.o + s.u * a + s.n * e; return (q[0], q[1], s.z0 + z)
    def n3(s): return np.array([*s.n, 0.])
    def mur(s, contour, trous=(), e=0., col=PIERRE, taille=True):
        R = [np.array(contour, float)] + [np.array(t, float) for t in trous]; V = np.concatenate(R); tri = earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32))
        poser([s.pt(a, z, e) for a, z in V], s.n3(), col, 10 if taille else 3, np.stack([V[:, 0], V[:, 1], np.full(len(V), 99.), np.full(len(V), 9.)], 1), tri=tri)
    def rect(s, a0, a1, z0, z1, e, col, g=3, f=None, info=None): poser([s.pt(a0, z0, e), s.pt(a1, z0, e), s.pt(a1, z1, e), s.pt(a0, z1, e)], s.n3(), col, g, f, info)
    def boite(s, a0, a1, z0, z1, e0, e1, col, taille=False):
        g = 10 if taille else 3; F = lambda b: [[a, z, 99, 9] for a, z in b]; u = np.array([*s.u, 0.]); k = lambda v: tuple(c * v for c in col)
        poser([s.pt(a0, z0, e1), s.pt(a1, z0, e1), s.pt(a1, z1, e1), s.pt(a0, z1, e1)], s.n3(), col, g, F([(a0, z0), (a1, z0), (a1, z1), (a0, z1)]))
        poser([s.pt(a0, z1, e1), s.pt(a1, z1, e1), s.pt(a1, z1, e0), s.pt(a0, z1, e0)], (0, 0, 1), k(1.06)); poser([s.pt(a0, z0, e1), s.pt(a1, z0, e1), s.pt(a1, z0, e0), s.pt(a0, z0, e0)], (0, 0, -1), k(.6))
        for a, sg in ((a0, -1), (a1, 1)): poser([s.pt(a, z0, e0), s.pt(a, z0, e1), s.pt(a, z1, e1), s.pt(a, z1, e0)], u * sg, k(.92), g, F([(e0, z0), (e1, z0), (e1, z1), (e0, z1)]))
    def profil(s, a0, a1, prof, col, onglet=(1, 1)):
        """Moulure extrudée ; les bouts sont coupés d'onglet pour tourner aux angles."""
        for (z0, e0), (z1, e1) in zip(prof, prof[1:]):
            n = s.n3() * (z1 - z0) - np.array([0, 0, 1.]) * (e1 - e0); n = n / (np.linalg.norm(n) + 1e-9); k = .82 if n[2] < -.5 else 1.08 if n[2] > .5 else 1.
            poser([s.pt(a0 - e0 * onglet[0], z0, e0), s.pt(a1 + e0 * onglet[1], z0, e0), s.pt(a1 + e1 * onglet[1], z1, e1), s.pt(a0 - e1 * onglet[0], z1, e1)], n, tuple(c * k for c in col))
def arc(c, la, z0, zn, zc, n=14):
    """Contour d'une baie en arc surbaissé, parcouru dans le sens horaire."""
    h = la / 2; f = zc - zn; r = (h * h + f * f) / (2 * f); t = math.asin(min(1, h / r)); t = math.pi - t if f > h else t; return [(c - h, z0), (c - h, zn)] + [(c + r * math.sin(x), zc - r + r * math.cos(x)) for x in np.linspace(-t, t, n)[1:-1]] + [(c + h, zn), (c + h, z0)]
def baie(F, c, la, z0, zn, zc, prof=.36, porte=False, hz=.5, anneau=.17):
    A = arc(c, la, z0, zn, zc)
    for (a0, y0), (a1, y1) in zip(A, A[1:] + A[:1]): # tableau
        d = np.array([a1 - a0, y1 - y0]); nn = np.array([*(F.u * d[1]), 0]) + np.array([0, 0, -d[0]]); poser([F.pt(a0, y0), F.pt(a1, y1), F.pt(a1, y1, -prof), F.pt(a0, y0, -prof)], nn / (np.linalg.norm(nn) + 1e-9), OMBRE)
    ha = zc - z0; F.rect(c - la / 2, c + la / 2, z0, zc, -prof, (.020, .024, .028), f=[[0, 0, la, ha], [la, 0, la, ha], [la, ha, la, ha], [0, ha, la, ha]], info=(13, hz, .13 if porte else .9 - .001 * c, 0))
    B = A[1:-1]; m = np.array([c, zn - .4]) # archivolte moulurée
    for (e, i0, i1) in ((.055, 0., anneau), (.09, anneau * .62, anneau)):
        for (a0, y0), (a1, y1) in zip(B, B[1:]):
            o = lambda a, y, k: tuple(np.array([a, y]) + (np.array([a, y]) - m) / np.linalg.norm(np.array([a, y]) - m) * k); p0, p1, q1, q0 = o(a0, y0, i0), o(a1, y1, i0), o(a1, y1, i1), o(a0, y0, i1)
            poser([F.pt(*p0, e), F.pt(*p1, e), F.pt(*q1, e), F.pt(*q0, e)], F.n3(), CLAIR)
            for (r0, r1), sg in (((q0, q1), 1), ((p0, p1), -1)): d = np.array([r1[0] - r0[0], r1[1] - r0[1]]); nn = (np.array([*(-F.u * d[1]), 0]) + np.array([0, 0, d[0]])) * sg; poser([F.pt(*r0, 0), F.pt(*r1, 0), F.pt(*r1, e), F.pt(*r0, e)], nn / (np.linalg.norm(nn) + 1e-9), OMBRE)
    for sg in (-1, 1): F.boite(*sorted((c + sg * la / 2, c + sg * (la / 2 + anneau + .06))), zn - .16, zn, 0, .11, CLAIR)
    F.boite(c - .11, c + .11, zc + .01, zc + anneau + .16, 0, .15, CLAIR)
    if not porte: F.boite(c - la / 2 - .10, c + la / 2 + .10, z0 - .13, z0, 0, .13, CLAIR)
    return A
CORN = [(4.50, 0), (4.52, .06), (4.66, .06), (4.68, .10), (4.86, .10), (4.92, .20), (5.00, .24), (5.02, .42), (5.14, .44), (5.20, .52), (5.26, .54), (5.28, 0)]
def lettres(F, texte, a, z, h, e, col):
    """Lettres en relief, découpées dans une police système."""
    f = ImageFont.truetype('timesbd.ttf', 60); b = f.getbbox(texte); im = Image.new('L', (b[2] + 4, 64)); ImageDraw.Draw(im).text((0, -b[1]), texte, fill=255, font=f); m = np.asarray(im) > 110; m = m[:b[3] - b[1] + 1]; k = h / m.shape[0]; W = m.shape[1] * k; a0 = a - W / 2
    for y in range(0, m.shape[0], 2):
        d = np.flatnonzero(np.diff(np.r_[0, m[y].astype(int), 0])).reshape(-1, 2)
        for x0, x1 in d: F.boite(a0 + x0 * k, a0 + x1 * k, z + h - (y + 2) * k, z + h - y * k, e - .05, e + .05, col)
    return W
def pavillon(est, ouest, prof, centres, fronton, enseigne, z0):
    A, B = w(est), w(ouest); W = np.linalg.norm(B - A); u = (B - A) / W; n = np.array([u[1], -u[0]]); n = n if n[1] > 0 else -n; F = Face(A, u, n, z0); R = Face(B - n * prof, -u, -n, z0); E, O = Face(A - n * prof, n, -u, z0), Face(B, -n, u, z0); mi = len(centres) // 2
    T = [baie(F, c, 2.05, .02 if i == mi and enseigne else .72, 3.42, 4.02, porte=i == mi and enseigne, hz=.1 + .1 * i) for i, c in enumerate(centres)]; F.mur([(0, -.3), (W, -.3), (W, 4.6), (0, 4.6)], T); R.mur([(0, -.3), (W, -.3), (W, 4.6), (0, 4.6)])
    pil = [(0, .62), (W - .62, W), (centres[0] - 1.62, centres[0] - 1.22), (centres[-1] + 1.22, centres[-1] + 1.62)] + [((p + q) / 2 - .17, (p + q) / 2 + .17) for p, q in zip(centres, centres[1:])]
    for a0, a1 in pil: F.boite(a0, a1, 0, 4.36, 0, .085, PIERRE, True); F.boite(a0 - .05, a1 + .05, 4.36, 4.50, 0, .13, CLAIR)
    for a0, a1 in ((.62, centres[0] - 1.62), (centres[-1] + 1.62, W - .62)): # panneau et médaillon des travées aveugles
        if a1 - a0 < 1.2: continue
        for q in range(max(1, round((a1 - a0) / 2.8))):
            m = a0 + (q + .5) * (a1 - a0) / max(1, round((a1 - a0) / 2.8)); 
            for x0, x1, y0, y1 in ((m - .75, m - .65, .9, 3.0), (m + .65, m + .75, .9, 3.0), (m - .75, m + .75, 2.9, 3.0), (m - .75, m + .75, .9, 1.0)): F.boite(x0, x1, y0, y1, 0, .05, CLAIR)
            C = [(m + .42 * math.cos(t), 3.68 + .42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)]
            for (x0, y0), (x1, y1) in zip(C, C[1:]): poser([F.pt(m, 3.68, .10), F.pt(x0, y0, .10), F.pt(x1, y1, .10), F.pt(m, 3.68, .10)], F.n3(), CLAIR); d = np.array([x1 - x0, y1 - y0]); nn = np.array([*(u * d[1]), 0]) + np.array([0, 0, -d[0]]); poser([F.pt(x0, y0), F.pt(x1, y1), F.pt(x1, y1, .10), F.pt(x0, y0, .10)], nn / np.linalg.norm(nn), OMBRE)
    for G, l in ((F, W), (R, W), (E, prof), (O, prof)): G.profil(0, l, [(-.3, .10), (.42, .10), (.50, .03), (.50, 0)], tuple(c * .92 for c in PIERRE))
    m = prof / 2
    for G, avec in ((E, fronton == 'est'), (O, fronton == 'ouest')):
        for x in (0, prof - .55): G.boite(x, x + .55, 0, 4.36, 0, .085, PIERRE, True)
        petits = [[(c - .5, 3.05), (c - .5, 3.95), (c + .5, 3.95), (c + .5, 3.05)] for c in (1.55, prof - 1.55)]
        for c in (1.55, prof - 1.55):
            G.rect(c - .5, c + .5, 3.05, 3.95, -.25, (.02, .022, .025), f=[[0, 0, 1, .9], [1, 0, 1, .9], [1, .9, 1, .9], [0, .9, 1, .9]], info=(12, 0, .31, 0)); G.boite(c - .62, c + .62, 2.92, 3.05, 0, .10, CLAIR); G.boite(c - .62, c + .62, 3.95, 4.07, 0, .07, CLAIR)
            for x in np.linspace(c - .42, c + .42, 8): G.boite(x - .012, x + .012, 3.05, 3.95, -.10, -.076, FER)
            for a, b, nn in ((G.pt(c - .5, 3.05), G.pt(c - .5, 3.95), G.u), (G.pt(c + .5, 3.05), G.pt(c + .5, 3.95), -G.u)): d = np.array([*(-G.n * .25), 0]); poser([a, b, np.array(b) + d, np.array(a) + d], np.array([*nn, 0]), OMBRE)
        if avec:
            la = 4.5; T = arc(m, la, .02, 3.3, 4.95, 24); G.mur([(0, -.3), (prof, -.3), (prof, 5.28), (m + 2.95, 5.28), (m + 2.95, 5.92), (m, 7.28), (m - 2.95, 5.92), (m - 2.95, 5.28), (0, 5.28)], [T] + petits); P = 2.0
            for (a0, y0), (a1, y1) in zip(T, T[1:]): d = np.array([a1 - a0, y1 - y0]); nn = np.array([*(G.u * d[1]), 0]) + np.array([0, 0, -d[0]]); poser([G.pt(a0, y0), G.pt(a1, y1), G.pt(a1, y1, -P), G.pt(a0, y0, -P)], nn / np.linalg.norm(nn), PIERRE)
            G.rect(m - la / 2, m + la / 2, 3.2, 5.0, -.30, (.62, .57, .45)); G.rect(m - la / 2, m + la / 2, 0, 3.3, -P, (.42, .41, .38)); poser([G.pt(m - la / 2, 3.2, -.3), G.pt(m + la / 2, 3.2, -.3), G.pt(m + la / 2, 3.2, -P), G.pt(m - la / 2, 3.2, -P)], (0, 0, -1), (.5, .47, .4)); poser([G.pt(m - la / 2, .03), G.pt(m + la / 2, .03), G.pt(m + la / 2, .03, -P), G.pt(m - la / 2, .03, -P)], (0, 0, 1), CLAIR)
            G.rect(m - .95, m + .95, .05, 2.5, -P + .05, (.30, .24, .12), f=[[0, 0, 1.9, 2.45], [1.9, 0, 1.9, 2.45], [1.9, 2.45, 1.9, 2.45], [0, 2.45, 1.9, 2.45]], info=(13, .3, .4, 0)); G.boite(m - 1.05, m + 1.05, 2.5, 2.82, -P, -P + .3, (.03, .035, .04))
            for (i0, i1, e) in ((0, .32, .07), (.20, .32, .16)):
                for (a0, y0), (a1, y1) in zip(T[1:-1], T[2:-1]):
                    c0 = np.array([m, 2.6]); o = lambda a, y, k: tuple(np.array([a, y]) + (np.array([a, y]) - c0) / np.linalg.norm(np.array([a, y]) - c0) * k); p0, p1, q1, q0 = o(a0, y0, i0), o(a1, y1, i0), o(a1, y1, i1), o(a0, y0, i1); poser([G.pt(*p0, e), G.pt(*p1, e), G.pt(*q1, e), G.pt(*q0, e)], G.n3(), CLAIR); d = np.array([q1[0] - q0[0], q1[1] - q0[1]]); nn = np.array([*(-G.u * d[1]), 0]) + np.array([0, 0, d[0]]); poser([G.pt(*q0), G.pt(*q1), G.pt(*q1, e), G.pt(*q0, e)], nn / np.linalg.norm(nn), CLAIR); poser([G.pt(*p0), G.pt(*p1), G.pt(*p1, e), G.pt(*p0, e)], -nn / np.linalg.norm(nn), OMBRE)
            for sg in (-1, 1):
                G.boite(*sorted((m + sg * la / 2, m + sg * (la / 2 + .62))), 3.10, 3.30, 0, .16, CLAIR); G.boite(*sorted((m + sg * 2.42, m + sg * 2.95)), 0, 5.28, 0, .11, PIERRE, True); x0, x1 = sorted((0 if sg < 0 else prof, m + sg * 2.95)); G.profil(x0, x1, CORN, CLAIR, (1, 0) if sg < 0 else (0, 1)); s0, s1 = (m + sg * 3.12, 5.86), (m, 7.30); d = np.array([s1[0] - s0[0], s1[1] - s0[1]]); d /= np.linalg.norm(d); q = np.array([-d[1], d[0]]) * (1 if -d[1] * 0 + d[0] > 0 else -1)
                for (h0, e0), (h1, e1) in zip([(-.24, 0), (-.22, .10), (-.12, .13), (-.10, .26), (.04, .30), (.06, .32), (.07, -1.6)], [(-.22, .10), (-.12, .13), (-.10, .26), (.04, .30), (.06, .32), (.07, -1.6)]):
                    P4 = [G.pt(*(np.array(p) + q * h), e) for p, h, e in ((s0, h0, e0), (s1, h0, e0), (s1, h1, e1), (s0, h1, e1))]; nn = np.cross(np.array(P4[1]) - P4[0], np.array(P4[3]) - P4[0]); nn = nn / (np.linalg.norm(nn) + 1e-9); nn = nn if nn @ (G.n3() + np.array([0, 0, .3 if h1 > 0 else -.1])) > 0 else -nn; poser(P4, nn, CLAIR)
            D = Face(G.o - G.n * 1.6 + G.u * prof, -G.u, -G.n, z0); D.mur([(m - 2.95, 5.2), (m + 2.95, 5.2), (m + 2.95, 5.92), (m, 7.28), (m - 2.95, 5.92)])
            for sg in (-1, 1): a = m + sg * 2.95; poser([G.pt(a, 5.2), G.pt(a, 5.92), G.pt(a, 5.92, -1.6), G.pt(a, 5.2, -1.6)], np.array([*(G.u * sg), 0]), PIERRE)
        else:
            G.mur([(0, -.3), (prof, -.3), (prof, 4.6), (0, 4.6)], petits); G.profil(0, prof, CORN, CLAIR); G.boite(m - .62, m + .62, 0, 2.35, 0, .05, (.23, .24, .25)); G.boite(m - .80, m + .80, 2.35, 2.55, 0, .13, CLAIR); G.boite(m - .012, m + .012, .05, 2.30, .05, .06, FER)
    for G in (F, R): G.profil(0, W, CORN, CLAIR)
    # Parapet et ses dés, toiture terrasse
    for G, l, av in ((F, W, False), (R, W, False), (E, prof, fronton == 'est'), (O, prof, fronton == 'ouest')):
        for x0, x1 in (((.05, m - 2.95), (m + 2.95, l - .05)) if av else ((.05, l - .05),)): G.boite(x0, x1, 5.26, 5.80, -.36, -.06, PIERRE, True); G.boite(x0, x1, 5.80, 5.90, -.42, 0, CLAIR)
        for x in ([0] + [(p + q) / 2 for p, q in zip(centres, centres[1:])] + [l] if l == W else [0, l]): x = min(max(x, .34), l - .34); G.boite(x - .34, x + .34, 5.26, 5.96, -.44, .02, PIERRE, True); G.boite(x - .40, x + .40, 5.96, 6.06, -.50, .08, CLAIR)
    poser([F.pt(0, 5.32), F.pt(W, 5.32), F.pt(W, 5.32, -prof), F.pt(0, 5.32, -prof)], (0, 0, 1), GRAVIER)
    for x, y, a, b, h in ((W * .22, .3, 1.2, 1.2, .35), (W * .5, .55, 2.4, 1.1, .5), (W * .8, .35, 1., 1., .3), (W * .68, .7, .7, .7, .9)): F.boite(x - a / 2, x + a / 2, 5.32, 5.32 + h, -prof * y - b / 2, -prof * y + b / 2, ZINC)
    for x, cols in ((1.95, ((.010, .030, .30),) * 3), (W - 1.95, ((.010, .030, .28), BLANC, (.50, .010, .020)))): # mâts et drapeaux
        F.boite(x - .035, x + .035, 2.6, 10.2, .30, .37, (.55, .56, .57)); [F.boite(x - .05, x + .05, z, z + .08, 0, .37, (.45, .46, .47)) for z in (2.8, 4.1)]
        for k, c in enumerate(cols): F.boite(x + .04 + k * .20, x + .24 + k * .20, 8.1 - .10 * k, 9.95 - .12 * k, .32 + .05 * (k % 2), .335 + .05 * (k % 2), c)
    if enseigne:
        l = lettres(F, 'OFFICE DU TOURISME', centres[mi], 6.22, .52, .02, OR); F.boite(centres[mi] - l / 2 - .1, centres[mi] + l / 2 + .1, 6.14, 6.19, -.03, .05, FER); [F.boite(x - .02, x + .02, 5.9, 6.16, -.02, .02, FER) for x in np.linspace(centres[mi] - l / 2, centres[mi] + l / 2, 6)]
    return F, R, W
def bague(c, u, v, r0, r1, z0, col, g=3):
    """Tronc de toit entre deux rectangles (demi-longueur, demi-largeur, hauteur)."""
    q = lambda r: [np.array([*(c + u * a * r[0] + v * b * r[1]), z0 + r[2]]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A, B = q(r0), q(r1)
    for i in range(4):
        P = [A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]]; n = np.cross(P[1] - P[0], P[3] - P[0]); k = np.linalg.norm(n); n = n / k if k > 1e-9 else np.array([0, 0, 1.]); d = (P[0] + P[1]) / 2 - np.array([*c, z0]); n = n if n @ np.array([d[0], d[1], 1.5]) > 0 or (r1[0] < r0[0] and n[2] > 0) else -n; poser(P, n, col, g, [[0, 0, 1, 1], [1, 0, 1, 1], [1, 1, 1, 1], [0, 1, 1, 1]])
        if col == ZINC and r1[0] < r0[0] - .05: # joints debout
            l = np.linalg.norm(P[1] - P[0])
            for t in np.arange(.5, l / .62) * .62 / l:
                a, b = P[0] + (P[1] - P[0]) * t, None; l1 = np.linalg.norm(P[2] - P[3]); t1 = (t - .5) * l / max(l1, 1e-6) + .5
                if not 0 < t1 < 1: continue
                b = P[3] + (P[2] - P[3]) * t1; e = (P[1] - P[0]) / l * .022; h = n * .035; poser([a - e + h, a + e + h, b + e + h, b - e + h], n, tuple(x * 1.5 for x in ZINC))
def lanterneau(c, u, v, a, b, z, z0, haut=1.65):
    """Lanterne à lunettes cintrées sous un petit toit galbé."""
    for d, n, l, e in ((u, -v, a, b), (-u, v, a, b), (v, u, b, a), (-v, -u, b, a)):
        F = Face(c - d * l + n * e, d, n, z0); T = arc(l, 2 * l - .5, z + .08, z + .22, z + .74, 12); F.mur([(0, z - .1), (2 * l, z - .1), (2 * l, z + .86), (0, z + .86)], [T], col=(.13, .085, .05), taille=False); la = 2 * l - .5; F.rect(.25, 2 * l - .25, z + .08, z + .74, -.08, (.03, .04, .045), f=[[0, 0, la, .66], [la, 0, la, .66], [la, .66, la, .66], [0, .66, la, .66]], info=(12, 0, .77, 0))
        for x in np.linspace(.25, 2 * l - .25, 6)[1:-1]: F.boite(x - .02, x + .02, z + .08, z + .72, -.07, 0, (.10, .065, .04))
    P = [(a + .22, b + .22, z + .86), (a + .22, b + .22, z + .96)]; bague(c, u, v, *P, z0, BLANC); q = [(1.0, 0), (.62, .24), (.36, .52), (.17, .92), (.03, 1.)]
    for (k0, h0), (k1, h1) in zip(q, q[1:]): bague(c, u, v, ((a + .22) * k0, (b + .22) * k0, z + .96 + haut * h0 * .75), ((a + .22) * k1, (b + .22) * k1, z + .96 + haut * h1 * .75), z0, ZINC)
def kiosque(c, L, l, u, z0, ens):
    v = np.array([-u[1], u[0]]); a, b = L / 2, l / 2
    for d, n, m, e in ((u, -v, a, b), (-u, v, a, b), (v, u, b, a), (-v, -u, b, a)):
        F = Face(c - d * m + n * e, d, n, z0); F.rect(0, 2 * m, -.1, 2.85, 0, (.15, .085, .045), f=[[0, 0, 2 * m, 2.95], [2 * m, 0, 2 * m, 2.95], [2 * m, 2.95, 2 * m, 2.95], [0, 2.95, 2 * m, 2.95]], info=(13, cb.hasard(ens, m), cb.hasard(ens, e), 0)); F.boite(-.02, 2 * m + .02, -.1, .42, 0, .06, CLAIR)
        for x in np.linspace(.09, 2 * m - .09, max(2, round(2 * m / 2.4) + 1)): F.boite(x - .09, x + .09, .42, 2.85, 0, .07, (.12, .07, .04))
    bague(c, u, v, (a + .1, b + .1, 2.80), (a + .55, b + .55, 2.86), z0, (.30, .27, .22)); bague(c, u, v, (a + .55, b + .55, 2.86), (a + .55, b + .55, 3.10), z0, BLANC); ia, ib = min(2.3, a * .52), min(1.9, b * .62); q = [(0, 0), (.30, .20), (.62, .50), (1, 1.0)]
    for (t0, h0), (t1, h1) in zip(q, q[1:]): R = lambda t, h: (a + .55 + (ia - a - .55) * t, b + .55 + (ib - b - .55) * t, 3.10 + 1.05 * h); bague(c, u, v, R(t0, h0), R(t1, h1), z0, ZINC)
    lanterneau(c, u, v, ia, ib, 4.15, z0)
def main(don, dos):
    ZR = np.load(don + '/sol_place.npy'); alt = lambda q: float(ZR[int((Y1 - q[1]) * 5), int((q[0] - X0) * 5)]) - .13; sol = lambda *P: float(np.median([alt(w(p)) for p in P]))
    # Office du tourisme (pavillon est) et son annexe vitrée au sud
    F, R, W = pavillon((3530, 3054), (3283, 2957), 11.5, [4.65 + 2.88 * i for i in range(7)], 'ouest', True, sol((3400, 2975), (3270, 2950), (3540, 3060)))
    u = R.u; o = R.o + u * 1.0; G = Face(o + R.n * 4.3, u, R.n, R.z0); lo = 24.6; kw = dict(info=(13, .37, .62, 0))
    G.rect(0, lo, -.1, 2.9, 0, (.15, .085, .045), f=[[0, 0, lo, 3], [lo, 0, lo, 3], [lo, 3, lo, 3], [0, 3, lo, 3]], **kw)
    for p, d, n in ((o, R.n, -u), (o + u * lo + R.n * 4.3, -R.n, u)): Face(p, d, n, R.z0).rect(0, 4.3, -.1, 2.9, 0, (.15, .085, .045), f=[[0, 0, 4.3, 3], [4.3, 0, 4.3, 3], [4.3, 3, 4.3, 3], [0, 3, 4.3, 3]], **kw)
    G.boite(-.4, lo + .4, 2.86, 3.12, -4.3, .45, BLANC); poser([G.pt(-.4, 3.12, .45), G.pt(lo + .4, 3.12, .45), G.pt(lo + .4, 4.1, -4.3), G.pt(-.4, 4.1, -4.3)], (np.array([*R.n * .2, .98])), ZINC)
    for a in np.arange(.2, lo, .62): poser([G.pt(a - .02, 3.155, .45), G.pt(a + .02, 3.155, .45), G.pt(a + .02, 4.135, -4.3), G.pt(a - .02, 4.135, -4.3)], (np.array([*R.n * .2, .98])), tuple(x * 1.5 for x in ZINC))
    for a in (5.6, lo - 5.6): lanterneau(np.array(G.pt(a, 0, -1.9)[:2]), u, R.n, 2.3, 1.75, 3.35, R.z0)
    # Pavillon ouest (Le Rectangle) et son auvent de cuivre
    F, R, W = pavillon((1877, 2411), (1607, 2297), 10.4, [4.93 + 2.87 * i for i in range(7)], 'est', False, sol((1740, 2340), (1600, 2290), (1890, 2410)))
    H = [(0, 4.35), (1.3, 4.15), (2.6, 3.65), (3.7, 2.85), (4.1, 2.35)]
    for (e0, z0), (e1, z1) in zip(H, H[1:]): n = np.array([*(R.n * (z0 - z1)), e1 - e0]); poser([R.pt(.8, z0, e0), R.pt(W - .8, z0, e0), R.pt(W - .8, z1, e1), R.pt(.8, z1, e1)], n / np.linalg.norm(n), CUIVRE); [poser([R.pt(a - .02, z0 + .03, e0), R.pt(a + .02, z0 + .03, e0), R.pt(a + .02, z1 + .03, e1), R.pt(a - .02, z1 + .03, e1)], n / np.linalg.norm(n), tuple(c * 1.35 for c in CUIVRE)) for a in np.arange(1.2, W - .8, .6)]
    for a in np.linspace(1.2, W - 1.2, 9): R.boite(a - .05, a + .05, 0, 2.5, 3.85, 3.95, (.05, .10, .08))
    for i in range(6): R.boite(6.2 + i * 2.9, 8.4 + i * 2.9, .8, 3.0, 0, .05, (.05, .06, .075)); R.boite(6.1 + i * 2.9, 8.5 + i * 2.9, .7, .8, 0, .09, CLAIR)
    ax = w((2283, 2680)) - w((2187, 2640)); ax /= np.linalg.norm(ax)
    for i, (c, L, l) in enumerate((((2222, 2693), 10.2, 7.0), ((2837, 2941), 9.2, 6.1), ((2982, 3000), 9.1, 6.1), ((3539, 3211), 9.4, 6.2))): kiosque(w(c), L - .9, l - .9, ax, sol(c, (c[0] + 60, c[1]), (c[0] - 60, c[1])), f'k{i}')
    cb.glb(dos + '/pavillons.glb', [(L_, None)])
if __name__ == '__main__': main(*sys.argv[1:3])
