"""Modèles du mobilier urbain lyonnais, en mètres, face avant vers +x. Réutilisables pour tout quartier.
Matière : 0 mat à 1 brillant ; au-delà, code lumineux animé par le jeu : 2 rouge, 3 orange, 4 vert (voitures), 5 rouge, 6 vert (piétons) ; +10 pour la phase B du carrefour."""
import math
import numpy as np
import creer_rues as cr, vie_de_rue as vr
FER, GRIS, ACIER, NOIR, BLANC, PIERRE, BOIS = (.025, .035, .032), (.10, .11, .115), (.30, .31, .32), (.012, .012, .013), (.62, .62, .60), (.46, .43, .37), (.16, .085, .040)
VERRE, VERTV, ROUGE, CREME = (.055, .075, .078), (.018, .050, .038), (.36, .020, .018), (.55, .50, .40)
def disque(m, c, r, ep, coul, g, k=14): m.tube(c, (c[0] + ep, c[1], c[2]), r, r, coul, g, k, True)
def lentille(m, z, coul, code, r=.10, y=0., x=.10):
    disque(m, (x, y, z), r, .012, coul, code)
    for i in range(7):  # visière
        a, b = math.pi * i / 7 - .25, math.pi * (i + 1) / 7 - .25; R = r + .018; p = lambda t, X: np.array([X, y + R * math.cos(t), z + R * math.sin(t)]); n = np.array([0, -math.cos(a), -math.sin(a)]); m.quad([p(a, x), p(b, x), p(b, x + .17 * (.55 + .45 * math.sin((a + b) / 2))), p(a, x + .17 * (.55 + .45 * math.sin((a + b) / 2)))], [n] * 4, NOIR, .1)
def feu(phase):
    """Feu tricolore : mât, coffre à contre-plaque bordée de blanc, visières et répétiteur à hauteur d'yeux."""
    m = cr.M(); q = 10 * phase; m.tube((0, 0, 0), (0, 0, .35), .085, .075, GRIS, .2, 12); m.tube((0, 0, .35), (0, 0, 3.45), .052, .05, GRIS, .25, 12); m.tube((0, 0, 3.45), (0, 0, 3.5), .055, .02, GRIS, .2, 10)
    m.boite((.055, -.225, 2.42), (.062, .225, 3.44), BLANC, .1); m.boite((.062, -.205, 2.44), (.068, .205, 3.42), NOIR, .1); m.boite((-.02, -.14, 2.48), (.10, .14, 3.38), NOIR, .15)
    for z, c, k in ((3.22, (.10, .010, .008), 2), (2.93, (.11, .060, .006), 3), (2.64, (.006, .085, .050), 4)): lentille(m, z, c, k + q)
    m.boite((-.01, -.07, 1.42), (.09, .07, 1.86), NOIR, .15)
    for z, c, k in ((1.78, (.10, .010, .008), 2), (1.64, (.11, .060, .006), 3), (1.50, (.006, .085, .050), 4)): disque(m, (.09, 0, z), .045, .008, c, k + q, 10)
    return m.fini()
def feu_pieton(phase):
    m = cr.M(); q = 10 * phase; m.tube((0, 0, 0), (0, 0, .3), .075, .065, GRIS, .2, 10); m.tube((0, 0, .3), (0, 0, 2.75), .045, .045, GRIS, .25, 10); m.boite((-.02, -.135, 2.12), (.10, .135, 2.70), NOIR, .15)
    for z, c, k, marche in ((2.555, (.10, .010, .008), 5, False), (2.275, (.006, .085, .050), 6, True)):  # silhouettes arrêtée et en marche
        X = .101; f = lambda a, b: m.boite((X, a[0], z + a[1]), (X + .006, b[0], z + b[1]), c, k + q); disque(m, (X, 0, z + .085), .026, .006, c, k + q, 8); f((-.032, -.02), (.032, .055))
        for y0, y1 in (((-.075, -.045), (.040, .070)) if marche else ((-.030, -.006), (.006, .030))): f((y0, -.115), (y1, -.02))
        if marche: f((-.065, -.005), (.065, .018))
    m.boite((.045, -.05, 1.0), (.085, .05, 1.2), (.45, .33, .02), .2); return m.fini()
def feu_velo(phase):
    m = cr.M(); m.tube((0, 0, 0), (0, 0, 2.3), .035, .035, GRIS, .25, 10); m.boite((-.01, -.075, 1.75), (.085, .075, 2.25), NOIR, .15)
    for z, c, k in ((2.16, (.10, .010, .008), 2), (2.0, (.11, .060, .006), 3), (1.84, (.006, .085, .050), 4)): disque(m, (.085, 0, z), .055, .008, c, k + 10 * phase, 10)
    return m.fini()
