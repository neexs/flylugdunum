"""Crée les arbres 3D (inventaire de la Métropole) et le sol de secours (modèle de terrain 2018).
Usage : python creer_arbres.py ARCHIVE.zip arbres.json DOSSIER   (après convertir_batiments.py)
Sorties : arbres_loin.glb, arbres/<case>.glb, sol.glb, arbres.json (cases), masque.png complété."""
import sys, os, io, json, math, struct, zipfile, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convertir_batiments as cb
CASE = 130.0
# hauteur du fût, étagement et forme du houppier, couleur du feuillage, couleur du tronc
TYPES = {
    'platane': dict(fut=.27, boules=9, forme=(1, .62), feuille=(.112, .142, .056), tronc=(.56, .53, .43)),
    'tilleul': dict(fut=.22, boules=7, forme=(.92, .74), feuille=(.078, .118, .042), tronc=(.27, .23, .19)),
    'erable': dict(fut=.25, boules=6, forme=(.96, .66), feuille=(.095, .128, .046), tronc=(.33, .29, .24)),
    'sombre': dict(fut=.24, boules=7, forme=(1, .66), feuille=(.062, .094, .040), tronc=(.29, .26, .23)),
    'pourpre': dict(fut=.24, boules=5, forme=(.94, .68), feuille=(.085, .040, .040), tronc=(.24, .18, .16)),
    'conifere': dict(fut=.08, boules=8, forme=(1, 1), feuille=(.036, .066, .038), tronc=(.27, .20, .15)),
}
GENRES = {'Platanus': 'platane', 'Tilia': 'tilleul', 'Acer': 'erable', 'Fraxinus': 'erable', 'Quercus': 'sombre', 'Celtis': 'sombre', 'Prunus': 'pourpre',
          'Pinus': 'conifere', 'Cedrus': 'conifere', 'Picea': 'conifere', 'Abies': 'conifere', 'Cupressus': 'conifere', 'Taxus': 'conifere', 'Sequoia': 'conifere'}

