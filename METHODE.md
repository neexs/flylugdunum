# Méthode Bellecour, à appliquer aux autres quartiers

Bellecour est le banc d'essai de Fly Lugdunum. Ce document rassemble les consignes reçues, ce qui a marché, ce qui a échoué, et la marche à suivre pour refaire un quartier. Les commandes détaillées sont dans [outils/LISEZMOI.md](outils/LISEZMOI.md), les sources dans [sources.md](sources.md).

## 1. Les consignes

| Consigne | Ce que cela veut dire en pratique |
|---|---|
| Réaliste avant tout, niveau PS3 au minimum | Matières réelles, petits détails, usure, ombres nettes. Jamais d'aplat uniforme. |
| Garder l'essence du lieu | Couleurs, façades haussmanniennes, enseignes, métro et mobilier propres au lieu. |
| Partir du vrai, inventer le moins possible | Photo aérienne et photos de façades d'abord. On n'invente que ce qui est caché. |
| Pas de textures de route téléchargées | Bitume, trottoirs et marquages viennent des vraies rues de Lyon. |
| Rues droites | Bords tracés par des droites mesurées, jamais par détection seule. |
| Regarder une carte récente | La photo date de 2018. Pistes cyclables, feux et mobilier se vérifient sur OpenStreetMap. |
| Soir automatique | De 17 h à 7 h, à l'heure du joueur, sauf s'il choisit une autre ambiance. |
| Aucun véhicule | Ni garé, ni roulant. La chaussée est rebouchée dessous. |
| Monuments à l'échelle et bien modélisés | Un script par monument, avec les dimensions de la maquette. |
| Passages piétons au bon endroit | Calés sur la photo, perpendiculaires aux bords, sans obstacle devant. |
| Relief partout | Bordures, caniveaux, corniches, balcons et fenêtres creusés. Jamais de cubes lisses. |
| Tester en local, pousser seulement sur demande | Bellecour est validée avant d'étendre la méthode. |

## 2. Les données

| Donnée | Sert à | Limite |
|---|---|---|
| Maquette 3D 2018 de la Métropole | Volumes, toits, photos de façades | Bas des immeubles flou ou caché |
| Photo aérienne de la même maquette (8 cm) | Bitume, trottoirs, marquages, tracé des rues | Ombres, voitures, arbres ; état de 2018 |
| OpenStreetMap (jour même) | Rues, pistes, feux, lampadaires, bancs, corbeilles, abris, bornes | Précision d'environ 1 m |
| Inventaire des arbres de la Métropole | Espèce, hauteur, diamètre | Quelques arbres manquants |
| Photomaillage 2023 | Reste de la ville, vue de loin | Fondu de près ; Bellecour y est en chantier |

## 3. Marche à suivre pour un quartier

1. **Délimiter** la zone : ajouter le quartier à `QUARTIERS` dans `convertir_batiments.py`, et à `QUARTIERS` en tête de `lyon-vol/arbres.js`. Les scripts travaillent sur le quartier de la variable `QUARTIER` ; ses données vont dans `donnees/<quartier>/`.
2. **Lire la carte récente** : une requête Overpass sur le cadre, puis `lire_osm.py`. Superposer la carte à la photo et noter ce qui a changé depuis 2018.
3. **Tracer les bords de rue** dans un fichier `plan_<quartier>.py`, sur le modèle de `plan_bellecour.py` :
   - agrandir la photo 2 à 3 fois, avec une graduation en pixels ;
   - relever deux points éloignés par bord, écrire l'équation de la droite ;
   - vérifier avec un troisième point, à moins de 50 cm ;
   - déclarer les terre-pleins à part, sinon le lissage les avale ;
   - pour les petites rues, `rues_voisines()` prend l'axe de la carte et une largeur constante.
4. **Pistes cyclables** : murets, lignes, logos et sens, d'après la carte, puis la photo.
5. **Sol réel** : copier `place_brute.png` en `place_nette.png` (sauf place à nettoyer, voir `creer_place.py`), `creer_relief_sol.py`, puis `references_rue.py`, puis à nouveau `creer_relief_sol.py`.
6. **Marquages** : les passages et les lignes se calent seuls sur la photo. Relever à la main les BUS, vélos, flèches, damiers et zigzags.
7. **Façades** : `creer_facades.py`, puis contrôle sur la planche.
8. **Monuments** : un script dédié, comme `creer_pavillons.py`.
9. **Mobilier** : `mobilier_quartier.py` lit la carte et pose les modèles de `modeles_rue.py` ; il tend aussi les caténaires et remplit les bassins (`creer_mobilier.py` pour Bellecour). Compléter avec ce que montre la photo (barrières, potelets, terrasses).
10. **Arbres, lampadaires et lumière** : `creer_arbres.py`, `creer_rues.py`, `creer_sol.py`, `creer_chaussees.py`.
11. **Compresser, contrôler, faire valider**.

## 4. Ce qui marche

