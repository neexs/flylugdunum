"""Petits détails de la rue : terrasses des vrais cafés (carte OpenStreetMap), ardoises, bacs, plaques d'égout, avaloirs, plaques de rue lyonnaises, affiches, boîtes aux lettres.
Appelé par creer_mobilier.py. Les textes sont découpés en petits rectangles colorés : aucun fichier image à charger dans le jeu."""
import math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import creer_rues as cr
FONTE, NOIR, GRIS = (.050, .049, .047), (.012, .012, .013), (.10, .11, .115)
def police(t, gras=True):
    for f in (('arialbd.ttf', 'DejaVuSans-Bold.ttf') if gras else ('arial.ttf', 'DejaVuSans.ttf')):
        try: return ImageFont.truetype(f, t)
        except OSError: pass
    return ImageFont.load_default()
def image(m, im, x, yc, z0, l, h, g=.3, a=0.):
    """Pose une image à peu de couleurs sur un plan tourné vers +x (pivoté de a autour de z), en fusionnant les pixels voisins semblables."""
    A = np.asarray(im.convert('RGB').quantize(7, dither=0).convert('RGB')); H, W = A.shape[:2]; fait = np.zeros((H, W), bool); c, s = math.cos(a), math.sin(a); k = lambda y, z: np.array([x * c - y * s, x * s + y * c, z]); n = np.array([c, s, 0.])
    for i in range(H):
        for j in range(W):
            if fait[i, j]: continue
            j1 = j
            while j1 < W and not fait[i, j1] and (A[i, j1] == A[i, j]).all(): j1 += 1
            i1 = i + 1
            while i1 < H and (A[i1, j:j1] == A[i, j]).all() and not fait[i1, j:j1].any(): i1 += 1
            fait[i:i1, j:j1] = True; y0, y1, z1, z2 = yc - l / 2 + l * j / W, yc - l / 2 + l * j1 / W, z0 + h * (1 - i1 / H), z0 + h * (1 - i / H)
            m.quad([k(y0, z1), k(y1, z1), k(y1, z2), k(y0, z2)], [n] * 4, tuple((A[i, j] / 255.) ** 2.2), g)
def ecrire(d, t, x, y, taille, coul, larg=None):
    f = police(taille)
    while larg and d.textlength(t, font=f) > larg and taille > 5: taille -= 1; f = police(taille)
    d.fontmode = '1'; d.text((x, y), t, font=f, fill=coul, anchor='mm')
def affiche(k):
    L, H = 54, 80; im = Image.new('RGB', (L, H), ((226, 190, 90), (40, 62, 92), (205, 74, 52), (232, 226, 210))[k]); d = ImageDraw.Draw(im)
    if k == 0: d.ellipse([10, 20, 44, 54], fill=(190, 52, 40)); d.rectangle([25, 8, 29, 62], fill=(30, 30, 34)); ecrire(d, 'JAZZ', 27, 69, 17, (30, 30, 34), 48)
    elif k == 1: [d.polygon([(4 + 12 * i, 52), (10 + 12 * i, 52 - h), (16 + 12 * i, 52)], fill=(236, 190, 88)) for i, h in enumerate((18, 30, 38, 24))]; ecrire(d, 'THÉÂTRE', 27, 66, 13, (238, 234, 222), 50); d.line([8, 74, 46, 74], fill=(238, 234, 222))
    elif k == 2: d.rectangle([8, 12, 46, 50], fill=(240, 226, 196)); d.ellipse([16, 20, 30, 34], fill=(40, 62, 92)); d.rectangle([28, 28, 42, 46], fill=(226, 170, 60)); ecrire(d, 'EXPO', 27, 64, 17, (245, 240, 228), 48)
    else: [d.rectangle([6 + 7 * i, 50 - 5 * (i * 3 % 7), 10 + 7 * i, 54], fill=(46, 84, 70)) for i in range(6)]; ecrire(d, 'CONCERT', 27, 14, 13, (180, 52, 42), 50); ecrire(d, 'ENTRÉE LIBRE', 27, 68, 8, (40, 40, 44), 50)
    return im
