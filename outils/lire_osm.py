"""Extrait de la carte récente ce qui sert au jeu. Usage : python lire_osm.py REPONSE_OVERPASS.json donnees/osm_bellecour.json
Requête (https://overpass-api.de) : way[highway], node[highway], node[crossing], node[amenity], node[barrier], node[man_made], node[advertising], node[emergency]
sur le cadre de la zone, avec « out tags geom; ». Données © contributeurs OpenStreetMap, licence ODbL."""
import json, sys
import convertir_batiments as cb
X0, Y0, X1, Y1 = cb.ZONE_PHOTO
def px(g): return [round(((g['lon'] - 4.835) * 77700 - X0) * 10, 1), round((Y1 - (g['lat'] - 45.762) * 111130) * 10, 1)]
if __name__ == '__main__':
    J = json.load(open(sys.argv[1], encoding='utf8')); R, O = [], []; W, H = (X1 - X0) * 10, (Y1 - Y0) * 10
    for e in J['elements']:
        t = e.get('tags', {})
        if e['type'] == 'way' and t.get('highway') in ('residential', 'living_street', 'primary', 'secondary', 'tertiary', 'unclassified'): R.append({'nom': t.get('name', ''), 'genre': t['highway'], 'trace': [px(g) for g in e['geometry']]})
        if e['type'] == 'node':
            p = px(e)
            if -50 < p[0] < W + 50 and -50 < p[1] < H + 50: O.append({'p': p, **{k: v for k, v in t.items() if k in ('highway', 'crossing', 'traffic_signals:direction', 'amenity', 'barrier', 'man_made', 'advertising', 'emergency', 'lamp_mount', 'height', 'est_height', 'direction', 'backrest', 'material', 'shelter', 'capacity', 'bicycle_parking', 'outdoor_seating', 'colour', 'seats')}})
    json.dump({'date': J['osm3s']['timestamp_osm_base'], 'source': '© contributeurs OpenStreetMap, ODbL', 'rues': R, 'objets': O}, open(sys.argv[2], 'w', encoding='utf8'), ensure_ascii=False); print(len(R), 'rues', len(O), 'objets')
