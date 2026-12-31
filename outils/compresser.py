"""Compresse sans perte les modèles du décor : murs_1.glb -> murs_1.glb.z, relu au bit près par lyon-vol/leger.js.
Usage : python compresser.py DOSSIER [MODELE...]   (dernière étape, après creer_sol.py)

Format .z (gzip) : longueur de l'en-tête, en-tête JSON (blocs), blocs. Un bloc « p » de pas n est rangé octet par octet
(tous les 1ers octets, puis les 2es...), chaque octet étant la différence avec celui de l'élément précédent."""
import sys, os, time, json, struct, gzip, hashlib
import numpy as np
T = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}; C = {5126: 4, 5125: 4, 5123: 2, 5121: 1}

def ecrire(chemin, donnees):
    """Écrit à côté puis remplace, en insistant si le jeu ouvert tient encore le fichier."""
    open(chemin + '.tmp', 'wb').write(donnees)
    for _ in range(60):
        try: return os.replace(chemin + '.tmp', chemin)
        except OSError: time.sleep(.25)
    raise OSError('fichier verrouillé : ' + chemin)
def blocs(b):
    """Découpe le glb : tableaux de nombres (à réordonner) et le reste (tel quel)."""
    n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); base = 28 + n; v = {}
    for a in J.get('accessors', []):
        w = J['bufferViews'][a['bufferView']]
        if w.get('buffer', 0) == 0 and not w.get('byteStride'): v[w.get('byteOffset', 0)] = (w['byteLength'], T[a['type']] * C[a['componentType']], a['type'])
    fin, B = 0, []
    def brut(f):
        nonlocal fin
        if f > fin: B.append(('b', f - fin, 1, b[fin:f])); fin = f
    for o in sorted(v):
        l, p, _ = v[o]
        if o + base < fin or l % p: continue
        brut(o + base); B.append(('p', l, p, b[fin:fin + l])); fin += l
    brut(len(b)); return B
def coder(d, p):
    a = np.frombuffer(d, np.uint8).reshape(-1, p); r = a.copy(); r[1:] = a[1:] - a[:-1]; return r.T.tobytes()
def decoder(d, p):
    return np.cumsum(np.frombuffer(d, np.uint8).reshape(p, -1).T, 0, dtype=np.uint8).tobytes()
def partager(dos):
    """Arbres : les modèles recopiés dans chaque case vont dans un fichier commun, arbres.bin."""
    F, vu = {}, {}
    for n in sorted(os.listdir(dos + '/arbres')):
        b = open(f'{dos}/arbres/{n}', 'rb').read(); k = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + k])
        if len(J['buffers']) > 1: return print('arbres déjà partagés')
        F[n] = (J, b[28 + k:])
        for v in J['bufferViews']: d = F[n][1][v['byteOffset']:v['byteOffset'] + v['byteLength']]; vu.setdefault(d, set()).add(n)
    com, place = bytearray(), {}
    for d, s in vu.items():
        if len(s) > 1 and len(d) > 2000: com.extend(b'\0' * (-len(com) % 4)); place[d] = len(com); com.extend(d)
    ecrire(dos + '/arbres.bin', bytes(com)); t = 0
    for n, (J, B) in F.items():
        o = bytearray()
        for v in J['bufferViews']:
            d = B[v['byteOffset']:v['byteOffset'] + v['byteLength']]
            if d in place: v['buffer'], v['byteOffset'] = 1, place[d]
            else: o.extend(b'\0' * (-len(o) % 4)); v['byteOffset'] = len(o); o.extend(d)
            src = com if v['buffer'] else o; assert src[v['byteOffset']:v['byteOffset'] + v['byteLength']] == d
        o.extend(b'\0' * (-len(o) % 4)); J['buffers'] = [{'byteLength': len(o)}, {'byteLength': len(com), 'uri': '../arbres.bin'}]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        g = struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(o)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(o), b'BIN\0') + bytes(o); ecrire(f'{dos}/arbres/{n}', g); t += len(g)
    print(f'arbres : {len(F)} cases, {t / 1e6:.1f} Mo + commun {len(com) / 1e6:.1f} Mo')
def main(dos, *seuls):
    partager(dos); noms = [n + '.glb' for n in seuls or ('murs_1', 'murs_2', 'toits', 'sol', 'monuments', 'marquages', 'places', 'facades', 'bordures')]; av = ap = 0
    for n in noms:
        b = open(f'{dos}/{n}', 'rb').read(); B = blocs(b); D = [coder(d, p) if k == 'p' else d for k, _, p, d in B]
        assert b''.join(decoder(d, p) if k == 'p' else d for (k, _, p, _), d in zip(B, D)) == b, n
        t = json.dumps([[k, l, p] for k, l, p, _ in B], separators=(',', ':')).encode(); z = gzip.compress(struct.pack('<I', len(t)) + t + b''.join(D), 9, mtime=0); ecrire(f'{dos}/{n}.z', z)
        av += len(b); ap += len(z); print(f'{n:18} {len(b) / 1e6:7.1f} Mo -> {len(z) / 1e6:6.1f} Mo   images {sum(l for k, l, _, _ in B if k == "b") / 1e6:5.1f} Mo   sha256 {hashlib.sha256(b).hexdigest()[:12]}')
    print(f'total {av / 1e6:.1f} -> {ap / 1e6:.1f} Mo')
if __name__ == '__main__': main(*sys.argv[1:])
