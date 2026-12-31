"""Convertit une maquette CityGML 2018 de la Métropole de Lyon en modèles pour le jeu.
Usage : python convertir_batiments.py ARCHIVE.zip DOSSIER_SORTIE
Sorties : murs_1.glb, murs_2.glb, toits.glb, monuments.glb, masque_batiments.png (emprises à retirer du photomaillage), infos.json
Repère de sortie : est, nord, haut en mètres, centré comme dans realisme.js."""
import sys, os, pickle, io, json, math, struct, zipfile, hashlib, xml.etree.ElementTree as ET
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapbox_earcut as earcut
Image.MAX_IMAGE_PIXELS = None

ORIG = (4.835, 45.762, 215.0); GEOIDE = 49.72
PX_TOIT = 0.12; ATLAS = 4096; PAS_MASQUE = 0.5
MONUMENTS = ['03_', '04_ANC', '06_', '10_', '13_', '27_', '30_', '42_', '57_', '280_', '01_STATUE']
GML = '{http://www.opengis.net/gml}'

# ---------- Lambert CC46 (EPSG:3946) vers repère local ----------
A = 6378137.0; F = 1 / 298.257222101; E2 = F * (2 - F); E = math.sqrt(E2)
def _m(p): return math.cos(p) / math.sqrt(1 - E2 * math.sin(p) ** 2)
def _t(p): return math.tan(math.pi / 4 - p / 2) / ((1 - E * math.sin(p)) / (1 + E * math.sin(p))) ** (E / 2)
P1, P2, P0 = (math.radians(x) for x in (45.25, 46.75, 46.0))
N = (math.log(_m(P1)) - math.log(_m(P2))) / (math.log(_t(P1)) - math.log(_t(P2)))
G = _m(P1) / (N * _t(P1) ** N); R0 = A * G * _t(P0) ** N
def ecef(lon, lat, h):
    n = A / np.sqrt(1 - E2 * np.sin(lat) ** 2)
    return np.stack([(n + h) * np.cos(lat) * np.cos(lon), (n + h) * np.cos(lat) * np.sin(lon), (n * (1 - E2) + h) * np.sin(lat)], -1)
_l, _p = math.radians(ORIG[0]), math.radians(ORIG[1]); O = ecef(_l, _p, ORIG[2])
ROT = np.array([[-math.sin(_l), math.cos(_l), 0], [-math.sin(_p) * math.cos(_l), -math.sin(_p) * math.sin(_l), math.cos(_p)], [math.cos(_p) * math.cos(_l), math.cos(_p) * math.sin(_l), math.sin(_p)]])
def local(xyz):
    x = xyz[:, 0] - 1700000; y = R0 - (xyz[:, 1] - 5200000)
    t = (np.hypot(x, y) / (A * G)) ** (1 / N); lon = np.arctan2(x, y) / N + math.radians(3)
    p = math.pi / 2 - 2 * np.arctan(t)
    for _ in range(6): p = math.pi / 2 - 2 * np.arctan(t * ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2))
    return (ecef(lon, p, xyz[:, 2] + GEOIDE) - O) @ ROT.T

# ---------- Lecture ----------
def nom(e): return e.tag.rsplit('}', 1)[-1]
def polygones(e, uv):
    for p in e.iter(GML + 'Polygon'):
        r = []
        for ring in p.iter(GML + 'LinearRing'):
            pl = ring.find(GML + 'posList')
            v = np.array((pl.text if pl is not None else ' '.join(q.text for q in ring.findall(GML + 'pos'))).split(), float).reshape(-1, 3)
            t = uv.get(ring.get(GML + 'id')); keep = [i for i in range(len(v) - 1) if i == 0 or np.abs(v[i] - v[i - 1]).sum() > 1e-3]
            if len(keep) < 3: continue
            r.append((local(v[keep]), None if t is None or len(t[1]) < len(v) - 1 else t[1][keep], None if t is None else t[0]))
        if r: yield r
def lire_uv(racine):
    uv = {}
    for t in racine.iter():
        if nom(t) != 'ParameterizedTexture': continue
        img = next((x.text for x in t.iter() if nom(x) == 'imageURI'), None)
        for c in t.iter():
            if nom(c) == 'textureCoordinates' and c.text: uv[c.get('ring', '').lstrip('#')] = (img, np.array(c.text.split(), float).reshape(-1, 2))
    return uv
def newell(v):
    w = np.roll(v, -1, 0); n = np.array([((v[:, 1] - w[:, 1]) * (v[:, 2] + w[:, 2])).sum(), ((v[:, 2] - w[:, 2]) * (v[:, 0] + w[:, 0])).sum(), ((v[:, 0] - w[:, 0]) * (v[:, 1] + w[:, 1])).sum()])
    l = np.linalg.norm(n); return n / l if l > 1e-6 else None
def axes(n):
    if math.hypot(n[0], n[1]) < 0.02: return np.array([1., 0, 0]), np.array([0, 1., 0])
    t = np.array([-n[1], n[0], 0]); t /= np.linalg.norm(t); return t, np.cross(n, t)
