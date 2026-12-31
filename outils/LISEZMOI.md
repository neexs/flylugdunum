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
