"""Crée les arbres 3D (inventaire de la Métropole) et le sol de secours (modèle de terrain 2018).
Usage : python creer_arbres.py ARCHIVE.zip arbres.json DOSSIER   (après convertir_batiments.py)
Sorties : arbres/loin_<case>.glb, arbres/<case>.glb, sol.glb, arbres.json (cases), masque.png complété."""
import sys, os, io, json, math, struct, zipfile, re
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
from compresser import ecrire
CASE = 130.0
# hauteur du fût, étagement et forme du houppier, couleur du feuillage, couleur du tronc
TYPES = {
    'platane': dict(fut=.27, boules=9, forme=(1, .62), feuille=(.112, .142, .056), tronc=(.56, .53, .43)),
    'tilleul': dict(fut=.22, boules=7, forme=(.92, .74), feuille=(.078, .118, .042), tronc=(.27, .23, .19)),
    'erable': dict(fut=.25, boules=6, forme=(.96, .66), feuille=(.095, .128, .046), tronc=(.33, .29, .24)),
    'sombre': dict(fut=.24, boules=7, forme=(1, .66), feuille=(.062, .094, .040), tronc=(.29, .26, .23)),
    'pourpre': dict(fut=.24, boules=5, forme=(.94, .68), feuille=(.085, .040, .040), tronc=(.24, .18, .16)),
    'buisson': dict(fut=.02, boules=1, forme=(1, 1), feuille=(.070, .118, .036), tronc=(.25, .20, .15)),
    'conifere': dict(fut=.08, boules=8, forme=(1, 1), feuille=(.036, .066, .038), tronc=(.27, .20, .15)),
}
GENRES = {'Platanus': 'platane', 'Tilia': 'tilleul', 'Acer': 'erable', 'Fraxinus': 'erable', 'Quercus': 'sombre', 'Celtis': 'sombre', 'Prunus': 'pourpre',
          'Pinus': 'conifere', 'Cedrus': 'conifere', 'Picea': 'conifere', 'Abies': 'conifere', 'Cupressus': 'conifere', 'Taxus': 'conifere', 'Sequoia': 'conifere'}