def plaque_rue(nom):
    """Plaque émaillée lyonnaise : fond bleu, liseré et lettres blancs."""
    def f():
        m = cr.M(); im = Image.new('RGB', (120, 72), (22, 48, 120)); d = ImageDraw.Draw(im); d.rectangle([3, 3, 116, 68], outline=(240, 240, 236)); mots = nom.upper().split(' '); L = ['', '']; k = 0
        for t in mots:
            if k == 0 and L[0] and len(L[0]) + len(t) > max(9, len(nom) * .5): k = 1
            L[k] = (L[k] + ' ' + t).strip()
        L = [x for x in L if x]
        for i, x in enumerate(L): ecrire(d, x, 60, 36 + (i - (len(L) - 1) / 2) * 24, 20, (240, 240, 236), 88)
        m.boite((0, -.35, 0), (.02, .35, .42), (.03, .05, .17), .4); image(m, im, .022, 0, 0, .70, .42, .5); return m.fini()
    return f
def egout():
    """Tampon de fonte : cadre, cercle et picots."""
    m = cr.M(); m.tube((0, 0, 0), (0, 0, .022), .40, .395, (.075, .073, .070), .15, 28, True); m.tube((0, 0, .022), (0, 0, .024), .355, .355, NOIR, 0, 28, True); m.tube((0, 0, .024), (0, 0, .027), .345, .34, FONTE, .25, 28, True)
    for i in range(-5, 6):
        for j in range(-5, 6):
            x, y = i * .056, j * .056
            if .07 < math.hypot(x, y) < .30: m.boite((x - .017, y - .017, .027), (x + .017, y + .017, .033), (.085, .083, .080), .35)
    return m.fini()
def regard():
    m = cr.M(); m.boite((-.31, -.31, 0), (.31, .31, .020), (.085, .083, .080), .2); m.boite((-.285, -.285, .020), (.285, .285, .022), NOIR, 0); m.boite((-.275, -.275, .022), (.275, .275, .025), FONTE, .25)
    for i in range(7): y = -.24 + i * .08; m.boite((-.24, y - .012, .025), (.24, y + .012, .030), (.085, .083, .080), .35)
    return m.fini()
def avaloir():
    """Grille de caniveau, allongée le long de la bordure (axe y)."""
    m = cr.M(); m.boite((-.19, -.36, 0), (.19, .36, .012), (.080, .078, .075), .2); m.boite((-.16, -.33, .012), (.16, .33, .014), (.004, .004, .004), 0)
    for i in range(12): y = -.305 + i * .0555; m.boite((-.16, y - .012, .014), (.16, y + .012, .024), FONTE, .3)
    return m.fini()
def ardoise():
    """Chevalet de menu, écrit à la craie."""
    m = cr.M(); im = Image.new('RGB', (48, 74), (26, 30, 30)); d = ImageDraw.Draw(im); ecrire(d, 'MENU', 24, 9, 13, (232, 228, 216)); d.line([8, 18, 40, 18], fill=(226, 180, 80))
    for i, t in enumerate(('Quenelle', 'Cervelle', 'de canut', 'Tarte', 'pralines')): ecrire(d, t, 24, 27 + i * 9, 9, (226, 180, 80) if i == 0 else (210, 208, 198), 42)
    BO = (.14, .075, .035); m.boite((.02, -.31, .02), (.05, .31, 1.06), BO, .15); image(m, im, .053, 0, .12, .52, .88, .1); m.boite((-.34, -.31, 0), (-.31, .31, .06), BO, .1)
    for y in (-.29, .29): m.tube((.03, y, 1.03), (-.325, y, 0), .016, .016, BO, .15, 6)
    return m.fini()
def bac(fleurs):
    """Bac de terrasse : buis taillé ou géraniums."""
    def f():
        m = cr.M(); m.boite((-.20, -.55, .03), (.20, .55, .48), (.045, .050, .048), .2); m.boite((-.215, -.565, .45), (.215, .565, .49), (.060, .065, .062), .25); R = np.random.default_rng(3 + fleurs)
        for _ in range(230 if not fleurs else 190):
            x, y = R.uniform(-.17, .17), R.uniform(-.52, .52); h = R.uniform(.55, 1.02 if not fleurs else .74); t = R.uniform(.025, .06); rouge = fleurs and h > .64 and R.random() < .55
            m.boite((x - t, y - t, h - t * 1.6), (x + t, y + t, h), tuple(np.array((.34, .022, .030) if rouge else (.030, .072, .020)) * R.uniform(.55, 1.5)), 0)
        return m.fini()
    return f
