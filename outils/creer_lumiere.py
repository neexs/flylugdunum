"""Lumière indirecte d'un quartier, calculée par Blender Cycles puis rangée dans une image lue par le jeu (lumiere.js).
Trois temps, depuis le dossier du projet :
  python outils/creer_lumiere.py preparer donnees lyon-vol/batiments        scène et sondes -> donnees/lumiere/scene.npz
  blender -b --factory-startup -P outils/creer_lumiere.py -- cuire donnees  lancer de rayons -> donnees/lumiere/cuisson.npz
  python outils/creer_lumiere.py ranger donnees lyon-vol/batiments          -> lumiere.webp, lumiere.json
Une sonde tous les 3 m, à sept hauteurs, mesure la lumière reçue vers le haut et vers les quatre côtés :
rouge = ciel, vert = soleil de jour renvoyé par les murs et le sol, bleu = soleil couchant renvoyé."""
import sys, os, json, math
import numpy as np
PAS, NIVEAUX, BASE = 3.0, (.4, 2.2, 5., 9., 14., 20., 28.), 1.7
DIRS = np.array([(0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)], float)
ECHANTILLONS = 96
SOLEILS = ((195, 50), (282, 9))  # azimut, élévation : Plein jour et Lumière dorée, comme dans ambiances.js
def soleil(a, e): a, e = math.radians(a), math.radians(e); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
def lire_glb(chemin):
    import struct
    b = open(chemin, 'rb').read(); k = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + k]); B = b[28 + k:]; T = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; return np.frombuffer(B, T[a['componentType']], a['count'] * K[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], -1)
    return J, acc
def preparer(don, dos):
    import convertir_batiments as cb
    from PIL import Image, ImageDraw
    X0, Y0, X1, Y1 = cb.ZONE_PHOTO; M = 70; V, F, C = [], [], []; n = 0
    def ajouter(P, I, alb):
        nonlocal n
        V.append(P.astype(np.float32)); F.append(I.astype(np.int32) + n); C.append(np.broadcast_to(alb, len(I)).astype(np.float32)); n += len(P)
    photo = (np.asarray(Image.open(don + '/sol_reel.png').convert('L').reduce(5), np.float32) / 255) ** 2.2  # clarté réelle du sol
    toit = Image.new('F', (int((X1 - X0) * 2), int((Y1 - Y0) * 2)), -99); dt = ImageDraw.Draw(toit); pans = []
    for nom, alb in (('murs_1', .42), ('murs_2', .42), ('facades', .40), ('toits', .20), ('monuments', .35), ('pavillons', .38), ('tremies', .25), ('places', None), ('sol', .14)):
        J, acc = lire_glb(f'{dos}/{nom}.glb'); t = 0
        for p in (p for m in J['meshes'] for p in m['primitives']):
            P = acc(p['attributes']['POSITION']); I = acc(p['indices']).reshape(-1, 3); c = P[I].mean(1); g = (c[:, 0] > X0 - M) & (c[:, 0] < X1 + M) & (c[:, 1] > Y0 - M) & (c[:, 1] < Y1 + M)
            if nom == 'sol': g &= ~((c[:, 0] > X0) & (c[:, 0] < X1) & (c[:, 1] > Y0) & (c[:, 1] < Y1))
            I = I[g]; c = c[g]
            if not len(I): continue
            if nom in ('toits', 'monuments'): pans.append(P[I])
            a = alb if alb else np.clip(photo[np.clip(((Y1 - c[:, 1]) * 2).astype(int), 0, photo.shape[0] - 1), np.clip(((c[:, 0] - X0) * 2).astype(int), 0, photo.shape[1] - 1)] * 1.1, .05, .5)
            u, I = np.unique(I, return_inverse=True); ajouter(P[u], I.reshape(-1, 3), a); t += len(I)
        print(nom, t, 'triangles')
    for t in sorted(np.concatenate(pans), key=lambda t: t[:, 2].mean()): dt.polygon([((x - X0) * 2, (Y1 - y) * 2) for x, y, _ in t], fill=float(t[:, 2].mean()))
    R = np.random.default_rng(4); nb = 0
    for f in os.listdir(dos + '/arbres'):  # houppiers : nuages de feuilles de la bonne taille
        if not f.startswith('loin_'): continue
        J, acc = lire_glb(f'{dos}/arbres/{f}')
        for nd in J['nodes']:
            if 'extensions' not in nd: continue
            a = nd['extensions']['EXT_mesh_gpu_instancing']['attributes']; T, S = acc(a['TRANSLATION']), acc(a['SCALE']); hz = J['accessors'][J['meshes'][nd['mesh']]['primitives'][0]['attributes']['POSITION']]['max'][2]
            for q, s in zip(T, S):
                if not (X0 - 20 < q[0] < X1 + 20 and Y0 - 20 < q[1] < Y1 + 20): continue
                h, d = s[2] * hz, s[0]; k = int(np.clip(d * d * 5, 12, 500)); u = R.normal(size=(k, 3)); u *= (R.random(k) ** .45 / np.linalg.norm(u, axis=1))[:, None]; c = q + np.array([0, 0, h * .64]) + u * np.array([d / 2, d / 2, h * .36]); e = R.normal(size=(k, 3, 3)) * np.clip(d * .09, .12, .55)
                ajouter((c[:, None] + e).reshape(-1, 3), np.arange(k * 3).reshape(-1, 3), .12); nb += 1
    print(nb, 'arbres')
    G = np.stack(np.meshgrid(np.arange(X0 + PAS / 2, X1, PAS), np.arange(Y1 - PAS / 2, Y0, -PAS)), -1); H, W = G.shape[:2]; ZS = np.load(don + '/sol_place.npy'); TT = np.asarray(toit)
    ij = lambda m, A: A[np.clip(((Y1 - G[..., 1]) * m).astype(int), 0, A.shape[0] - 1), np.clip(((G[..., 0] - X0) * m).astype(int), 0, A.shape[1] - 1)]
    zs, zt = ij(5, ZS), ij(2, TT); z = BASE + np.array(NIVEAUX)[:, None, None]; bon = (z > zs + .12) & ~((zt > zs + 3) & (z < zt + .3)); print('sondes', bon.shape, int(bon.sum()), 'utiles')
    os.makedirs(don + '/lumiere', exist_ok=True); np.savez(don + '/lumiere/scene.npz', v=np.concatenate(V), f=np.concatenate(F), c=np.concatenate(C), bon=bon, xy=G, z=z.ravel())