def abribus():
    m = cr.M()
    for y in (-2.0, 0, 2.0): m.tube((-.70, y, 0), (-.70, y, 2.45), .045, .045, GRIS, .3, 10)
    m.boite((-.78, -2.35, 2.45), (.95, 2.35, 2.53), GRIS, .3); m.boite((-.74, -2.31, 2.53), (.91, 2.31, 2.56), ACIER, .3); m.boite((-.715, -1.97, .22), (-.700, 1.97, 2.25), VERRE, 1.); m.boite((-.65, 2.02, .22), (.30, 2.035, 2.25), VERRE, 1.)
    m.boite((-.62, -2.20, .05), (.72, -2.02, 2.30), GRIS, .3)
    for y0, y1 in ((-2.215, -2.20), (-2.02, -2.005)): m.boite((-.50, y0, .32), (.60, y1, 2.12), (.42, .40, .34), .6); m.boite((-.44, y0 - .001 if y0 < -2.1 else y0, 1.1), (.54, y1 + .001 if y0 > -2.1 else y1, 1.9), (.30, .11, .06), .6)
    m.boite((-.62, -1.5, .43), (-.28, 1.5, .48), BOIS, .3)
    for y in (-1.3, 1.3): m.boite((-.50, y - .03, 0), (-.44, y + .03, .43), GRIS, .2)
    m.tube((1.05, 2.1, 0), (1.05, 2.1, 2.9), .035, .035, GRIS, .3, 8); m.boite((.85, 2.09, 2.45), (1.25, 2.11, 2.88), (.42, .05, .04), .3); return m.fini()
def morris():
    """Colonne Morris : fût d'affiches, corniche et coupole."""
    m = cr.M(); m.tube((0, 0, 0), (0, 0, .35), .78, .74, VERTV, .3, 24); m.tube((0, 0, .35), (0, 0, 2.95), .66, .66, (.36, .31, .24), .35, 24)
    for i in range(6): a = 2 * math.pi * i / 6; c, s = math.cos(a), math.sin(a); m.tube((.665 * c, .665 * s, .35), (.665 * c, .665 * s, 2.95), .03, .03, VERTV, .3, 6)
    for i in range(6): vr.image(m, vr.affiche(i % 4), .672, 0, .62, .58, .87, .35, 2 * math.pi * (i + .5) / 6); vr.image(m, vr.affiche((i + 2) % 4), .672, 0, 1.72, .58, .87, .35, 2 * math.pi * (i + .5) / 6)
    m.tube((0, 0, 2.95), (0, 0, 3.12), .74, .92, VERTV, .3, 24); m.tube((0, 0, 3.12), (0, 0, 3.26), .92, .86, VERTV, .3, 24)
    for (r0, z0), (r1, z1) in zip([(.70, 3.26), (.66, 3.46), (.50, 3.68), (.26, 3.84), (.08, 3.92)], [(.66, 3.46), (.50, 3.68), (.26, 3.84), (.08, 3.92), (.02, 4.25)]): m.tube((0, 0, z0), (0, 0, z1), r0, r1, VERTV, .4, 20)
    return m.fini()
def sucette():
    m = cr.M(); m.boite((-.12, -.12, 0), (.12, .12, .75), GRIS, .3); m.boite((-.11, -.66, .75), (.11, .66, 2.65), GRIS, .3)
    for s, k in ((1, 1), (-1, 0)): x = sorted((s * .11, s * .116)); m.boite((x[0], -.60, .83), (x[1], .60, 2.57), (.05, .05, .05), .5); vr.image(m, vr.affiche(k + (2 if s > 0 else 0)), .119, 0, .86, 1.14, 1.68, .7, 0 if s > 0 else math.pi)
    return m.fini()