# Haies et jardinières de Bellecour, relevées sur donnees/place_brute.png (10 pixels par mètre) : début, fin, largeur en m
HAIES = [((1355, 2570), (1290, 2770), 3.6), ((1740, 2730), (1695, 2880), 3.4), ((1375, 2492), (1600, 2590), 2.4), ((1622, 2602), (1900, 2708), 2.4), ((1925, 2712), (2130, 2805), 2.6), ((1480, 2905), (1650, 2960), 2.4), ((1650, 2960), (1860, 3030), 2.4), ((2675, 3005), (3005, 3135), 2.6), ((3150, 3210), (3290, 3262), 3.2), ((3312, 3262), (3528, 3355), 3.0), ((3088, 3345), (3488, 3462), 2.6), ((2450, 3155), (2570, 3190), 2.4), ((1560, 2660), (1585, 2690), 3.0), ((1530, 2765), (1560, 2800), 3.0)] + [((x - 9, y - 4), (x + 9, y + 4), 2.6) for x, y in ((1920, 1320), (2018, 1358), (2118, 1398), (2216, 1436), (2315, 1474), (2413, 1513))]
HAIES += [((1725, 1475), (1800, 1505), 3.0), ((1712, 1525), (1775, 1550), 4.5), ((1710, 1570), (1745, 1575), 2.5), ((1430, 2140), (1525, 2092), 4.0), ((3916, 2030), (3898, 2092), 1.6), ((4032, 2070), (4048, 2120), 2.2)]
def texture_feuilles(nom, src, graine):
    """Planche de quatre rameaux composés de vraies feuilles photographiées (ambientCG, CC0)."""
    R = np.random.default_rng(graine); f = f'{src}/feuilles/{nom}_1K-JPG_'; c = np.asarray(Image.open(f + 'Color.jpg').convert('RGB')).astype(np.float32); o = np.asarray(Image.open(f + 'Opacity.jpg').convert('L')).copy(); c = c / c[o > 128].mean(0) ; c = c * .35 + c[..., 1:2] * .65; c = c * np.array([196, 206, 168]); F = []
    for i in range(3):
        for j in range(3): b = (j * 341, i * 341, j * 341 + 341, i * 341 + 341); F.append(Image.fromarray(np.dstack([np.clip(c, 0, 255), o]).astype(np.uint8)).crop(b))
    N = 2048; pl = Image.new('RGBA', (N, N), (0, 0, 0, 0)); large = nom == 'LeafSet025'
    for q in range(4):
        x0, y0 = q % 2 * N // 2, q // 2 * N // 2; ce = Image.new('RGBA', (N // 2, N // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ce); ax = [(512 + R.uniform(-24, 24), 1012)]; an = -math.pi / 2
        for k in range(9): an += R.uniform(-.16, .16); ax.append((ax[-1][0] + 100 * math.cos(an), ax[-1][1] + 100 * math.sin(an)))
        d.line(ax, fill=(118, 100, 80, 255), width=9); P = []
        for k in range(1, 10):
            for cote in (-1, 1, -1, 1):
                t = R.uniform(0, 1); x, y = ax[k][0], ax[k][1]; a_ = -math.pi / 2 + cote * R.uniform(.55, 1.25); l = R.uniform(60, 330) * (1 - .045 * k); e = (x + l * math.cos(a_), y + l * math.sin(a_)); d.line([(x, y), e], fill=(118, 104, 78, 255), width=5)
                for m in np.linspace(.3, 1, 5 if not large else 4): P.append((x + (e[0] - x) * m, y + (e[1] - y) * m, a_ + R.uniform(-.7, .7)))
        P.append((*ax[-1], an)); R.shuffle(P)
        for i, (x, y, a_) in enumerate(P):
            im = F[int(R.integers(0, 9))]; t = int(R.uniform(.72, 1.12) * (140 if large else 124)); im = im.resize((max(8, int(t * R.uniform(.55, 1))), t), Image.LANCZOS).rotate(-math.degrees(a_) - 90 + R.uniform(-22, 22), expand=True, resample=Image.BICUBIC); v = .62 + .48 * i / len(P) + R.normal(0, .06); r, g, b_, al = im.split(); im = Image.merge('RGBA', [z.point(lambda q_, v=v: int(min(255, q_ * v))) for z in (r, g, b_)] + [al])
            c0 = (int(x - im.width / 2 + t * .42 * math.cos(a_)), int(y - im.height / 2 + t * .42 * math.sin(a_))); ce.alpha_composite(im, (max(0, min(N // 2 - im.width, c0[0])), max(0, min(N // 2 - im.height, c0[1]))))
        pl.paste(ce, (x0, y0))
    a = np.asarray(pl).copy(); v = a[..., 3] < 10; a[v, :3] = (112, 116, 100); b = io.BytesIO(); Image.fromarray(a).quantize(255, method=Image.FASTOCTREE, dither=0).save(b, 'PNG', optimize=True); return b.getvalue()

def sans_feuilles(a):
    """Remplace le feuillage et les ombres de la photo aérienne par la couleur du sol alentour."""
    f = a.astype(np.float32); l = f.mean(2); mal = (f[..., 1] - (f[..., 0] + f[..., 2]) / 2 > 3.5) | (l < 62)
    mal = np.asarray(Image.fromarray((mal * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0; bon = (~mal).astype(np.float64)
    def flou(x, r):
        for ax in (0, 1, 0, 1):
            n = x.shape[ax]; c = np.concatenate([np.zeros_like(np.take(x, [0], ax)), np.cumsum(x, ax)], ax); i = np.arange(n); x = (np.take(c, np.minimum(i + r + 1, n), ax) - np.take(c, np.maximum(i - r, 0), ax)) / (2 * r + 1)
        return x
    m = np.median(f[~mal], 0) if bon.any() else np.array([140., 130, 120]); w1, w2 = flou(bon, 8), flou(bon, 40); o = f.copy()
    for k in range(3):
        g = f[..., k] * bon; large = (flou(g, 40) + m[k] * .01) / (w2 + .01); o[..., k] = np.where(mal, (flou(g, 8) + large * .05) / (w1 + .05), f[..., k])
    return np.clip(o, 0, 255).astype(np.uint8)

def modele(nom, cartes, taille, graine, cotes):
    """Arbre de hauteur 1 et de houppier de diamètre 1 : charpente ramifiée, rameaux portés par les branches fines."""
    if nom == 'buisson': # taillé : rameaux en surface d'un volume arrondi, jusqu'au sol
        T = TYPES[nom]; R = np.random.default_rng(graine); F = [[], [], [], [], []]; cartes = max(60, cartes // 5)
        for c in range(cartes):
            d = R.normal(0, 1, 3); d[2] = abs(d[2]); d /= np.linalg.norm(d); d = np.sign(d) * np.abs(d) ** .72; o = d * np.array([.46, .46, .84]) * R.uniform(.80, 1.0); nr = d / np.linalg.norm(d); la = np.cross(nr, R.normal(0, 1, 3)); la /= np.linalg.norm(la); up = np.cross(la, nr) * .8 + nr * R.uniform(.2, .8); up /= np.linalg.norm(up); t = .46 * R.uniform(.8, 1.2); te = np.array(T['feuille']) * R.uniform(.7, 1.2) * (.55 + .5 * o[2]); qd = R.integers(0, 2, 2) * .5
            for u, v in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): F[0].append(o + (la * u + up * (v - .45)) * t); F[1].append(nr * .8 + np.array([0, 0, .35])); F[2].append(te); F[3].append((qd[0] + .25 + u * .496, qd[1] + .498 - v * .496))
            k = 4 * c; F[4] += [k, k + 1, k + 2, k, k + 2, k + 3]
        B = [[(0, 0, 0), (.02, 0, 0), (0, 0, .3)], [(0, 1, 0)] * 3, [T['tronc']] * 3, [(0, 0)] * 3, [0, 1, 2]]
        return [[np.array(x, np.uint32 if i == 4 else np.float32) for i, x in enumerate(g)] for g in (F, B)]
    T = TYPES[nom]; R = np.random.default_rng(graine); fut = T['fut']; con = nom == 'conifere'; B = [[], [], [], [], []]; bouts = []; E = np.array([1, 1, .62])  # hauteur d'arbre : environ 1,6 diamètre
    def tige(a, b, r1, r2, v0):
        n = max(3, cotes if r1 > .013 else 3 if cotes < 5 or r1 < .007 else 4); d = (b - a) / E; d = d / (np.linalg.norm(d) + 1e-9); x = np.cross(d, [.13, .98, .11]); x /= np.linalg.norm(x); y = np.cross(d, x); m = len(B[0]); lo = float(np.linalg.norm((b - a) / E))
        for i in range(n + 1):
            w = 2 * math.pi * i / n; o = x * math.cos(w) + y * math.sin(w)
            for p, r, v in ((a - (b - a) * .035, r1, v0), (b + (b - a) * .035, r2, v0 + lo * 3.2)): B[0].append(p + o * r * E); B[1].append(o); B[2].append(np.power(np.array(T['tronc']), 1.5) * (.55 + .55 * min(1, p[2] / max(fut, .05) * .6 + .5)) * 1.35); B[3].append((i / n * max(1, round(r1 * 60)), v))
        for i in range(n): j = m + 2 * i; B[4].extend([j, j + 2, j + 1, j + 1, j + 2, j + 3])
    cen = np.array([0, 0, fut + (1 - fut) * .52]); demi = np.array([.5, .5, (1 - fut) * .52])
    def pousser(p, d, lo, r, niv):
        """Une branche : quelques segments courbes, puis des rameaux ; elle reste dans le houppier."""
        n = 3 if niv < 2 else 2
        for i in range(n):
            d = d + R.normal(0, .17, 3) + np.array([0, 0, .10 if niv < 2 else -.02]); d /= np.linalg.norm(d); q = p + d * lo / n * E * np.array([1, 1, 1]); e = np.linalg.norm((q - cen) / demi)
            if e > 1: q = cen + (q - cen) / e * R.uniform(.93, 1.0)
            r2 = r * (.80 if i < n - 1 else .62)
            if r > (.0042 if cotes > 4 else .011): tige(p, q, r, r2, R.uniform(0, 5))  # les brindilles sont cachées par les feuilles
            if niv >= 2 or (niv == 1 and i > 0): bouts.append((p, q, d, niv))
            if niv < 3 and (i > 0 or niv > 0):
                for _ in range(2 if niv < 2 else 1):
                    x = np.cross(d, R.normal(0, 1, 3)); x /= np.linalg.norm(x) + 1e-9; f = d * .62 + x * R.uniform(.55, .95); pousser(q, f / np.linalg.norm(f), lo * R.uniform(.50, .72), r2 * .62, niv + 1)
            p, r = q, r2
    top = np.array([R.uniform(-.02, .02), R.uniform(-.02, .02), fut * 1.02]); mi = np.array([R.uniform(-.012, .012), R.uniform(-.012, .012), fut * .5]); base = .032 if nom != 'platane' else .028
    tige(np.zeros(3), np.array([0, 0, fut * .07]), base * 1.55, base * 1.08, 0); tige(np.array([0, 0, fut * .07]), mi, base * 1.08, base * .92, .3); tige(mi, top, base * .92, base * .84, 1.6)
    if con:
        tige(top, np.array([0, 0, .97]), base * .8, .004, 3)
        for i in range(34): z = fut + (1 - fut) * (i + .5) / 35; a = 2.4 * i; l = .47 * (1 - (i + .5) / 36) + .04; pousser(np.array([0, 0, z]), np.array([math.cos(a), math.sin(a), -.12]), l, .006, 2)
    else:
        k = 5 if nom != 'platane' else 4
        for i in range(k): a = 2 * math.pi * i / k + R.uniform(-.35, .35); el = R.uniform(.55, 1.05); pousser(top, np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]), R.uniform(.34, .46), base * .50, 0)
        pousser(top, np.array([R.uniform(-.15, .15), R.uniform(-.15, .15), 1.]), .50, base * .56, 0)
    F = [[], [], [], [], []]; n = 0; po = np.array([(1.0 if b[3] >= 2 else .55) * (.25 + np.linalg.norm((b[1] - cen) / demi)) for b in bouts]); po /= po.sum()
    ch = R.choice(len(bouts), int(cartes * 1.3), p=po); av = R.uniform(.1, 1.0, len(ch)); pts = np.array([bouts[i][0] + (bouts[i][1] - bouts[i][0]) * a for i, a in zip(ch, av)]); ar = cKDTree(pts / E); vois = ar.query(pts / E, k=9)[0][:, -1]; pa = ar.query_pairs(.085, output_type='ndarray'); co = connected_components(coo_matrix((np.ones(len(pa)), pa.T), (len(pts),) * 2), directed=False)[1]; vois = vois + 9. * (co != np.bincount(co).argmax()); garde = np.sort(np.argsort(vois)[:cartes])  # aucune touffe isolée en l'air
    for c in garde:
        p, q, d, _ = bouts[ch[c]]; o = pts[c]; dir_ = d * .55 + R.normal(0, .5, 3) + np.array([0, 0, -.18 if nom != 'platane' else -.05]); ext = (o - cen) / demi; dir_ += ext * .45; dir_ /= np.linalg.norm(dir_); la = np.cross(dir_, R.normal(0, 1, 3) + ext * .4); la /= np.linalg.norm(la) + 1e-9; t = taille * R.uniform(.72, 1.18); e = np.linalg.norm(ext); nf = np.cross(la, dir_); nf = nf if nf @ ext > 0 else -nf
        no = ext / (e + 1e-6) * .62 + nf * .48 + np.array([0, 0, .22]); no /= np.linalg.norm(no); ao = np.clip(.46 + .50 * e + .14 * ext[2], .40, 1.15) * R.uniform(.82, 1.16); qd = R.integers(0, 2, 2) * .5; te = np.array(T['feuille']) * ao * np.array([R.uniform(.88, 1.16), 1, R.uniform(.85, 1.1)])
        for u, v in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): F[0].append(o + (la * u + dir_ * (v - .12)) * t * E + nf * (-.10 * t * (v - .5) ** 2)); F[1].append(no); F[2].append(te); F[3].append((qd[0] + .25 + u * .496, qd[1] + .498 - v * .496))
        F[4] += [n, n + 1, n + 2, n, n + 2, n + 3]; n += 4
    return [[np.array(x, np.uint32 if i == 4 else np.float32) for i, x in enumerate(g)] for g in (F, B)]

def glb_instances(chemin, groupes, png):
    J = {'asset': {'version': '2.0'}, 'extensionsUsed': ['EXT_mesh_gpu_instancing'], 'extensionsRequired': ['EXT_mesh_gpu_instancing'], 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [],
         'images': [{'uri': ('../' if '/arbres/' in chemin.replace('\\', '/') else '') + n_} for n_ in ('feuilles.png', 'ecorce.jpg', 'feuilles2.png')], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}, {'magFilter': 9729, 'minFilter': 9987}], 'textures': [{'source': i, 'sampler': i % 2} for i in range(3)],
         'materials': [{'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0}, 'alphaMode': 'MASK', 'alphaCutoff': .36, 'doubleSided': True}, {'pbrMetallicRoughness': {'baseColorTexture': {'index': 1}, 'metallicFactor': 0}}, {'pbrMetallicRoughness': {'baseColorTexture': {'index': 2}, 'metallicFactor': 0}, 'alphaMode': 'MASK', 'alphaCutoff': .36, 'doubleSided': True}]}
    B = io.BytesIO()
    def acc(a, ty, ct, cible=None, mm=False):
        while B.tell() % 4: B.write(b'\0')
        v = {'buffer': 0, 'byteOffset': B.tell(), 'byteLength': a.nbytes}; B.write(a.tobytes())
        if cible: v['target'] = cible
        J['bufferViews'].append(v); d = {'bufferView': len(J['bufferViews']) - 1, 'componentType': ct, 'count': len(a), 'type': ty}
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    for mod, inst, large in groupes:
        pr = []
        for k, g in enumerate(mod):
            if g is None: continue
            pr.append({'attributes': {'POSITION': acc(g[0], 'VEC3', 5126, 34962, True), 'NORMAL': acc(g[1], 'VEC3', 5126, 34962), 'COLOR_0': acc(g[2], 'VEC3', 5126, 34962), 'TEXCOORD_0': acc(g[3], 'VEC2', 5126, 34962)}, 'indices': acc(g[4], 'SCALAR', 5125, 34963), 'material': 2 if k == 0 and large else k})
        J['meshes'].append({'primitives': pr}); t = np.array([i[0] for i in inst], np.float32); r = np.array([(0, 0, math.sin(i[1] / 2), math.cos(i[1] / 2)) for i in inst], np.float32); s = np.array([i[2] for i in inst], np.float32)
        J['nodes'].append({'mesh': len(J['meshes']) - 1, 'extensions': {'EXT_mesh_gpu_instancing': {'attributes': {'TRANSLATION': acc(t, 'VEC3', 5126, None, True), 'ROTATION': acc(r, 'VEC4', 5126), 'SCALE': acc(s, 'VEC3', 5126)}}}}); J['scenes'][0]['nodes'].append(len(J['nodes']) - 1)
    if all(g[0] is None for g, _, _ in groupes): [J.pop(k) for k in ('images', 'samplers', 'textures')]; J['materials'] = [{'pbrMetallicRoughness': {'metallicFactor': 0}}] * 2
    b = B.getvalue(); b += b'\0' * (-len(b) % 4); J['buffers'] = [{'byteLength': len(b)}]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4)
    ecrire(chemin, struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(b), b'BIN\0') + b)

def main(arch, fic, sortie):
    info = json.load(open(sortie + '/infos.json')); mn = np.array([info['x0'], info['y0']]); m = np.asarray(Image.open(sortie + '/masque_batiments.png')).copy(); H, W = m.shape[:2]; P = cb.PAS_MASQUE
    # Sol : triangles du terrain, et altitude au mètre
    z = zipfile.ZipFile(arch); f = next(n for n in z.namelist() if n.endswith('.gml') and '_TIN_' in n); base = f.rsplit('/', 1)[0] + '/'; s = z.read(f).decode('utf8', 'replace')
    uv = {}
    for t in re.findall(r'<app:ParameterizedTexture>.*?</app:ParameterizedTexture>', s, re.S):
        img = re.search(r'<app:imageURI>([^<]+)', t)[1]
        for r, c in re.findall(r'ring="#([^"]+)">([^<]+)', t): uv[r] = (img, c)
    G = {}
    for r, c in re.findall(r'<gml:LinearRing gml:id="([^"]+)">\s*<gml:posList[^>]*>([^<]+)', s):
        if r in uv:
            g = G.setdefault(uv[r][0], ([], [])); g[0].append(np.array(c.split()[:9], float).reshape(3, 3)); g[1].append(np.array(uv[r][1].split()[:6], float).reshape(3, 2))
    alt = Image.new('F', (W // 2, H // 2), -999.); d = ImageDraw.Draw(alt); lots = []
    for img, (v, t) in G.items():
        v = cb.local(np.concatenate(v)); t = np.concatenate(t); q = (v[:, :2] - mn) / P / 2; zz = v[:, 2].reshape(-1, 3).mean(1)
        for i in range(len(zz)): d.polygon([tuple(q[3 * i + k]) for k in range(3)], fill=float(zz[i]))
    alt = np.asarray(alt); np.save(os.path.join(os.path.dirname(fic), 'altitude_sol.npy'), alt.astype(np.float32))
    # Arbres
    R = np.random.default_rng(12); arbres = []; mt = Image.new('L', (W, H)); dm = ImageDraw.Draw(mt)
    for a in json.load(open(fic))['features']:
        p = a['properties']; h, di = p.get('hauteurtotale_m') or 0, p.get('diametrecouronne_m') or 0
        if h < 2 or di < 1 or p.get('genre') in ('Emplacement libre', 'Souche'): continue
        lo, la = np.radians(a['geometry']['coordinates'][:2]); q = (cb.ecef(lo, la, cb.ORIG[2]) - cb.O) @ cb.ROT.T; x, y = ((q[:2] - mn) / P).astype(int)
        if not (0 <= x < W and 0 <= y < H) or alt[min(y // 2, H // 2 - 1), min(x // 2, W // 2 - 1)] < -900 or m[y, x, 1] > 127: continue
        g = alt[min(y // 2, H // 2 - 1), min(x // 2, W // 2 - 1)]; di = min(max(di, h * .34), h * 1.25); r = (di / 2 + 1.3) / P; dm.ellipse([x - r, y - r, x + r, y + r], fill=255)
        ty = GENRES.get(p['genre'], 'tilleul'); ty = 'platane' if ty == 'pourpre' and 'pourpre' not in str(p.get('essencefrancais')).lower() and h > 9 else ty
        arbres.append((ty, (q[0], q[1], g - .08), R.uniform(0, 6.28), (di * R.uniform(.95, 1.1), di * R.uniform(.95, 1.1), h * R.uniform(.94, 1.06)), int(R.integers(0, 2))))
    fa = os.path.join(os.path.dirname(fic), 'arbres_ajoutes.json')  # vus dans le relief mais absents de l'inventaire
    for qx, qy, h, di in (json.load(open(fa)) if os.path.exists(fa) else []):
        x, y = int((qx - mn[0]) / P), int((qy - mn[1]) / P)
        if not (0 <= x < W and 0 <= y < H) or m[y, x, 1] > 127: continue
        g = alt[min(y // 2, H // 2 - 1), min(x // 2, W // 2 - 1)]; r = (di / 2 + 1.3) / P; dm.ellipse([x - r, y - r, x + r, y + r], fill=255)
        if g > -900: arbres.append(('platane' if h > 13 else 'tilleul' if R.random() < .6 else 'erable', (qx, qy, g - .08), R.uniform(0, 6.28), (di, di, h), int(R.integers(0, 2))))
    X0, Y0, X1, Y1 = cb.ZONE_PHOTO; fz = os.path.join(os.path.dirname(fic), 'sol_place.npy')
    if os.path.exists(fz):  # autour de Bellecour : sol en relief, et rien dans les rampes ni les escaliers
        import creer_relief_sol as rs
        ZR = np.load(fz); ex = Image.new('L', (6000, 5000)); de = ImageDraw.Draw(ex); zr = lambda q: float(ZR[min(ZR.shape[0] - 1, int((Y1 - q[1]) * 5)), min(ZR.shape[1] - 1, int((q[0] - X0) * 5))]); neuf = []
        for t in [r['trou'] for r in rs.RAMPES] + rs.PARVIS + [rs.PATIO] + list(rs.ROUTES.values()): de.polygon([tuple(p) for p in t], fill=1)
        for a in rs.ESCALIERS: de.line([a[0], a[1]], fill=1, width=int(a[2] * 10 + 8))
        for a in arbres:
            q = a[1]
            if not (X0 < q[0] < X1 and Y0 < q[1] < Y1): neuf.append(a); continue
            if not ex.getpixel((int((q[0] - X0) * 10), int((Y1 - q[1]) * 10))): neuf.append((a[0], (q[0], q[1], zr(q) - .16), *a[2:]))
        print(len(arbres) - len(neuf), 'arbres écartés des rampes et des rues'); arbres = neuf
    import importlib
    for q_ in [k for k in cb.QUARTIERS if k != 'bellecour']:  # autres quartiers refaits : posés sur le nouveau sol, hors chaussée et bassins
        fz_ = cb.dq(os.path.dirname(fic), q_) + '/sol_place.npy'
        if not os.path.exists(fz_): continue
        pq = importlib.import_module('plan_' + q_); a0, b0, a1, b1 = cb.QUARTIERS[q_]['photo']; Z_, S_ = np.load(fz_), np.load(cb.dq(os.path.dirname(fic), q_) + '/sd_place.npy'); neuf = []; im_ = Image.new('L', (int((a1 - a0) * 5), int((b1 - b0) * 5))); [ImageDraw.Draw(im_).polygon([(x / 2, y / 2) for x, y in t], fill=1) for t in pq.BASSINS]; ba_ = np.asarray(im_)
        for a in arbres:
            q = a[1]
            if not (a0 < q[0] < a1 and b0 < q[1] < b1): neuf.append(a); continue
            k, l = min(Z_.shape[0] - 1, int((b1 - q[1]) * 5)), min(Z_.shape[1] - 1, int((q[0] - a0) * 5)); d_ = float(S_[k, l])
            if ba_[k, l] or d_ > 1.6: continue
            if d_ > -.6: gy_, gx_ = [float(v) for v in (S_[min(k + 3, Z_.shape[0] - 1), l] - S_[max(k - 3, 0), l], S_[k, min(l + 3, Z_.shape[1] - 1)] - S_[k, max(l - 3, 0)])]; n_ = math.hypot(gx_, gy_) + 1e-6; q = (q[0] - gx_ / n_ * (d_ + .8), q[1] + gy_ / n_ * (d_ + .8), q[2])
            neuf.append((a[0], (q[0], q[1], float(Z_[k, l]) - .16), *a[2:]))
        print(q_, ':', len(arbres) - len(neuf), 'arbres écartés'); arbres = neuf
    RH = np.random.default_rng(8)
    for a_, b_, la in HAIES:
        a_, b_ = [np.array([X0 + p_[0] / 10, Y1 - p_[1] / 10]) for p_ in (a_, b_)]; lo = np.linalg.norm(b_ - a_); u = (b_ - a_) / max(lo, .1); v = np.array([-u[1], u[0]]); rg = max(1, round(la / 1.25))
        for s_ in np.arange(.4, max(.5, lo), .95):
            for r_ in range(rg): q = a_ + u * (s_ + RH.uniform(-.12, .12)) + v * ((r_ + .5) / rg - .5) * la * .8; x, y = ((q - mn) / P / 2).astype(int); arbres.append(('buisson', (q[0], q[1], (zr(q) if os.path.exists(fz) else float(alt[y, x])) - .16), RH.uniform(0, 6.28), (1.65, 1.65, RH.uniform(.95, 1.15)), int(RH.integers(0, 2))))
    print(len(arbres), 'arbres placés', {t: sum(a[0] == t for a in arbres) for t in TYPES})
    mat = os.path.join(os.path.dirname(fic), 'matieres')
    for n_, l_, g_ in (('feuilles', 'LeafSet024', 4), ('feuilles2', 'LeafSet025', 7)): open(f'{sortie}/{n_}.png', 'wb').write(texture_feuilles(l_, mat, g_))
    e_ = np.asarray(Image.open(mat + '/japanese_sycamore_Diffuse.jpg').convert('RGB').resize((512, 1024), Image.LANCZOS)).astype(np.float32); Image.fromarray(np.clip(e_ / e_.mean() * 178, 0, 255).astype(np.uint8)).save(sortie + '/ecorce.jpg', quality=86)
    os.makedirs(sortie + '/arbres', exist_ok=True); anciens = {n for n in os.listdir(sortie + '/arbres') if n.endswith('.glb')}
    LARGE = ('platane', 'erable'); fins = {(t, v): modele(t, 860, .158, 10 * i + v, 9) for i, t in enumerate(TYPES) for v in (0, 1)}; gros = {t: modele(t, 120, .40, 10 * i, 3) for i, t in enumerate(TYPES)}
    LOIN = 3 * CASE; groupes = {}  # version allégée, par grands carrés : ce qui est hors champ n'est pas dessiné
    for a in arbres: groupes.setdefault((int(a[1][0] // LOIN), int(a[1][1] // LOIN)), []).append(a)
    for (i, j), L in groupes.items(): glb_instances(f'{sortie}/arbres/loin_{i}_{j}.glb', [(gros[t], [a[1:4] for a in L if a[0] == t], t in LARGE) for t in TYPES if any(a[0] == t for a in L)], None)
    cases = {}
    for a in arbres: cases.setdefault((int(a[1][0] // CASE), int(a[1][1] // CASE)), []).append(a)
    for (i, j), L in cases.items(): glb_instances(f'{sortie}/arbres/{i}_{j}.glb', [(fins[k], [a[1:4] for a in L if (a[0], a[4]) == k], k[0] in LARGE) for k in fins if any((a[0], a[4]) == k for a in L)], None)
    [os.remove(sortie + '/arbres/' + n) for n in anciens - {f'{i}_{j}.glb' for i, j in cases} - {f'loin_{i}_{j}.glb' for i, j in groupes}]; print('triangles : près', {k[0]: len(fins[k][0][4]) // 3 + len(fins[k][1][4]) // 3 for k in fins if k[1] == 0}, 'loin', {t: len(g[0][4]) // 3 + len(g[1][4]) // 3 for t, g in gros.items()})
    json.dump({'taille': CASE, 'cases': [[i, j] for i, j in cases], 'loin': {'taille': LOIN, 'cases': [[i, j] for i, j in groupes]}}, open(sortie + '/arbres.json', 'w')); print(len(cases), 'cases')
    # Masque : rouge 255 = immeuble, 140 = arbre ; bleu = altitude réelle du sol
    mt = np.asarray(mt); m[..., 0] = np.where(m[..., 0] > 127, 255, np.where(mt > 0, 140, 0)); g = np.kron(alt, np.ones((2, 2)))[:H, :W]; g = np.pad(g, ((0, H - g.shape[0]), (0, W - g.shape[1])), 'edge')
    m[..., 2] = np.where(g > -900, np.clip((g + 20) * 4, 0, 255), m[..., 2]).astype(np.uint8); Image.fromarray(m).save(sortie + '/masque_arbres.png', optimize=True)
if __name__ == '__main__': main(*sys.argv[1:4])