def cuire(don):
    import bpy, time
    t0 = time.time(); D = np.load(don + '/lumiere/scene.npz'); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = ECHANTILLONS; cy.use_denoising = False; cy.max_bounces = 5; cy.diffuse_bounces = 4; cy.use_adaptive_sampling = False
    pr = bpy.context.preferences.addons['cycles'].preferences
    for k in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = k; pr.get_devices(); [setattr(d, 'use', d.type == k) for d in pr.devices]
            if any(d.use for d in pr.devices): cy.device = 'GPU'; break
        except TypeError: pass
    print('calcul sur', cy.device)
    def maille(nom, v, f):
        m = bpy.data.meshes.new(nom); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, 3)); m.update(calc_edges=True); o = bpy.data.objects.new(nom, m); sc.collection.objects.link(o); return o
    def matiere(nom, attribut):
        m = bpy.data.materials.new(nom); m.use_nodes = True; N = m.node_tree; N.nodes.clear(); d = N.nodes.new('ShaderNodeBsdfDiffuse'); s = N.nodes.new('ShaderNodeOutputMaterial'); N.links.new(d.outputs[0], s.inputs[0])
        if attribut: a = N.nodes.new('ShaderNodeAttribute'); a.attribute_name = attribut; N.links.new(a.outputs['Color'], d.inputs[0])
        else: d.inputs[0].default_value = (.8, .8, .8, 1)
        return m
    ville = maille('ville', D['v'], D['f']); a = ville.data.attributes.new('clarte', 'FLOAT_COLOR', 'CORNER'); c = np.repeat(D['c'], 3); a.data.foreach_set('color', np.stack([c, c, c, np.ones_like(c)], 1).astype(np.float32).ravel()); ville.data.materials.append(matiere('ville', 'clarte'))
    bon = D['bon']; k, i, j = np.nonzero(bon); P = np.concatenate([D['xy'][i, j], D['z'][k][:, None]], 1); e = .05; T = []
    for d in DIRS: u = np.cross(d, (0, 0, 1.) if abs(d[2]) < .5 else (1., 0, 0)); w = np.cross(d, u); T.append(P[:, None] + e * np.stack([u, -.5 * u + .866 * w, -.5 * u - .866 * w]))
    T = np.stack(T, 1).reshape(-1, 3).astype(np.float32); so = maille('sondes', T, np.arange(len(T), dtype=np.int32).reshape(-1, 3)); so.data.materials.append(matiere('sondes', None))
    for v in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'): setattr(so, v, False)
    so.data.attributes.new('recu', 'FLOAT_COLOR', 'POINT'); so.data.color_attributes.active_color = so.data.color_attributes['recu']; so.select_set(True); bpy.context.view_layer.objects.active = so
    mo = bpy.data.worlds.new('ciel'); sc.world = mo; mo.use_nodes = True; fo = mo.node_tree.nodes['Background']; fo.inputs[0].default_value = (1, 0, 0, 1); S = []
    import mathutils
    for (az, el), coul in zip(SOLEILS, ((0, 1, 0), (0, 0, 1))): l = bpy.data.lights.new('soleil', 'SUN'); l.energy = math.pi; l.color = coul; l.angle = .02; o = bpy.data.objects.new('soleil', l); o.rotation_euler = mathutils.Vector(soleil(az, el)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); S.append(o)
    sc.render.bake.target = 'VERTEX_COLORS'; r = []
    for ciel, passes in ((1., {'DIRECT', 'INDIRECT'}), (0., {'INDIRECT'})):
        fo.inputs[1].default_value = ciel; [setattr(o, 'hide_render', ciel > 0) for o in S]; bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, use_clear=True); x = np.empty(len(T) * 4, np.float32); so.data.attributes['recu'].data.foreach_get('color', x); r.append(x.reshape(-1, len(DIRS), 3, 4)[..., :3].mean(2)); print('passe', time.time() - t0, 's', r[-1].mean((0, 1)))
    res = np.zeros(bon.shape + (len(DIRS), 3), np.float32); res[bon] = np.stack([r[0][..., 0], r[1][..., 1], r[1][..., 2]], -1); np.savez_compressed(don + '/lumiere/cuisson.npz', r=res, bon=bon)