def totem(): m = cr.M(); m.boite((-.06, -.38, 0), (.06, .38, 2.3), (.045, .05, .055), .5); m.boite((.06, -.32, .9), (.066, .32, 2.1), BLANC, .4); m.boite((.066, -.27, 1.2), (.069, .27, 1.75), (.24, .33, .20), .4); m.boite((.06, -.38, 2.14), (.068, .38, 2.3), ROUGE, .4); return m.fini()
def velov():
    """Station Vélo'v : borne et vingt points d'attache, sans vélo."""
    m = cr.M(); m.boite((-.16, -.24, 0), (.16, .24, 1.75), (.16, .17, .18), .4); m.boite((.16, -.17, 1.0), (.168, .17, 1.5), (.05, .07, .09), .9); m.boite((-.17, -.25, 1.75), (.17, .25, 1.95), ROUGE, .4)
    for i in range(20): y = 1.2 + i * .72; m.tube((0, y, 0), (0, y, .62), .075, .065, (.22, .23, .24), .35, 10); m.boite((-.05, y - .10, .60), (.09, y + .10, .84), (.18, .19, .20), .4); m.boite((.09, y - .05, .68), (.10, y + .05, .77), ROUGE, .4)
    return m.fini()
def arceaux():
    m = cr.M()
    for i in range(5):
        y = (i - 2) * .95; p = [(-.38, y, 0), (-.38, y, .62), (-.30, y, .76), (.30, y, .76), (.38, y, .62), (.38, y, 0)]
        for a, b in zip(p, p[1:]): m.tube(a, b, .024, .024, ACIER, .5, 8)
    return m.fini()
def armoire(): m = cr.M(); m.boite((-.20, -.62, 0), (.20, .62, .10), (.18, .18, .17), 0); m.boite((-.18, -.60, .10), (.18, .60, 1.32), (.115, .135, .12), .25); m.boite((-.21, -.63, 1.32), (.21, .63, 1.37), (.10, .12, .105), .25); m.boite((.18, -.004, .16), (.184, .004, 1.27), NOIR, 0); m.boite((.18, .06, .72), (.20, .09, .84), NOIR, .3); return m.fini()
def hydrant(): m = cr.M(); m.tube((0, 0, 0), (0, 0, .08), .16, .16, ROUGE, .3, 12, True); m.tube((0, 0, .08), (0, 0, .72), .10, .10, ROUGE, .35, 12); m.tube((0, 0, .72), (0, 0, .86), .13, .05, ROUGE, .35, 12, True); m.tube((0, -.17, .52), (0, .17, .52), .055, .055, (.40, .38, .34), .5, 10, True); return m.fini()
def potelet(): m = cr.M(); m.tube((0, 0, 0), (0, 0, .12), .06, .05, FER, .25, 10); m.tube((0, 0, .12), (0, 0, .98), .038, .036, FER, .25, 10); m.tube((0, 0, .98), (0, 0, 1.03), .05, .05, FER, .3, 10); m.tube((0, 0, 1.03), (0, 0, 1.10), .045, .012, (.50, .50, .48), .3, 10); return m.fini()
def croix():
    """Barrière croisée de trottoir, 1,75 m."""
    m = cr.M()
    for y in (-.875, .875): m.tube((0, y, 0), (0, y, 1.02), .028, .028, FER, .3, 8); m.tube((0, y, 1.02), (0, y, 1.08), .04, .012, FER, .3, 8)
    m.tube((0, -.875, .95), (0, .875, .95), .021, .021, FER, .3, 8); m.tube((0, -.875, .18), (0, .875, .18), .016, .016, FER, .3, 6); m.tube((0, -.875, .18), (0, .875, .95), .013, .013, FER, .3, 6); m.tube((0, -.875, .95), (0, .875, .18), .013, .013, FER, .3, 6); disque(m, (-.012, 0, .565), .075, .024, FER, .3, 12); return m.fini()
def grand_mat():
    """Mât de 15 m de la place : fût conique et couronne de projecteurs."""
    m = cr.M(); m.tube((0, 0, 0), (0, 0, .5), .26, .20, FER, .2, 16); m.tube((0, 0, .5), (0, 0, 14.4), .15, .075, FER, .25, 14); K = 24; R = 1.25; o = [(R * math.cos(2 * math.pi * i / K), R * math.sin(2 * math.pi * i / K), 14.4) for i in range(K + 1)]
    for a, b in zip(o, o[1:]): m.tube(a, b, .035, .035, FER, .25, 6)
    for i in range(4): a = math.pi / 2 * i; m.tube((0, 0, 14.15), (R * math.cos(a), R * math.sin(a), 14.4), .028, .024, FER, .25, 6)
    for i in range(8): a = 2 * math.pi * (i + .5) / 8; c, s = R * math.cos(a), R * math.sin(a); m.tube((c, s, 14.42), (c * 1.1, s * 1.1, 14.05), .10, .17, FER, .3, 10); m.tube((c * 1.1, s * 1.1, 14.052), (c * 1.1, s * 1.1, 14.045), .15, .15, (.62, .60, .52), .3, 10, True)
    return m.fini()