def trianguler(rings, n):
    t, s = axes(n); v = np.concatenate([r[0] for r in rings]); q = np.stack([v @ t, v @ s], 1); q = q - q.min(0)
    return v, earcut.triangulate_float64(q, np.cumsum([len(r[0]) for r in rings]).astype(np.uint32)).reshape(-1, 3)

# ---------- Images (en parallèle) ----------
def nettoyer(a):
    """Efface ce qui dépasse du toit sur la photo (cheminées couchées, ombres, lucarnes) en prolongeant la couverture voisine."""
    if min(a.shape[:2]) < 6: return a
    f = a.astype(np.float32); l = f.mean(2); teinte = f[..., 0] - f[..., 2]
    m = np.median(f.reshape(-1, 3), 0); tuile = m[0] - m[2] > 25
    ecart = np.abs(l - m.mean()) / (30 if tuile else 48) + np.abs(teinte - (m[0] - m[2])) / (34 if tuile else 60)
    mal = np.asarray(Image.fromarray(((ecart > 1) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(5))) > 0
    if not mal.any() or mal.mean() > 0.97: return a
    bon = (~mal).astype(np.float32); r = 14
    def flou(x):
        for ax in (0, 1, 0, 1):
            n = x.shape[ax]; c = np.concatenate([np.zeros_like(np.take(x, [0], ax)), np.cumsum(x, ax, dtype=np.float64)], ax); i = np.arange(n)
            x = (np.take(c, np.minimum(i + r + 1, n), ax) - np.take(c, np.maximum(i - r, 0), ax)) / (2 * r + 1)
        return x
    w = flou(bon); fond = np.stack([(flou(f[..., k] * bon) + m[k] * 0.02) / (w + 0.02) for k in range(3)], -1)
    grain = np.random.default_rng(a.shape[0] * 7 + a.shape[1]).normal(0, 6, a.shape[:2])[..., None]
    d = np.asarray(Image.fromarray((mal * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
    return np.clip(f * (1 - d) + (fond + grain) * d, 0, 255).astype(np.uint8)
Z = None
def _init(p):
    global Z; Z = zipfile.ZipFile(p)
def _image(job):
    """Couleur réelle de chaque mur, et photo de chaque pan de toit remise à plat."""
    fic, murs, toits = job
    try: im = Image.open(io.BytesIO(Z.read(fic))).convert('RGB')
    except Exception: return {}, {}
    w, h = im.size; petit = np.asarray(im.reduce(4)) / 255.; cm, ct = {}, {}
    rng = np.random.default_rng(1)
    for cle, tri in murs:
        k = rng.integers(0, len(tri), 160); b = rng.dirichlet((1, 1, 1), 160); p = (tri[k] * b[..., None]).sum(1)
        x = np.clip((p[:, 0] * petit.shape[1]).astype(int), 0, petit.shape[1] - 1); y = np.clip(((1 - p[:, 1]) * petit.shape[0]).astype(int), 0, petit.shape[0] - 1)
        c = petit[y, x]; l = c.mean(1); c = c[(l > 0.16) & (c[:, 0] - c[:, 2] < 0.24)]
        if len(c) > 20: l = c.mean(1); cm[cle] = np.median(c[l >= np.percentile(l, 55)], 0)
    for cle, ab, uv in toits:
        mn = ab.min(0); W, H = np.maximum(3, np.ceil((ab.max(0) - mn) / PX_TOIT)).astype(int)
        if W > ATLAS - 8 or H > ATLAS - 8: continue
        px = np.stack([uv[:, 0] * w, (1 - uv[:, 1]) * h], 1)
        S = np.stack([(ab[:, 0] - mn[0]) / PX_TOIT, H - (ab[:, 1] - mn[1]) / PX_TOIT, np.ones(len(ab))], 1)
        M, *_ = np.linalg.lstsq(S, px, rcond=None)
        ech = math.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0])); src = im
        if ech > 1.6: f = int(round(ech)); src = im.reduce(f); M = M / f
        a = np.asarray(src.transform((int(W), int(H)), Image.AFFINE, (M[0, 0], M[1, 0], M[2, 0], M[0, 1], M[1, 1], M[2, 1]), Image.BILINEAR)).copy()
        for _ in range(4): # comble les bords noirs hors photo
            noir = a.max(2) < 9
            if not noir.any(): break
            som = np.zeros(a.shape, np.float32); nb = np.zeros(noir.shape, np.float32); ok = (~noir).astype(np.float32)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                nb += np.roll(ok, (dy, dx), (0, 1)); som += np.roll(a * ok[..., None], (dy, dx), (0, 1))
            g = noir & (nb > 0); a[g] = (som[g] / nb[g][:, None]).astype(np.uint8)
        ct[cle] = nettoyer(a)
    return cm, ct

# ---------- Écriture ----------
class Lot:
    def __init__(s): s.v = []; s.i = []; s.n = 0
    def ajouter(s, pos, tri, nrm, coul, fac, info, uv=None):
        k = len(pos); full = lambda a, d: np.broadcast_to(np.asarray(a, np.float32), (k, d))
        s.v.append(np.concatenate([full(pos, 3), full(nrm, 3), full(coul, 3), full(fac, 4), full(info, 4), full(uv if uv is not None else (0, 0), 2)], 1)); s.i.append(np.asarray(tri, np.uint32).reshape(-1) + s.n); s.n += k
def glb(chemin, lots):
    J = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': []}], 'accessors': [], 'bufferViews': [], 'materials': [], 'textures': [], 'images': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}]}
    B = io.BytesIO()
    def vue(d, cible=None):
        while B.tell() % 4: B.write(b'\0')
        v = {'buffer': 0, 'byteOffset': B.tell(), 'byteLength': len(d)}
        if cible: v['target'] = cible
        B.write(d); J['bufferViews'].append(v); return len(J['bufferViews']) - 1
    def acc(a, typ, ct, cible, mm=False):
        d = {'bufferView': vue(a.tobytes(), cible), 'componentType': ct, 'count': len(a), 'type': typ}
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    for lot, jpg in lots:
        if not lot.n: continue
        v = np.concatenate(lot.v).astype(np.float32); at = {}
        for nm, a, b, ty in (('POSITION', 0, 3, 'VEC3'), ('NORMAL', 3, 6, 'VEC3'), ('COLOR_0', 6, 9, 'VEC3'), ('_FACADE', 9, 13, 'VEC4'), ('_INFO', 13, 17, 'VEC4')) + ((('TEXCOORD_0', 17, 19, 'VEC2'),) if jpg else ()):
            at[nm] = acc(np.ascontiguousarray(v[:, a:b]), ty, 5126, 34962, nm == 'POSITION')
        mat = {'pbrMetallicRoughness': {'metallicFactor': 0}, 'doubleSided': True}
        if jpg:
            J['images'].append({'bufferView': vue(jpg), 'mimeType': 'image/jpeg'}); J['textures'].append({'source': len(J['images']) - 1, 'sampler': 0})
            mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(J['textures']) - 1}
        J['materials'].append(mat)
        J['meshes'][0]['primitives'].append({'attributes': at, 'indices': acc(np.concatenate(lot.i), 'SCALAR', 5125, 34963), 'material': len(J['materials']) - 1})
    if not J['images']: [J.pop(k) for k in ('images', 'textures', 'samplers')]
    b = B.getvalue(); b += b'\0' * (-len(b) % 4); J['buffers'] = [{'byteLength': len(b)}]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4)
    open(chemin, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(b), b'BIN\0') + b)
    print(chemin, round((len(b) + len(j)) / 1e6, 1), 'Mo', sum(l.n for l, _ in lots), 'sommets', sum(sum(map(len, l.i)) for l, _ in lots) // 3, 'triangles')
def jpeg(a, q=86):
    o = io.BytesIO(); Image.fromarray(a).save(o, 'JPEG', quality=q, subsampling=0); return o.getvalue()
def hasard(s, k=0): return int(hashlib.md5(f'{s}{k}'.encode()).hexdigest()[:6], 16) / 0xffffff
PALETTE = [(.80, .70, .55), (.83, .76, .64), (.78, .62, .50), (.74, .66, .56), (.80, .60, .44), (.76, .73, .67)]
def lin(c): return np.power(np.clip(c, 0, 1), 2.2)

# Quartiers refaits d'après de vraies photos, en mètres autour de (4.835, 45.762) : ouest, sud, est, nord.
# Les scripts travaillent sur celui de la variable d'environnement QUARTIER (bellecour par défaut).
QUARTIERS = {'bellecour': dict(photo=(-495, -680, 40, -245), facades=(-495, -680, 125, -190)),
             'republique': dict(photo=(-45, -245, 150, 400), facades=(5, -190, 125, 400))}
Q = os.environ.get('QUARTIER', 'bellecour'); ZONE_PHOTO, ZONE_FACADES = QUARTIERS[Q]['photo'], QUARTIERS[Q]['facades']
def dq(don, q=None):
    """Dossier des données propres au quartier."""
    d = don if (q or Q) == 'bellecour' else f'{don}/{q or Q}'; os.makedirs(d, exist_ok=True); return d
def nq(nom, q=None):
    """Nom d'un fichier du jeu pour le quartier : places.glb -> places_republique.glb."""
    b, e = nom.rsplit('.', 1); return nom if (q or Q) == 'bellecour' else f'{b}_{q or Q}.{e}'
def main(arch, sortie):
    z = zipfile.ZipFile(arch); noms = z.namelist()
    fb = next(n for n in noms if n.endswith('.gml') and '_BATI_2018' in n); base = fb.rsplit('/', 1)[0] + '/'
    rac = ET.fromstring(z.read(fb)); uv = lire_uv(rac); bats = []
    for b in rac.iter():
        if nom(b) != 'Building': continue
        att = {a.get('name'): (a[0].text or '') for a in b if nom(a) == 'stringAttribute' and len(a)}
        d = {'id': b.get(GML + 'id'), 'att': att, 'murs': [], 'toits': [], 'sols': []}
        for s in b.iter():
            k = {'WallSurface': 'murs', 'RoofSurface': 'toits', 'GroundSurface': 'sols'}.get(nom(s))
            if k: d[k] += list(polygones(s, uv))
        if d['sols'] and d['murs']: bats.append(d)
    print(len(bats), 'immeubles lus')
    # Monuments
    mon = []
    for f in noms:
        court = f.rsplit('/', 1)[-1]
        if f.endswith('.gml') and 'REMARQUABLE/' in f and 'PONT' not in f and any(court.startswith(m) for m in MONUMENTS):
            r = ET.fromstring(z.read(f)); mon.append((f, list(polygones(r, lire_uv(r)))))
    # Emprises : quel immeuble occupe chaque demi-mètre ?
    tous = np.concatenate([r[0] for b in bats for p in b['sols'] for r in p] + [r[0] for _, ps in mon for p in ps for r in p])
    mn = np.floor(tous.min(0)[:2]) - 4; W, H = (np.ceil((tous.max(0)[:2] - mn) / PAS_MASQUE).astype(int) + 8)
    occ = Image.new('I', (int(W), int(H))); dr = ImageDraw.Draw(occ); px = lambda v: [tuple(q) for q in (v[:, :2] - mn) / PAS_MASQUE]
    alt = Image.new('F', occ.size, 0.); da = ImageDraw.Draw(alt)
    for i, b in enumerate(bats):
        b['z0'] = float(min(r[0][:, 2].min() for p in b['sols'] for r in p))
        for p in b['sols']:
            dr.polygon(px(p[0][0]), fill=i + 1); da.polygon(px(p[0][0]), fill=b['z0'])
            for t in p[1:]: dr.polygon(px(t[0]), fill=0)
    avant = np.bincount(np.asarray(occ).ravel(), minlength=len(bats) + 1)
    for m, (f, ps) in enumerate(mon):
        z0 = min((r[0][:, 2].min() for p in ps for r in p), default=0); 
        for p in ps:
            if '01_STATUE' not in f: dr.polygon(px(p[0][0]), fill=100000 + m); da.polygon(px(p[0][0]), fill=float(z0))
    apres = np.bincount(np.asarray(occ).ravel().clip(0, len(bats) + 1), minlength=len(bats) + 2)
    double = {i for i in range(len(bats)) if avant[i + 1] and apres[i + 1] < 0.45 * avant[i + 1]}; print(len(double), 'immeubles déjà présents comme monuments, retirés')
    double |= {i for i, b in enumerate(bats) if b['id'] in ('69382AN1', '69382AN2', '69382_PUBLIC4', '69382PUBLIC10')}  # pavillons et kiosques de Bellecour : voir creer_pavillons.py
    occ = np.asarray(occ); alt = np.asarray(alt)
    def qui(p):
        x, y = ((p[:2] - mn) / PAS_MASQUE).astype(int); return occ[y, x] if 0 <= x < W and 0 <= y < H else 0
    # Murs : orientation, mitoyenneté, regroupement par façade
    jobs = {}
    for i, b in enumerate(bats):
        fac = {}; b['P'] = []
        for k, p in enumerate(b['murs']):
            v = p[0][0]; n = newell(v)
            if n is None or math.hypot(n[0], n[1]) < 0.5: continue
            n = np.array([n[0], n[1], 0]) / math.hypot(n[0], n[1]); t, _ = axes(n); u = v @ t
            um = (u.min() + u.max()) / 2; c = v.mean(0) + t * (um - v.mean(0) @ t)
            if qui(c + n * 0.7) == i + 1 and qui(c - n * 0.7) != i + 1: n = -n; t = -t; u = -u; um = -um
            ds = [c + t * s * (u.max() - u.min()) for s in (-.3, 0, .3)]
            mit = sum(qui(q + n * 0.9) not in (0, i + 1) for q in ds) >= 2; cour = qui(c + n * 0.9) == i + 1
            libre = next((s for s in (3, 5, 7, 9) if qui(c + n * s) != 0), 99)
            q = dict(k=k, n=n, t=t, u0=u.min(), u1=u.max(), zb=v[:, 2].min(), zt=v[:, 2].max(), mit=mit or cour, libre=libre, off=v[0] @ n)
            b['P'].append(q); fac.setdefault((round(math.atan2(n[1], n[0]) / 0.06), round(q['off'] / 0.3), q['mit']), []).append(q)
            if p[0][1] is not None:
                _, tri = trianguler([p[0]], newell(v)); 
                if len(tri): jobs.setdefault(p[0][2], ([], []))[0].append(((i, k), p[0][1][tri]))
        b['F'] = []
        for g in fac.values():
            g.sort(key=lambda q: q['u0']); cur = []
            for q in g:
                if cur and q['u0'] > max(x['u1'] for x in cur) + 0.4: b['F'].append(cur); cur = []
                cur.append(q)
            b['F'].append(cur)
        for k, p in enumerate(b['toits']):
            n = newell(p[0][0])
            if n is None: continue
            if n[2] < 0: n = -n
            t, s = axes(n)
            if p[0][1] is not None: jobs.setdefault(p[0][2], ([], []))[1].append(((i, k), np.stack([p[0][0] @ t, p[0][0] @ s], 1), p[0][1]))
    ens = set(noms); L = [(base + f, m, t) for f, (m, t) in jobs.items() if base + f in ens]; print(len(L), 'photos à traiter')
    coul, phot = {}, {}; cache = os.path.splitext(arch)[0] + '_photos.pickle'
    if os.path.exists(cache): coul, phot = pickle.load(open(cache, 'rb'))  # à effacer si le traitement des photos change
    else:
        with Pool(5, _init, (arch,)) as pool:
            for cm, ct in pool.imap_unordered(_image, L, 4): coul.update(cm); phot.update(ct)
        pickle.dump((coul, phot), open(cache, 'wb'), 4)
    print(len(coul), 'couleurs de murs,', len(phot), 'pans de toit')
    # Rangement des toits dans de grandes planches
    pl, x, y, hl, pos = [np.zeros((ATLAS, ATLAS, 3), np.uint8)], 2, 2, 0, {}
    for c, a in sorted(phot.items(), key=lambda e: -e[1].shape[0]):
        h, w = a.shape[:2]
        if x + w + 4 > ATLAS: x = 2; y += hl + 4; hl = 0
        if y + h + 4 > ATLAS: pl.append(np.zeros((ATLAS, ATLAS, 3), np.uint8)); x = y = 2; hl = 0
        pl[-1][y - 2:y + h + 2, x - 2:x + w + 2] = np.pad(a, ((2, 2), (2, 2), (0, 0)), 'edge'); pos[c] = (len(pl) - 1, x, y, w, h); x += w + 4; hl = max(hl, h)
    print(len(pl), 'planches de toits')
    murs = Lot(); toits = [Lot() for _ in pl]
    def boite(c, t, n, L_, l, z0, z1, col, info, dessus=None, devant=None):
        for face, (a, ea, bb, eb) in enumerate( ((n, l, t, L_), (-n, l, -t, L_), (t, L_, -n, l), (-t, L_, n, l))):
            m = c + a * ea / 2; q = np.array([m - bb * eb / 2, m + bb * eb / 2, m + bb * eb / 2, m - bb * eb / 2]); q[:2, 2] = z0; q[2:, 2] = z1
            murs.ajouter(q, [0, 1, 2, 0, 2, 3], a, col, [[0, 0, eb, z1 - z0], [eb, 0, eb, z1 - z0], [eb, z1 - z0, eb, z1 - z0], [0, z1 - z0, eb, z1 - z0]], devant if devant and face == 0 else info)
        q = np.array([c + t * L_ / 2 * a + n * l / 2 * d for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); q[:, 2] = z1
        murs.ajouter(q, [0, 1, 2, 0, 2, 3], (0, 0, 1), col if dessus is None else dessus, (0, 0, L_, l), info)
    def toit_en(b, p):
        """Altitude et normale du pan de toit de l'immeuble au point p."""
        r = None
        for k in b['toits']:
            v = k[0][0]
            if not (v[:, 0].min() <= p[0] <= v[:, 0].max() and v[:, 1].min() <= p[1] <= v[:, 1].max()): continue
            w = np.roll(v, -1, 0); c = (v[:, 1] > p[1]) != (w[:, 1] > p[1])
            with np.errstate(divide='ignore', invalid='ignore'): x = (w[:, 0] - v[:, 0]) * (p[1] - v[:, 1]) / (w[:, 1] - v[:, 1]) + v[:, 0]
            if (c & (p[0] < x)).sum() % 2 == 0: continue
            m = newell(v)
            if m is None or abs(m[2]) < .2: continue
            m = m if m[2] > 0 else -m; h = v[0][2] - ((p[0] - v[0][0]) * m[0] + (p[1] - v[0][1]) * m[1]) / m[2]
            if r is None or h > r[0]: r = (h, m)
        return r
    dossier = base  # « base » est réutilisé plus bas
    PH = []; pxm = lambda p: float(np.sqrt(np.mean([np.sum(((p[0][1][a] - p[0][1][a - 1]) * TI[p[0][2]]) ** 2) / max(1e-6, np.sum((p[0][0][a] - p[0][0][a - 1]) ** 2)) for a in range(len(p[0][0]))])))
    TI = {}
    def reel(b): c = np.mean([p[0][0][:, :2].mean(0) for p in b['sols']], 0); return next((q for q, v in QUARTIERS.items() if v['facades'][0] < c[0] < v['facades'][2] and v['facades'][1] < c[1] < v['facades'][3]), None)
    def taille_image(im):
        if im not in TI: TI[im] = np.array(Image.open(io.BytesIO(z.read(dossier + im))).size, float)
    fr = os.path.join(os.path.dirname(arch), '..', 'objets_rue.npz'); rue = np.load(fr)['rue'].copy() if os.path.exists(fr) else None; from scipy import ndimage as nd_
    if rue is not None:  # rues piétonnes : axes de la BD TOPO élargis, limités à l'espace libre
        im_ = Image.new('L', (rue.shape[1], rue.shape[0])); di_ = ImageDraw.Draw(im_)
        for f_ in json.load(open(os.path.join(os.path.dirname(arch), '..', 'routes.json'), encoding='utf8'))['features']:
            if f_['properties']['position_par_rapport_au_sol'] != '0' or f_['properties']['nature'] in ('Sentier', 'Escalier', 'Chemin'): continue
            q_ = np.radians(np.array(f_['geometry']['coordinates'], float)); q_ = ((ecef(q_[:, 0], q_[:, 1], ORIG[2]) - O) @ ROT.T)[:, :2]; di_.line([tuple(v_) for v_ in (q_ - mn) / .5], fill=1, width=56)
        h_, w_ = min(rue.shape[0], occ.shape[0]), min(rue.shape[1], occ.shape[1]); rue[:h_, :w_] |= (np.asarray(im_)[:h_, :w_] > 0) & (occ[:h_, :w_] == 0)
    def sur_rue(b, F):
        """La façade donne-t-elle sur une rue ou sur la place ? Sinon, la photo aérienne montre surtout le toit d'en face."""
        ok = tot = 0
        for q in F:
            v = b['murs'][q['k']][0][0]; m = v.mean(0) + q['t'] * ((q['u0'] + q['u1']) / 2 - v.mean(0) @ q['t'])
            for s in (-.35, 0, .35):
                for d in (3, 5):
                    c = m + q['t'] * s * (q['u1'] - q['u0']) + q['n'] * d; x, y = ((c[:2] - mn) / .5).astype(int); tot += 1
                    ok += (-405 < c[0] < -50 and -590 < c[1] < -335 and qui(c) == 0) or (rue is not None and 0 <= y < rue.shape[0] and 0 <= x < rue.shape[1] and bool(rue[y, x]))
        return ok > .6 * tot
    nf = nc = nb = nl = 0
    for i, b in enumerate(bats):
        if i in double: continue
        num = lambda k: (lambda x: float(x) if x and x not in ('-9999', '0') else 0)(b['att'].get(k, '').strip())
        date = max(num('APPDATMIN'), num('COMIDATMIN')); etages = num('NIVAPP') or num('NIVCOMIN'); gr = hasard(b['id'])
        vus = [coul[(i, q['k'])] for F in b['F'] for q in F if not q['mit'] and (i, q['k']) in coul]
        cb = np.median(vus, 0) if len(vus) else np.array(PALETTE[int(gr * 5.99)]); pal = np.array(PALETTE[int(hasard(b['id'], 1) * 5.99)])
        cb = cb / max(cb.max(), .05); cb = 0.55 * cb + 0.45 * pal / pal.max(); cb = cb.mean() + (cb - cb.mean()) * 0.8; cb = np.clip(cb * (0.70 + 0.16 * hasard(b['id'], 2)), 0, 1)
        b['reel'] = reel(b)
        for F in b['F']:
            if b['reel'] and not F[0]['mit'] and max(q['libre'] for q in F) > 7 and sur_rue(b, F):
                ps = [b['murs'][q['k']] for q in F]
                if all(p[0][1] is not None and p[0][2] and dossier + p[0][2] in ens for p in ps):
                    for p in ps: taille_image(p[0][2])
                    if min(pxm(p) for p in ps) > 9: PH += [('mur', i, gr, q['n'], b['murs'][q['k']], dossier + b['murs'][q['k']][0][2], min(x['zb'] for x in F)) for q in F]; nf += 1; continue
            u0 = min(q['u0'] for q in F); u1 = max(q['u1'] for q in F); zb = min(q['zb'] for q in F); mit = F[0]['mit']; n, t = F[0]['n'], F[0]['t']; W_ = u1 - u0
            tops = []
            for q in F:
                v = b['murs'][q['k']][0][0]; w = np.roll(v, -1, 0); uu = v @ t; uw = w @ t
                for s in np.linspace(q['u0'] + .05, q['u1'] - .05, 5):
                    zz = [a[2] + (c[2] - a[2]) * (s - x0) / (x1 - x0) for a, c, x0, x1 in zip(v, w, uu, uw) if (x0 - s) * (x1 - s) <= 0 and abs(x1 - x0) > 1e-3]
                    if zz: tops.append(max(zz))
            H_ = (np.percentile(tops, 12) if tops else zb) - zb
            ne = int(etages) if etages and 2.5 < (H_ - 0.9) / (etages + 0.0) < 5.2 else max(1, round((H_ - 1.2) / (3.55 if date < 1945 else 2.95)))
            aveugle = mit or H_ < 2.6 or W_ < 1.9; shop = (not aveugle) and F[0]['libre'] > 9 and H_ > 7 and hasard(b['id'], round(u0)) < 0.7
            info = (1 if aveugle else 0, ne, gr, (1 if shop else 0) + (2 if date >= 1945 else 0)); nf += not aveugle
            c = lin(cb * (0.86 if mit else 1))
            for q in F:
                p = b['murs'][q['k']]; v, tri = trianguler(p, q['n'])
                murs.ajouter(v, tri, n, c, np.stack([v @ t - u0, v[:, 2] - zb, np.full(len(v), W_), np.full(len(v), H_)], 1), info)
                v = p[0][0]; w = np.roll(v, -1, 0)
                for a, d in zip(v, w): # corniche le long des bords hauts et horizontaux
                    l = np.hypot(*(d - a)[:2])
                    if l > 0.5 and abs(d[2] - a[2]) < 0.09 * l and min(a[2], d[2]) > zb + 2.4 and max(a[2], d[2]) > q['zt'] - 0.8 and abs((a[2] + d[2]) / 2 - (zb + H_)) < 1.5 and not mit:
                        boite((a + d) / 2 + n * 0.21, t, n, l + 0.02, 0.44, min(a[2], d[2]) - 0.42, max(a[2], d[2]) + 0.05, lin(cb * 1.05), (3, 0, gr, 0), lin(np.array([.42, .42, .43])))
            HH = math.floor(H_ * 50 + .5) / 50; mod_ = date >= 1945; rdc = (3.3 if mod_ else 4.1) if HH > 7 else HH / ne
            he = (HH - rdc - (.2 if mod_ else .7)) / (ne - 1) if ne > 1 else 0; base = n * F[0]['off']; fer = lin(np.array([.13, .14, .15]))
            def balcon(ua, ub, z_, prof):
                c_ = base + t * (ua + ub) / 2 + n * prof / 2; l_ = ub - ua; boite(c_, t, n, l_, prof, z_ - .17, z_, lin(cb * .5 + .4), (3, 0, gr, 0))
                for a_, bb, eb, m_ in ((n, t, l_, c_ + n * (prof / 2 - .04)), (t, -n, prof, c_ + t * (l_ / 2 - .04)), (-t, n, prof, c_ - t * (l_ / 2 - .04))):
                    q_ = np.array([m_ - bb * eb / 2, m_ + bb * eb / 2, m_ + bb * eb / 2, m_ - bb * eb / 2]); q_[:2, 2] = z_; q_[2:, 2] = z_ + 1.02
                    murs.ajouter(q_, [0, 1, 2, 0, 2, 3], a_, fer, [[0, 0, eb, 1.02], [eb, 0, eb, 1.02], [eb, 1.02, eb, 1.02], [0, 1.02, eb, 1.02]], (8, 1 if mod_ else 0, gr, 0))
            if not aveugle and he > 2.4 and F[0]['libre'] > 5 and W_ > 4.5:
                hz = hasard(b['id'], round(u0) + 50)
                if mod_:
                    if hz < .6:
                        nt = max(1, math.floor(W_ / 3.3 + .35)); lt = W_ / nt
                        for e in range(ne - 1):
                            for j in range(nt):
                                if (j + int(gr * 9)) % (2 if hz < .3 else 3) == 0: balcon(u0 + j * lt + .25, u0 + (j + 1) * lt - .25, zb + rdc + e * he + .5, 1.05); nb += 1
                elif hz < .52:
                    for e in ([0] if hz < .3 or ne < 4 else [0, ne - 2]): balcon(u0 + .45, u1 - .45, zb + rdc + e * he + .40, .78); nb += 1
                elif hz < .72:
                    nt = max(1, math.floor(W_ / 2.75 + .35)); lt = W_ / nt
                    for j in range(nt):
                        if nt < 3 or j in (nt // 2, (nt - 1) // 2): balcon(u0 + (j + .5) * lt - .95, u0 + (j + .5) * lt + .95, zb + rdc + .40, .65); nb += 1
            if not aveugle and not mod_ and W_ > 5 and H_ > 8 and F[0]['libre'] > 5 and hasard(b['id'], round(u0) + 80) < .5: # lucarnes
                nt = max(1, math.floor(W_ / 2.75 + .35)); lt = W_ / nt; pas_ = 2 if nt > 3 else 1
                for j in range(int(gr * 2) if nt > 3 else 0, nt, pas_):
                    p_ = base + t * (u0 + (j + .5) * lt) - n * 1.15; r = toit_en(b, p_)
                    if r is None or r[1][2] > .97 or r[1][:2] @ n[:2] < .22 or abs(r[0] - zb - H_) > 2.2: continue
                    pente = math.hypot(*r[1][:2]) / r[1][2]; L2 = min(1.62 / pente, 4.2); k_ = p_ - n * L2 / 2
                    if toit_en(b, p_ - n * L2 * .8) is None: continue
                    zl = r[0] - .15; boite(k_, t, n, 1.34, L2, zl, zl + 1.68, lin(cb * .92), (1, 0, gr, 0), None, (9, 0, gr, 0))
                    boite(k_ + n * .12, t, n, 1.66, L2 + .24, zl + 1.68, zl + 1.80, lin(np.array([.45, .46, .48])), (3, 0, gr, 0)); nl += 1
            if mit and date < 1945 and tops and W_ > 5: # souches de cheminées sur les murs mitoyens
                for j in range(max(1, int(W_ / 8))):
                    s = u0 + W_ * (j + 0.3 + 0.4 * hasard(b['id'], j + 9)) / max(1, int(W_ / 8)); k = min(int((s - u0) / W_ * len(tops)), len(tops) - 1); zt = tops[k]
                    if zt - zb < 5 or hasard(b['id'], j * 7 + round(u0)) < 0.35: continue
                    o = n * F[0]['off'] + t * s - n * 0.3; Lc = 1.0 + 1.5 * hasard(b['id'], j + 20); hc = 1.1 + 0.9 * hasard(b['id'], j + 30)
                    boite(o, t, n, Lc, 0.52, zt - 1.2, zt + hc, lin(np.array([.66, .52, .43]) * (0.85 + .3 * hasard(b['id'], j))), (4, 0, gr, 0)); nc += 1
                    boite(o, t, n, Lc + .12, 0.64, zt + hc - .16, zt + hc, lin(np.array([.60, .56, .50])), (3, 0, gr, 0))
                    for m in range(int(Lc / 0.42)): boite(o + t * ((m + .5) * Lc / int(Lc / .42) - Lc / 2), t, n, .2, .2, zt + hc, zt + hc + .42, lin(np.array([.62, .33, .22])), (5, 0, gr, 0))
        for k, p in enumerate(b['toits']):
            n = newell(p[0][0])
            if n is None: continue
            if n[2] < 0: n = -n
            t, s = axes(n); v, tri = trianguler(p, n); ab = np.stack([v @ t, v @ s], 1); r = pos.get((i, k))
            if not len(tri): continue
            if b['reel'] and p[0][1] is not None and p[0][2] and dossier + p[0][2] in ens: PH.append(('toit', i, gr, n, p, dossier + p[0][2], 0)); continue
            f4 = np.concatenate([ab - ab.min(0), np.full((len(v), 2), 1.)], 1)
            if r:
                a, x, y, w, h = r; m = phot[(i, k)].reshape(-1, 3).mean(0) / 255; tuile = m[0] - m[2] > 0.10 and n[2] < 0.985
                q = ab - (p[0][0] @ np.stack([t, s], 1)).min(0); T = np.stack([(x + q[:, 0] / PX_TOIT) / ATLAS, (y + h - q[:, 1] / PX_TOIT) / ATLAS], 1)
                toits[a].ajouter(v, tri, n, (1, 1, 1), f4, (2, 1 if tuile else 0, gr, 0), T)
            else: murs.ajouter(v, tri, n, lin(np.array([.55, .36, .28])), f4, (2, 1, gr, 0))
    print(nf, 'façades avec fenêtres,', nc, 'cheminées,', nb, 'balcons,', nl, 'lucarnes')
    m2 = Lot(); cu = np.cumsum([0] + [len(v) for v in murs.v]); k = int(np.searchsorted(cu, murs.n / 2)); d = int(cu[k]); m2.v, m2.i, m2.n = murs.v[k:], [i - d for i in murs.i[k:]], murs.n - d; murs.v, murs.i, murs.n = murs.v[:k], murs.i[:k], d
    glb(sortie + '/murs_1.glb', [(murs, None)]); glb(sortie + '/murs_2.glb', [(m2, None)]); glb(sortie + '/toits.glb', [(l, jpeg(a)) for l, a in zip(toits, pl)])  # deux fichiers : GitHub refuse plus de 100 Mo
    for q in QUARTIERS: pickle.dump([x for x in PH if bats[x[1]]['reel'] == q] , open(dq(os.path.join(os.path.dirname(arch), '..'), q) + '/facades.pickle', 'wb'))
    print(sum(x[0] == 'mur' for x in PH), 'murs et', sum(x[0] == 'toit' for x in PH), 'toits en vraie photo')
    # Monuments : leurs propres photos
    par = {}
    for f, ps in mon:
        d = f.rsplit('/', 1)[0] + '/'
        for p in ps:
            n = newell(p[0][0])
            if n is None: continue
            im = p[0][2]; c = d + im.replace('\\', '/') if im and all(r[1] is not None for r in p) else None
            if c and c not in ens: c = next((q for q in noms if q.lower() == c.lower()), None)
            v, tri = trianguler(p, n)
            if not len(tri): continue
            T = np.concatenate([r[1] for r in p]) if c else None
            if T is not None: T = np.stack([T[:, 0], 1 - T[:, 1]], 1)
            par.setdefault(c, Lot()).ajouter(v, tri, n, (1, 1, 1) if c else lin(np.array([.74, .70, .62])), (0, 0, 1, 1), (6 if c else 7, 0, 0, 0), T)
    lots = []
    for c, l in par.items():
        if c:
            im = Image.open(io.BytesIO(z.read(c))).convert('RGB'); im.thumbnail((2048, 2048) if 'HOTELDIEU' in c or 'POSTES' in c else (1024, 1024)); lots.append((l, jpeg(np.asarray(im))))
        else: lots.append((l, None))
    glb(sortie + '/monuments.glb', lots)
    # Masque : rouge = à découper (emprise élargie), vert = cœur de l'emprise, bleu = altitude du sol
    from PIL import ImageFilter
    plein = Image.fromarray(((occ > 0) * 255).astype(np.uint8)); large = np.asarray(plein.filter(ImageFilter.MaxFilter(5))); a2 = np.asarray(Image.fromarray(alt).filter(ImageFilter.MinFilter(1)))
    for _ in range(5): a2 = np.where(a2 == 0, np.stack([np.roll(a2, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0))]).min(0), a2)
    m = np.stack([large, np.asarray(plein), np.clip((a2 + 20) * 4, 0, 255).astype(np.uint8)], -1); Image.fromarray(m).save(sortie + '/masque_batiments.png', optimize=True)
    json.dump({'x0': float(mn[0]), 'y0': float(mn[1]), 'l': int(W) * PAS_MASQUE, 'h': int(H) * PAS_MASQUE}, open(sortie + '/infos.json', 'w'))
    print('sol local', np.percentile(alt[occ > 0], (1, 50, 99)), 'masque', m.shape)
if __name__ == '__main__': main(*sys.argv[1:3])