def texture_feuilles():
    """Quatre rameaux feuillus dessinés, avec transparence."""
    R = np.random.default_rng(4); N = 1024; s = 2; im = Image.new('RGBA', (N * s, N * s), (120, 130, 110, 0)); d = ImageDraw.Draw(im)
    for qx in range(2):
        for qy in range(2):
            c = np.array([(qx + .5) * N * s / 2, (qy + .5) * N * s / 2]); ray = N * s / 4 * .93
            for _ in range(9):
                a = R.uniform(0, 6.28); d.line([tuple(c), tuple(c + ray * .8 * np.array([math.cos(a), math.sin(a)]))], fill=(105, 90, 72, 255), width=5)
            for k in range(170):
                a = R.uniform(0, 6.283); r = ray * math.sqrt(R.uniform(0, 1)) * .88; p = c + r * np.array([math.cos(a), math.sin(a)]); t = a + R.normal(0, .9); l = R.uniform(38, 66)
                g = int(150 + 95 * (k / 170) + R.normal(0, 14)); ax = np.array([math.cos(t), math.sin(t)]); tr = np.array([-ax[1], ax[0]])
                pts = [p + ax * l * u + tr * l * w for u, w in ((-.5, 0), (-.3, .26), (-.02, .36), (.12, .24), (.5, 0), (.12, -.24), (-.02, -.36), (-.3, -.26))]
                g = max(70, min(255, g)); d.polygon([tuple(q) for q in pts], fill=(g, g, int(g * .93), 255)); d.line([tuple(p - ax * l * .45), tuple(p + ax * l * .42)], fill=(int(g * .82),) * 3 + (255,), width=3)
    im = im.resize((N, N), Image.LANCZOS); a = np.asarray(im).copy(); v = a[..., 3] < 8; a[v, :3] = (150, 152, 140); b = io.BytesIO(); Image.fromarray(a).save(b, 'PNG', optimize=True); return b.getvalue()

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
    """Arbre de hauteur 1 et de houppier de diamètre 1. Renvoie (feuillage, bois) : pos, normales, couleurs, uv, indices."""
    T = TYPES[nom]; R = np.random.default_rng(graine); fut = T['fut']; con = nom == 'conifere'; F = [[], [], [], [], []]; B = [[], [], [], [], []]
    if con: boules = [(np.array([0, 0, fut + (1 - fut) * (i + .4) / T['boules']]), .46 * (1 - (i + .1) / T['boules']) + .04) for i in range(T['boules'])]
    else:
        boules = [(np.array([0, 0, fut + (1 - fut) * .60]), .30)]
        for i in range(T['boules'] - 1):
            a = 2.4 * i + R.uniform(-.3, .3); e = R.uniform(.10, .30); z = fut + (1 - fut) * R.uniform(.26, .80); boules.append((np.array([e * math.cos(a) * T['forme'][0], e * math.sin(a) * T['forme'][0], z]), R.uniform(.17, .235)))
    cen = np.array([0, 0, fut + (1 - fut) * .45]); rz = (1 - fut) * T['forme'][1] / .62 * .5
    poids = np.array([b[1] ** 2 for b in boules]); poids /= poids.sum(); n = 0
    for k in range(cartes):
        c, r = boules[R.choice(len(boules), p=poids)]; d = R.normal(0, 1, 3); d /= np.linalg.norm(d)
        if d[2] < -.55: d[2] *= -.6
        rr = r * (R.uniform(.78, 1.0) if R.random() < .74 else R.uniform(.25, .8)); p = c + d * rr * np.array([1, 1, (.42 if con else .74)])
        h = np.hypot(p[0], p[1])
        if h > .49: p[:2] *= .49 / h
        p[2] = min(p[2], .985); ax = np.cross(d + R.normal(0, .55, 3), R.normal(0, 1, 3)); ax /= np.linalg.norm(ax); bx = np.cross(d + R.normal(0, .45, 3), ax); bx /= np.linalg.norm(bx)
        t = taille * R.uniform(.75, 1.2); q = R.integers(0, 2, 2) * .5
        e = (p - cen) / np.array([.5, .5, max(rz, .2)]); no = e / (np.linalg.norm(e) + 1e-6) * .72 + d * .5; no[2] += .22; no /= np.linalg.norm(no)
        ao = np.clip(.40 + .52 * np.linalg.norm(e) + .16 * e[2], .30, 1.08) * R.uniform(.86, 1.12)
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            F[0].append(p + (ax * u + bx * v * np.array([1, 1, .75])) * t / 2); F[1].append(no); F[2].append(np.array(T['feuille']) * ao); F[3].append((q[0] + .25 + u * .245, q[1] + .25 + v * .245))
        F[4] += [n, n + 1, n + 2, n, n + 2, n + 3]; n += 4
    def tige(a, b, r1, r2):
        d = b - a; d = d / np.linalg.norm(d); x = np.cross(d, [0, 1, .01]); x /= np.linalg.norm(x); y = np.cross(d, x); m = len(B[0])
        for i in range(cotes + 1):
            w = 2 * math.pi * i / cotes; o = x * math.cos(w) + y * math.sin(w)
            for p, r, s in ((a, r1, .72), (b, r2, .9)): B[0].append(p + o * r); B[1].append(o); B[2].append(np.array(T['tronc']) ** 2.2 * s * 1.25); B[3].append((i / cotes, p[2]))
        for i in range(cotes): j = m + 2 * i; B[4].extend([j, j + 2, j + 1, j + 1, j + 2, j + 3])
    top = np.array([R.uniform(-.012, .012), R.uniform(-.012, .012), fut * 1.05]); tige(np.zeros(3), top, .036, .026)
    if con: tige(top, np.array([0, 0, .93]), .024, .004)
    else:
        for c, r in boules[:7 if cotes > 4 else 4]: m = top + (c - top) * .5 + np.array([0, 0, -.02]); tige(top, m, .019, .013); tige(m, c, .013, .005)
    return [[np.array(x, np.uint32 if i == 4 else np.float32) for i, x in enumerate(g)] for g in (F, B)]

