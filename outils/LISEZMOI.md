# Refaire le décor de la Presqu'île

À lancer dans cet ordre, avec Python et `pip install numpy pillow scipy mapbox_earcut` :

1. `python outils/convertir_batiments.py donnees/lyon-2e-2018/LYON_2EME_2018.zip lyon-vol/batiments`
2. `python outils/creer_arbres.py donnees/lyon-2e-2018/LYON_2EME_2018.zip donnees/arbres.json lyon-vol/batiments`
3. `python outils/detecter_rues.py donnees/lyon-2e-2018/LYON_2EME_2018.zip donnees/routes.json lyon-vol/batiments` (lit environ 1 Go en ligne ; inutile si `donnees/objets_rue.npz` existe)
4. `python outils/creer_rues.py donnees lyon-vol/batiments`

5. `python outils/creer_sol.py sol donnees/lyon-2e-2018/LYON_2EME_2018.zip donnees lyon-vol/batiments` : sol en photo aérienne nettoyée, masque final, carte des lumières

6. `python outils/creer_sol.py places donnees/lyon-2e-2018/LYON_2EME_2018.zip donnees lyon-vol/batiments` : photo fine de Bellecour
7. `python outils/creer_chaussees.py donnees lyon-vol/batiments` : chaussées, bordures, trottoirs et marquages (toujours après l'étape 5)
8. `python outils/compresser.py lyon-vol/batiments` : compression sans perte, **à relancer après toute étape 1, 2, 5, 6 ou 7**. Le jeu ne lit que les fichiers `.glb.z`.

Les arbres absents de l'inventaire sont dans `donnees/arbres_ajoutes.json`, lu par l'étape 2. Pour les rechercher à nouveau : effacer ce fichier, lancer l'étape 2, puis `python outils/creer_sol.py arbres donnees lyon-vol/batiments`, puis les étapes 2 et 4 à 8.

Relancer l'étape 1 ou 2 oblige à relancer les étapes 4 à 8.

## Bellecour en vraies photos (banc d'essai)

La zone est définie par `ZONE_PHOTO` dans `convertir_batiments.py`. Ordre complet : étape 1, `creer_facades.py ARCHIVE.zip donnees lyon-vol/batiments`, étape 7, `creer_place.py ARCHIVE.zip donnees lyon-vol/batiments`, `creer_relief_sol.py donnees lyon-vol/batiments`, étape 4, `creer_mobilier.py donnees lyon-vol/batiments`, étape 7 à nouveau, puis étape 8. `creer_place.py` remplace l'étape 6.

`creer_facades.py` détecte les fenêtres sur les photos et les creuse dans les murs (contrôle visuel : `donnees/planche.jpg`). `creer_relief_sol.py` contient le tracé des rues, des passages piétons et des lignes, relevé à la main sur `donnees/place_brute.png`.

`preparer_matieres.py donnees/matieres lyon-vol/matieres` prépare les matières photographiées (originaux dans `donnees/matieres/`, voir `sources.md`). Les haies de Bellecour sont dans `creer_arbres.py`, les bassins dans `creer_mobilier.py`.

Les rampes de parking, escaliers du métro et teintes de la place sont décrits en tête de `creer_relief_sol.py`. Après ce script : `creer_mobilier.py` puis `creer_arbres.py`, qui utilisent `donnees/sol_place.npy`. `ZONE_FACADES` (dans `convertir_batiments.py`) délimite les immeubles en vraie photo.

`creer_pavillons.py donnees lyon-vol/batiments` modélise les deux pavillons et les kiosques de Bellecour, après `creer_relief_sol.py`. Ce dernier lisse les trottoirs, recale les passages piétons et écrit `donnees/sd_place.npy`, qui sert à garder mobilier et lampadaires hors de la chaussée.

Rues de Bellecour : `creer_relief_sol.py`, puis `references_rue.py donnees lyon-vol/batiments` (bitume et trottoirs recousus avec la vraie photo aérienne, `donnees/sol_reel.png` et `matieres/route_d.webp`, `pave_d.webp`), puis de nouveau `creer_relief_sol.py`, enfin `compresser.py lyon-vol/batiments places bordures`. Les passages piétons et les lignes se calent seuls sur la photo ; `FIXES`, `POCHOIRS`, `DAMIERS` et `ZIGZAGS`, en tête de `creer_relief_sol.py`, sont relevés à la main. `creer_pochoirs.py lyon-vol/matieres` dessine BUS, vélo et flèches.

Plan, carte et mobilier (décembre 2026) :

- `plan_bellecour.py` : bords de rue droits, terre-pleins, pistes cyclables. C'est le fichier à recopier pour un autre quartier.
- `lire_osm.py REPONSE.json donnees/osm_bellecour.json` : extrait la carte récente (la requête est en tête du fichier).
- `modeles_rue.py` : feux, abribus, colonnes Morris, barrières, terrasses, mâts… `creer_mobilier.py` les pose d'après la carte.
- Chaîne complète après un changement de tracé : `creer_relief_sol.py`, `references_rue.py`, `creer_relief_sol.py`, `creer_arbres.py`, `creer_rues.py`, `creer_sol.py sol`, `creer_chaussees.py`, `creer_mobilier.py`, `compresser.py`.
- `rues_voisines()` lit `donnees/sd_ancien.npy`, copie du premier relevé automatique des rues.

Lumière et vie de rue (janvier 2027) :

- `creer_mobilier.py` appelle `vie_de_rue.py` (terrasses de la carte, plaques de rue, affiches, fonte).
- `creer_lumiere.py` a besoin de Blender 4.3 et se lance en trois temps, écrits en tête du fichier. À refaire après tout changement d'immeubles, de sol ou d'arbres ; `ranger` suffit si seul le rangement change. Les deux soleils doivent rester ceux de `ambiances.js`.

- `creer_marche.py donnees lyon-vol/batiments` : carte du sol et des murs pour la marche (`marche*.png`). À refaire après tout changement de sol ou d'immeubles.
- `nettoyer_facades.py`, appelé par `creer_facades.py` : repeint les taches des murs et remplace les fenêtres souillées.

La démarche complète est dans [METHODE.md](../METHODE.md).

## Autre quartier (exemple : rue de la République)

Avec `QUARTIER=republique` dans l'environnement :

1. `lire_osm.py REPONSE.json donnees/osm_republique.json`, puis la photo redressée : `python -c "import creer_place as c; c.mosaique(ARCHIVE, 'donnees')"` depuis `outils/`, et copie de `place_brute.png` en `place_nette.png` dans `donnees/republique/`.
2. `plan_republique.py` à écrire à la main, puis `creer_relief_sol.py`, `references_rue.py`, `creer_relief_sol.py`.
3. `convertir_batiments.py` (tous les quartiers à la fois), puis `creer_facades.py`.
4. `mobilier_quartier.py`.

Puis, sans `QUARTIER`, la chaîne commune : `creer_arbres.py`, `creer_rues.py`, `creer_sol.py sol`, `creer_chaussees.py`, et `compresser.py lyon-vol/batiments sol marquages murs_1 murs_2 toits places_republique bordures_republique facades_republique`.