def lampe_table():
    m = cr.M(); m.tube((0, 0, .735), (0, 0, .75), .045, .045, NOIR, .3, 10, True); m.tube((0, 0, .75), (0, 0, .87), .008, .008, NOIR, .3, 6); m.tube((0, 0, .87), (0, 0, .95), .055, .035, (.62, .60, .52), .2, 12, True); return m.fini()
def boite_poste():
    J = (.62, .40, .012); m = cr.M(); m.boite((-.16, -.22, 0), (.16, .22, .55), (.09, .09, .09), .2); m.boite((-.19, -.27, .55), (.19, .27, 1.38), J, .4); m.boite((-.20, -.28, 1.38), (.20, .28, 1.43), (.50, .32, .010), .4); m.boite((.19, -.19, 1.22), (.195, .19, 1.26), NOIR, 0)
    im = Image.new('RGB', (46, 22), (253, 168, 24)); ecrire(ImageDraw.Draw(im), 'COURRIER', 23, 11, 10, (24, 44, 110), 42); image(m, im, .193, 0, .88, .46, .22, .4); return m.fini()
def horodateur(): m = cr.M(); m.boite((-.13, -.17, 0), (.13, .17, 1.45), (.075, .085, .095), .35); m.boite((.13, -.12, 1.08), (.137, .12, 1.28), (.05, .08, .08), .9); m.boite((.13, -.10, .80), (.137, .10, 1.0), (.25, .26, .27), .5); m.boite((-.15, -.19, 1.45), (.17, .19, 1.50), (.05, .055, .06), .4); m.tube((0, 0, 1.5), (0, 0, 1.95), .025, .025, GRIS, .3, 8); m.boite((-.015, -.16, 1.9), (.015, .16, 2.22), (.02, .07, .30), .4); return m.fini()
def silo():
    """Silo à verre."""
    V = (.040, .115, .055); m = cr.M(); m.tube((0, 0, 0), (0, 0, .12), .70, .74, (.06, .06, .06), .2, 20); m.tube((0, 0, .12), (0, 0, 1.25), .74, .74, V, .3, 20); m.tube((0, 0, 1.25), (0, 0, 1.68), .74, .40, V, .3, 20, True); m.tube((0, 0, 1.68), (0, 0, 1.78), .09, .09, NOIR, .3, 10, True)
    for s in (1, -1): m.tube((s * .55, 0, 1.38), (s * .68, 0, 1.33), .13, .13, NOIR, .1, 14, True)
    return m.fini()