def glb_instances(chemin, groupes, png):
    J = {'asset': {'version': '2.0'}, 'extensionsUsed': ['EXT_mesh_gpu_instancing'], 'extensionsRequired': ['EXT_mesh_gpu_instancing'], 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [],
         'images': [{'uri': '../feuilles.png' if '/arbres/' in chemin.replace('\\', '/') else 'feuilles.png'}], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'textures': [{'source': 0, 'sampler': 0}],
         'materials': [{'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0}, 'alphaMode': 'MASK', 'alphaCutoff': .36, 'doubleSided': True}, {'pbrMetallicRoughness': {'metallicFactor': 0}}]}
    B = io.BytesIO()
    def acc(a, ty, ct, cible=None, mm=False):
        while B.tell() % 4: B.write(b'\0')
        v = {'buffer': 0, 'byteOffset': B.tell(), 'byteLength': a.nbytes}; B.write(a.tobytes())
        if cible: v['target'] = cible
        J['bufferViews'].append(v); d = {'bufferView': len(J['bufferViews']) - 1, 'componentType': ct, 'count': len(a), 'type': ty}
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    for mod, inst in groupes:
        pr = []
        for k, g in enumerate(mod):
            if g is None: continue
            pr.append({'attributes': {'POSITION': acc(g[0], 'VEC3', 5126, 34962, True), 'NORMAL': acc(g[1], 'VEC3', 5126, 34962), 'COLOR_0': acc(g[2], 'VEC3', 5126, 34962), 'TEXCOORD_0': acc(g[3], 'VEC2', 5126, 34962)}, 'indices': acc(g[4], 'SCALAR', 5125, 34963), 'material': k})
        J['meshes'].append({'primitives': pr}); t = np.array([i[0] for i in inst], np.float32); r = np.array([(0, 0, math.sin(i[1] / 2), math.cos(i[1] / 2)) for i in inst], np.float32); s = np.array([i[2] for i in inst], np.float32)
        J['nodes'].append({'mesh': len(J['meshes']) - 1, 'extensions': {'EXT_mesh_gpu_instancing': {'attributes': {'TRANSLATION': acc(t, 'VEC3', 5126, None, True), 'ROTATION': acc(r, 'VEC4', 5126), 'SCALE': acc(s, 'VEC3', 5126)}}}}); J['scenes'][0]['nodes'].append(len(J['nodes']) - 1)
    if all(g[0] is None for g, _ in groupes): [J.pop(k) for k in ('images', 'samplers', 'textures')]; J['materials'] = [{'pbrMetallicRoughness': {'metallicFactor': 0}}] * 2
    b = B.getvalue(); b += b'\0' * (-len(b) % 4); J['buffers'] = [{'byteLength': len(b)}]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4)
    open(chemin, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(b), b'BIN\0') + b)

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
    print(len(arbres), 'arbres placés', {t: sum(a[0] == t for a in arbres) for t in TYPES})
    open(sortie + '/feuilles.png', 'wb').write(texture_feuilles()); os.makedirs(sortie + '/arbres', exist_ok=True); [os.remove(sortie + '/arbres/' + n) for n in os.listdir(sortie + '/arbres') if n.endswith('.glb')]
    fins = {(t, v): modele(t, 640, .150, 10 * i + v, 7) for i, t in enumerate(TYPES) for v in (0, 1)}; gros = {t: modele(t, 120, .37, 10 * i, 4) for i, t in enumerate(TYPES)}
    glb_instances(sortie + '/arbres_loin.glb', [(gros[t], [a[1:4] for a in arbres if a[0] == t]) for t in TYPES if any(a[0] == t for a in arbres)], None)
    cases = {}
    for a in arbres: cases.setdefault((int(a[1][0] // CASE), int(a[1][1] // CASE)), []).append(a)
    for (i, j), L in cases.items(): glb_instances(f'{sortie}/arbres/{i}_{j}.glb', [(fins[k], [a[1:4] for a in L if (a[0], a[4]) == k]) for k in fins if any((a[0], a[4]) == k for a in L)], None)
    json.dump({'taille': CASE, 'cases': [[i, j] for i, j in cases]}, open(sortie + '/arbres.json', 'w')); print(len(cases), 'cases')
    # Masque : rouge 255 = immeuble, 140 = arbre ; bleu = altitude réelle du sol
    mt = np.asarray(mt); m[..., 0] = np.where(m[..., 0] > 127, 255, np.where(mt > 0, 140, 0)); g = np.kron(alt, np.ones((2, 2)))[:H, :W]; g = np.pad(g, ((0, H - g.shape[0]), (0, W - g.shape[1])), 'edge')
    m[..., 2] = np.where(g > -900, np.clip((g + 20) * 4, 0, 255), m[..., 2]).astype(np.uint8); Image.fromarray(m).save(sortie + '/masque_arbres.png', optimize=True)
if __name__ == '__main__': main(*sys.argv[1:4])