def horloge():
    m = cr.M(); m.tube((0, 0, 0), (0, 0, .6), .13, .08, FER, .2, 12); m.tube((0, 0, .6), (0, 0, 3.5), .05, .05, FER, .25, 10)
    for s in (1, -1): disque(m, (s * .10 if s > 0 else -.12, 0, 3.85), .33, .02, BLANC, .5, 24); x = .121 if s > 0 else -.126; m.boite((x, -.012, 3.85), (x + .005, .012, 4.08), NOIR, 0); m.boite((x, 0, 3.838), (x + .005, .16, 3.862), NOIR, 0)
    m.tube((-.10, 0, 3.85), (.10, 0, 3.85), .37, .37, FER, .3, 24); return m.fini()
def fontaine(): m = cr.M(); m.tube((0, 0, 0), (0, 0, .10), .26, .24, VERTV, .3, 14, True); m.tube((0, 0, .10), (0, 0, 1.05), .13, .11, VERTV, .3, 14); m.tube((0, 0, 1.05), (0, 0, 1.25), .15, .05, VERTV, .35, 14, True); m.tube((.10, 0, .85), (.24, 0, .80), .02, .018, (.35, .26, .10), .6, 8); return m.fini()
def terrasse(coul):
    """Table ronde, quatre chaises cannées et parasol."""
    def f():
        m = cr.M(); m.tube((0, 0, 0), (0, 0, .03), .24, .22, NOIR, .3, 12, True); m.tube((0, 0, .03), (0, 0, .71), .025, .025, NOIR, .3, 8); m.tube((0, 0, .71), (0, 0, .735), .35, .35, (.30, .29, .27), .6, 18, True)
        for i in range(4):
            a = math.pi / 2 * i + .4; c, s = math.cos(a), math.sin(a); P = lambda x, y, z: (x * c - y * s, x * s + y * c, z)
            for x, y in ((.55, -.18), (.55, .18), (.92, -.18), (.92, .18)): m.tube(P(x, y, 0), P(x, y, .45 if x < .6 else .86), .013, .013, (.20, .11, .05), .3, 5)
            for z, x0, x1, h in ((.44, .54, .94, .03), (.62, .905, .93, .22)): p = [np.array(P(x, y, zz)) for zz in (z, z + h) for x, y in ((x0, -.19), (x1, -.19), (x1, .19), (x0, .19))]; [m.quad([p[k] for k in F], [np.cross(p[F[1]] - p[F[0]], p[F[3]] - p[F[0]]) / (np.linalg.norm(np.cross(p[F[1]] - p[F[0]], p[F[3]] - p[F[0]])) + 1e-9)] * 4, (.34, .24, .12), .15) for F in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0))]
        m.tube((.02, 0, .7), (.02, 0, 2.62), .022, .022, (.35, .33, .29), .3, 8); m.tube((0, 0, 2.18), (0, 0, 2.64), 1.45, .03, coul, .05, 8); m.tube((0, 0, 2.02), (0, 0, 2.18), 1.44, 1.45, tuple(v * .85 for v in coul), .05, 8); return m.fini()
    return f
def pigeon(): m = cr.M(); G = (.13, .14, .16); m.tube((-.13, 0, .10), (0, 0, .11), .025, .055, G, .1, 7); m.tube((0, 0, .11), (.07, 0, .14), .055, .03, G, .1, 7); m.tube((.07, 0, .14), (.10, 0, .20), .03, .022, (.05, .08, .07), .4, 6); m.tube((.10, 0, .20), (.145, 0, .195), .024, .004, (.09, .10, .11), .1, 6); m.tube((0, .02, 0), (0, .02, .07), .005, .005, (.3, .08, .05), 0, 4); m.tube((0, -.02, 0), (0, -.02, .07), .005, .005, (.3, .08, .05), 0, 4); return m.fini()
MODELES = {'feu_a': lambda: feu(0), 'feu_b': lambda: feu(1), 'pieton_a': lambda: feu_pieton(0), 'pieton_b': lambda: feu_pieton(1), 'feu_velo': lambda: feu_velo(0), 'abribus': abribus, 'morris': morris, 'sucette': sucette, 'totem': totem, 'velov': velov, 'arceaux': arceaux, 'armoire': armoire, 'hydrant': hydrant,
           'potelet': potelet, 'croix': croix, 'grand_mat': grand_mat, 'horloge': horloge, 'fontaine': fontaine, 'table_rouge': terrasse((.30, .035, .030)), 'table_creme': terrasse(CREME), 'pigeon': pigeon}