def ranger(don, dos):
    import scipy.ndimage as nd, convertir_batiments as cb
    from PIL import Image
    D = np.load(don + '/lumiere/cuisson.npz'); r, bon = D['r'], D['bon']; L, H, W, K, _ = r.shape; ferme = r[..., 0].max(-1) < .035; print('sondes enfermées dans un volume', int((ferme & bon).sum())); bon = bon & ~ferme; m = ~bon[0] & bon[1]; r[0][m] = r[1][m]; bon[0] |= m  # sondes basses sous terre : celles du dessus
    im = np.zeros((L * H, K * W, 3), np.float32)
    for l in range(L):
        d, (i, j) = nd.distance_transform_edt(~bon[l], return_indices=True); q = r[l][i, j]  # à l'intérieur des murs : sonde libre la plus proche
        p = nd.gaussian_filter(bon[l].astype(np.float32), .55); f = nd.gaussian_filter(r[l] * bon[l][..., None, None], (.55, .55, 0, 0)) / np.maximum(p, 1e-3)[..., None, None]; q = np.where(bon[l][..., None, None], f, f[i, j])
        for k in range(K): im[l * H:(l + 1) * H, k * W:(k + 1) * W] = q[:, :, k]
    print('moyennes ciel haut/côtés', im[:, :W, 0].mean(), im[:, W:, 0].mean(), 'maxi soleil', im[..., 1].max(), im[..., 2].max())
    Image.fromarray((np.sqrt(np.clip(im, 0, 1)) * 255 + .5).astype(np.uint8)).save(dos + '/lumiere.webp', lossless=True, quality=100, method=6)
    X0, Y0, X1, Y1 = cb.ZONE_PHOTO; json.dump({'x': X0, 'y': Y1, 'pas': PAS, 'l': W, 'h': H, 'z': [BASE + n for n in NIVEAUX]}, open(dos + '/lumiere.json', 'w')); print(W, H, L, os.path.getsize(dos + '/lumiere.webp') // 1024, 'Ko')
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); {'preparer': preparer, 'cuire': cuire, 'ranger': ranger}[a[0]](*a[1:])