- **Le bitume recousu.** On garde les pixels propres à leur place. Le reste est comblé avec des morceaux propres des mêmes rues, tournés dans le sens de la voie. Il faut ensuite renforcer le contraste (environ 2), car une photo aérienne est voilée.
- **Le profil en travers.** Une rue dallée étroite est presque toute à l'ombre. On lit au soleil sa coupe réelle (caniveaux, bandes) tous les 10 cm, puis on l'étire sur sa longueur. Le jeu ajoute les joints des dalles.
- **Emprunter à côté.** Quand le bitume propre manque, on reprend les morceaux relevés à Bellecour, même prise de vue, ramenés à la bonne exposition.
- **Séparer les sols.** Chaque dallage a sa zone, ses morceaux et son sens de pose (`DALLES`, `PROFILS`), et la fontaine ou les arbres sont exclus (`EXCLUS`).
- **Le grain ajouté en dessous de 10 cm.** La photo s'arrête là ; un bruit fin prend le relais de près.
- **La peinture usée.** L'usure de chaque passage est mesurée sur la photo, même à l'ombre, par le contraste entre bandes et bitume. Un blanc pur fait faux.
- **La superposition de contrôle.** Dessiner en rouge les tracés sur la photo montre tout de suite les erreurs.
- **Le vrai relief.** Bordures de 13 cm, pierres d'un mètre, caniveau en pavés, fenêtres creusées.
- **Les arbres légers.** Brindilles supprimées (cachées par les feuilles), rameaux vus par la tranche effacés, version lointaine découpée par carrés de 390 m pour ne dessiner que ce qui est visible.
- **Les vitrines avec intérieur.** Une pièce fictive derrière la vitre donne de la profondeur, surtout le soir.

## 5. Ce qui a échoué

| Essai | Problème | À faire à la place |
|---|---|---|
| Rues détectées automatiquement | Bords ondulés | Droites mesurées |
| Bitume téléchargé et répété | Motif visible, gris grillagé | Bitume réel recousu |
| Fissures, panneaux et taches calculés | Aspect artificiel | Ceux de la photo |
| Passages placés à l'œil | Jusqu'à 5 m d'écart | Calage sur les bandes de la photo |
| Façades et couleurs inventées | Rendu PS2, lieu méconnaissable | Photos de façades mises en relief |
| Dalles recousues comme du bitume | Patchwork, motif répété en fermeture éclair, reflets de la fontaine recopiés | Profil en travers |
| Lissage unique pour toutes les rues | Terre-pleins étroits effacés | Les déclarer dans `ILOTS` |
| Tous les arbres lointains dans un seul modèle | 7,8 millions de triangles à chaque image, même hors champ | Un modèle par carré |
| Façades qui projettent aussi des ombres | Coût élevé pour un effet invisible | Les murs suffisent |
| Relevé 3D gardé là où une terrasse le cachait | Masses sombres au milieu de la rue | `effacer_releve()` dans `creer_chaussees.py` |
| Caténaires avec ombre portée | Pointillés sur la chaussée | Fils dans un modèle à part, sans ombre |
| Marquages posés trop bas | Bandes coupées par le sol | 5 cm au-dessus, découpés tous les 1,10 m |

## 6. Faits vérifiés sur Bellecour

- Pas de ligne de trolleybus sur la carte à Bellecour au 31/12/2026, donc pas de câbles dans le jeu. À vérifier pour chaque quartier : ailleurs à Lyon, il y en a (clé `trolley_wire`).
- Rue de la République : fils de trolleybus au nord de la rue Grenette. Données d'immeubles disponibles jusqu'à la rue Neuve, limite du 2e arrondissement.
- Piste cyclable à sens unique de 2 m au nord de la place, à double sens de 3,5 m rue du Colonel-Chambonnet, bande cyclable au sud.
- Le pavillon de l'office du tourisme a brûlé le 17 octobre 2026. Le jeu le montre intact, comme en 2018.

## 7. Contrôles avant de faire valider

- [ ] Vue du dessus : tracés rouges superposés à la photo
- [ ] Vue à 5 m, à 20 m et de haut, en plein jour
- [ ] Soir de pluie : reflets, vitrines, lampadaires, feux
- [ ] Rien sur la chaussée ni devant un passage piéton
- [ ] Aucun véhicule
- [ ] Aucune erreur dans la console
- [ ] Fluidité : au moins 40 images/s, carte graphique froide (à chaud, elle se bride et fausse la mesure)
- [ ] Captures avant et après

## 8. Reste à améliorer

- Façades : murs tachés, enseignes floues, immeubles sans photo.
- Toits : ombres de la photo encore peintes.
- Rues hors de Bellecour : bords encore ondulés, à retracer comme ici.
- Mode léger pour les PC modestes.

## 9. Ordre conseillé pour la suite

1. Rue Victor-Hugo, qui touche Bellecour (rue de la République : faite en local, à valider).
2. Place des Jacobins, place des Célestins, quais de Saône et du Rhône.
3. Place des Terreaux et Hôtel de Ville.
4. Vieux Lyon et cathédrale Saint-Jean, puis Fourvière.