MODELES = {'egout': egout, 'regard': regard, 'avaloir': avaloir, 'ardoise': ardoise, 'bac_buis': bac(0), 'bac_fleurs': bac(1), 'lampe_table': lampe_table, 'boite_poste': boite_poste, 'horodateur': horodateur, 'silo': silo}
def poser(G, don, dos, w, alt, SD, PA, objets, rues, zone, existantes):
    """Complète G ; rend les modèles de plaques de rue. Coordonnées en mètres, sauf la carte (pixels)."""
    from scipy import ndimage as nd
    X0, Y0, X1, Y1 = zone; i = json.load(open(dos + '/infos.json')); B = np.asarray(Image.open(dos + '/masque_batiments.png')); B = B if B.ndim == 2 else B[..., 0]; loin = nd.distance_transform_edt(B < 200) * .5; R = np.random.default_rng(21)
    bat = lambda q: float(loin[int(np.clip((q[1] - i['y0']) * 2, 0, loin.shape[0] - 1)), int(np.clip((q[0] - i['x0']) * 2, 0, loin.shape[1] - 1))]); dedans = lambda q: X0 + 3 < q[0] < X1 - 3 and Y0 + 3 < q[1] < Y1 - 3
    passage = lambda q, m=.5: any(abs((q - p[:2]) @ np.array([-p[3], p[2]])) < p[5] / 2 + m and abs((q - p[:2]) @ p[2:4]) < p[4] / 2 + m for p in PA); occupe = [np.array(t[0][:2]) for L in G.values() for t in L if not isinstance(t[0], float)]
    libre = lambda q, r: all(np.hypot(*(q - o)) > r for o in occupe); met = lambda k, q, a, r=True: (G.setdefault(k, []).append(((*q, alt(q)), a)), occupe.append(np.array(q)) if r else None)
    def poser_plat(k, q, a):  # pièces de fonte : jamais à moitié enfoncées dans une pente ou une bordure
        z = [alt(q + np.array(d)) for d in ((0, 0), (.3, .3), (-.3, .3), (.3, -.3), (-.3, -.3))]
        if max(z) - min(z) < .05: G.setdefault(k, []).append(((*q, max(z)), a))
    mur = lambda q: np.array([bat(q + [.6, 0]) - bat(q - [.6, 0]), bat(q + [0, .6]) - bat(q - [0, .6])]); n = 0
    for o in objets:  # terrasses des établissements que la carte signale avec des tables dehors
        if o.get('amenity') not in ('restaurant', 'cafe', 'bar', 'pub', 'fast_food') or o.get('outdoor_seating') not in ('yes', 'pedestrian_zone'): continue
        c = w(o['p']);
        if not dedans(c) or any(np.hypot(*(c - e)) < 9 for e in existantes): continue
        g = [c + [x, y] for x in np.arange(-11, 11.1, .7) for y in np.arange(-11, 11.1, .7)]; g = [q for q in g if dedans(q) and 1.7 < bat(q) < 4.6 and SD(q)[0] < -1.75 and not passage(q, 1.6)]; pris = []; coul = 'creme' if R.random() < .6 else 'rouge'
        for q in sorted(g, key=lambda q: np.hypot(*(q - c))):
            if len(pris) >= 6: break
            if libre(q, 2.45): met('table_' + coul, q, R.uniform(0, 6.28)); G.setdefault('lampe_table', []).append(((*q, alt(q)), 0.)) if len(pris) % 2 == 0 else None; pris.append(q)
        if len(pris) < 2: continue
        n += 1; m_ = np.mean(pris, 0); gr = mur(pris[0]); a = math.atan2(gr[1], gr[0]); t = np.array([-math.sin(a), math.cos(a)]); e = [(q - m_) @ t for q in pris]
        for s, ex in ((1, max(e)), (-1, min(e))):  # bacs aux deux bouts, ardoise à l'entrée
            q = m_ + t * (ex + s * 1.9)
            if bat(q) > .7 and SD(q)[0] < -.6 and libre(q, .8) and not passage(q): met('bac_' + ('fleurs' if coul == 'rouge' else 'buis'), q, a + math.pi / 2)
        q = m_ + t * (max(e) + 2.8)
        if bat(q) > .6 and SD(q)[0] < -.6 and libre(q, .7) and not passage(q): met('ardoise', q, a)
    for o in objets:
        c = w(o['p']); k = {'post_box': 'boite_poste', 'vending_machine': 'horodateur', 'recycling': 'silo'}.get(o.get('amenity'))
        if k and dedans(c) and bat(c) > .9 and SD(c)[0] < -.9 and libre(c, 1.2): g = np.array([SD(c + [1, 0])[0] - SD(c - [1, 0])[0], SD(c + [0, 1])[0] - SD(c - [0, 1])[0]]); met(k, c, math.atan2(-g[1], -g[0]))
    for r in rues:  # tampons sur la chaussée, grilles au caniveau, regards sur le trottoir
        L = [w(p) for p in r['trace']]; s = np.r_[0, np.cumsum([np.hypot(*(b - a)) for a, b in zip(L, L[1:])])]
        for k, pas in (('egout', 31.), ('avaloir', 38.), ('regard', 27.)):
            for d in np.arange(R.uniform(4, 14), s[-1], pas):
                j = min(int(np.searchsorted(s, d)), len(L) - 1); a, b = L[j - 1], L[j]; u = (b - a) / max(np.hypot(*(b - a)), 1e-6); v = np.array([-u[1], u[0]]) * R.choice((-1, 1)); q = a + u * (d - s[j - 1])
                if k == 'egout': q = q + v * R.uniform(.3, 1.4); ok = SD(q)[0] > .8
                else:
                    f = next((e for e in np.arange(0, 14, .05) if (SD(q + v * e)[0] < .27 if k == 'avaloir' else SD(q + v * e)[0] < -1.3)), None); ok = f is not None and f > .3; q = q + v * (f or 0)
                if ok and dedans(q) and bat(q) > .5 and libre(q, 1.) and not passage(q, .6) and not any(np.hypot(*(q - np.array(t[0][:2]))) < 12 for t in G.get(k, [])): poser_plat(k, q, math.atan2(v[1], v[0]))
    for c in ((2650, 1700), (3250, 2000), (2150, 2650), (3350, 2950), (4420, 3050), (2760, 2420)):  # quelques pigeons de plus
        for _ in range(11): q = w(np.add(c, R.normal(0, 17, 2))); SD(q)[0] < -1.5 and bat(q) > 1 and not passage(q) and G.setdefault('pigeon', []).append(((*q, alt(q)), R.uniform(0, 6.28)))
    print('terrasses de la carte :', n); return plaques(G, dos, w, alt, rues, dedans)
def plaques(G, dos, w, alt, rues, dedans):
    """Une plaque à chaque extrémité de rue proche de la place, posée sur le vrai mur par lancer de rayon."""
    from creer_lumiere import lire_glb
    T = []; GE = []
    for f in ('facades', 'murs_1', 'murs_2'):
        J, acc = lire_glb(f'{dos}/{f}.glb')
        for p in (p for m in J['meshes'] for p in m['primitives']): P = acc(p['attributes']['POSITION']); t = P[acc(p['indices']).reshape(-1, 3)]; c = t.mean(1); g = (c[:, 0] > -520) & (c[:, 0] < 70) & (c[:, 1] > -710) & (c[:, 1] < -215) & (c[:, 2] < 14); T.append(t[g]); GE.append(np.rint(acc(p['attributes']['_INFO'])[acc(p['indices']).reshape(-1, 3)[:, 0]][g][:, 0]))
    T = np.concatenate(T).astype(np.float64); GE = np.concatenate(GE); C = T.mean(1); M = {}; faits = []
    def rayon(o, d):
        pr = (np.abs(C[:, 0] - o[0]) < 20) & (np.abs(C[:, 1] - o[1]) < 20); t = T[pr]; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-9; a = np.where(ok, a, 1); s = o - t[:, 0]; u = (s * h).sum(1) / a; q = np.cross(s, e1); v = (q @ d) / a; k = (e2 * q).sum(1) / a; ok &= (u >= 0) & (v >= 0) & (u + v <= 1) & (k > .3)
        if not ok.any(): return None
        j = np.where(ok, k, 1e9).argmin(); n = np.cross(e1[j], e2[j]); return float(k[j]), n / np.linalg.norm(n), GE[pr][j]
    for r in rues:
        nom = r['nom']
        if not nom or nom.startswith('Pont'): continue
        L = [w(p) for p in r['trace']]
        for a, b in ((L[0], L[1]), (L[-1], L[-2])) if len(L) > 1 else ():
            l = np.hypot(*(b - a))
            if l < 8 or not dedans(a): continue
            u = (b - a) / l
            for s in (1, -1):
                v = np.array([-u[1], u[0]]) * s
                for d in np.arange(8., 21., .8):
                    o = a + u * d; z = alt(o) + 3.7; c = rayon(np.array([*o, z]), np.array([*v, 0.])) if dedans(o) and d < l + 6 else None
                    if c is None or not 2.5 < c[0] < 13 or abs(c[1][2]) > .1 or abs(c[1][:2] @ v) < .9: continue
                    n = c[1][:2] * (-1 if c[1][:2] @ v > 0 else 1); t = np.array([-n[1], n[0]]); cote = [rayon(np.array([*(o + t * k), z + h]), np.array([*v, 0.])) for k in (-.34, .34) for h in (0, .4)]
                    if c[2] not in (0, 1, 10) or any(x is None or abs(x[0] - c[0]) > .12 or x[2] not in (0, 1, 10) for x in cote): continue
                    q = o + v * c[0] + n * .03
                    if any(nom == m and np.hypot(*(q - p)) < 60 or np.hypot(*(q - p)) < 2 for m, p in faits): continue
                    k = 'plaque_' + nom; M[k] = plaque_rue(nom); G.setdefault(k, []).append(((*q, z), math.atan2(n[1], n[0]))); faits.append((nom, q)); break
    print(len(faits), 'plaques de rue :', sorted({m for m, _ in faits}), [tuple(np.round(p, 1).tolist()) for _, p in faits][:6]); return M
