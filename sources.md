# Fly Lugdunum : sources

Vérifié le 28/12/2026. « LO 2.0 » = Licence Ouverte / Open Licence 2.0 d'Etalab : usage commercial autorisé, à condition de citer la source et sa date.

## Utilisées dans le jeu

| Source | Producteur | Licence | Usage |
|---|---|---|---|
| [Photomaillage 3D de la Métropole de Lyon](https://www.data.gouv.fr/datasets/photomaillage-3d-de-la-metropole-de-lyon) (photos de l'été 2023) | Métropole de Lyon | LO 2.0 | La ville en 3D, la carte des hauteurs qui évite les collisions, et la position des voitures et poteaux |
| [Maquettes 3D texturées 2018](https://www.data.gouv.fr/datasets/maquettes-3d-texturees-2018-des-communes-de-la-metropole-de-lyon), Lyon 2e ([archive, 3,1 Go](https://download.data.grandlyon.com/files/grandlyon/imagerie/2018/maquette/LYON_2EME_2018.zip)) | Métropole de Lyon | LO 2.0 | Immeubles, monuments et sol de la Presqu'île (`lyon-vol/batiments/`, produits par `outils/convertir_batiments.py`) |
| [Arbres d'alignement](https://www.data.gouv.fr/datasets/arbres-dalignement-de-la-metropole-de-lyon) | Métropole de Lyon | LO 2.0 | Position, essence, hauteur et diamètre des arbres (`outils/creer_arbres.py`) |
| BD TOPO, couche `troncon_de_route` | IGN | LO 2.0 | Tracé, largeur, voies et accès des rues : placement des voitures, dessin des chaussées, trottoirs et marquages (`outils/creer_rues.py`, `outils/creer_chaussees.py`) |
| BD TOPO, couche `surface_hydrographique` ([fiche](https://inspire-geoportal.ec.europa.eu/srv/api/records/IGNF_BD-TOPO)) | IGN | LO 2.0 | Tracé et altitude du Rhône, de la Saône et des plans d'eau (`lyon-vol/eau.json`) |
| [Base Adresse Nationale](https://adresse.data.gouv.fr/), service de géocodage de la [Géoplateforme](https://geoservices.ign.fr/) | IGN, DINUM | LO 2.0 | Recherche d'adresse dans le jeu, interrogée en ligne |
| [Barlow et Barlow Condensed](https://fontsource.org/fonts/barlow) | Jeremy Tribby | SIL OFL 1.1 | Textes du jeu, chargés depuis jsDelivr |
| [CesiumJS 1.148.1](https://www.npmjs.com/package/cesium/v/1.148.1) | Cesium | Apache 2.0 | Affichage de la ville |
| [Three.js 0.188.0](https://www.npmjs.com/package/three/v/0.188.0) | Auteurs de Three.js | MIT | Affichage du personnage |

Matières photographiées, licence CC0 (usage libre, sans obligation de citer), téléchargées le 31/12/2026 :

| Matière | Source | Usage |
|---|---|---|
| [asphalt_02](https://polyhaven.com/a/asphalt_02), [asphalt_04](https://polyhaven.com/a/asphalt_04) | Poly Haven | Plus utilisées : remplacées par les vraies rues de la photo aérienne |
| [gravel_floor](https://polyhaven.com/a/gravel_floor) | Poly Haven | Sol de la place Bellecour |
| [plaster_grey_04](https://polyhaven.com/a/plaster_grey_04), [sandstone_blocks_08](https://polyhaven.com/a/sandstone_blocks_08) | Poly Haven | Enduits et pierre des rez-de-chaussée |
| [clay_roof_tiles_02](https://polyhaven.com/a/clay_roof_tiles_02), [roof_slates_03](https://polyhaven.com/a/roof_slates_03) | Poly Haven | Tuiles et ardoises |
| [japanese_sycamore](https://polyhaven.com/a/japanese_sycamore) | Poly Haven | Écorce des arbres |
| [LeafSet024](https://ambientcg.com/view?id=LeafSet024), [LeafSet025](https://ambientcg.com/view?id=LeafSet025) | ambientCG | Feuilles des arbres |

Carte récente de Bellecour (rues, pistes cyclables, feux, lampadaires, mobilier) : © contributeurs [OpenStreetMap](https://www.openstreetmap.org/copyright), licence ODbL, extraite par l'API Overpass le 31/12/2026.

Pavillons de la place Bellecour : emprises de la maquette 2018, proportions et décor observés sur les photos de [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Office_du_tourisme_de_Lyon) (aucune photo reprise dans le jeu). Histoire : [LyonMag](https://www.lyonmag.com/article/154437/le-pavillon-de-bellecour-a-lyon-174-ans-d-histoire-partis-en-fumee), [Office du tourisme](https://www.visiterlyon.com/decouvrir/sites-et-monuments/sites-et-monuments-remarquables/les-pavillons-de-la-place-bellecour).

Accès techniques :

- Photomaillage : `https://data.grandlyon.com/files/grandlyon/2023/mesh/tileset.json`
- BD TOPO (service WFS) : `https://data.geopf.fr/wfs/ows`
- Bibliothèques : servies par `cdn.jsdelivr.net`

Sol de la Presqu'île : photo aérienne à 8 cm fournie avec la maquette 3D 2018 de Lyon 2e (Métropole de Lyon, LO 2.0), dont feuillage, ombres, passants et voitures ont été estompés. Aucun téléchargement ajouté.

Créés pour le projet, sans source extérieure : dessin des façades (fenêtres, enseignes, corniches, volets), balcons, lucarnes, cheminées, forme et feuillage des arbres, modèles de voitures et de lampadaires, personnage, cape, ciel, nuages, brume, vagues, pluie, reflets, éclairage du soir, son du vent.

## Repérées, pas encore utilisées

| Source | Producteur | Licence | Intérêt |
|---|---|---|---|
| [Volumes de toiture 3D 2018](https://www.data.gouv.fr/datasets/volumes-de-toiture-3d-2018-du-bati-de-la-metropole-de-lyon) | Métropole de Lyon | LO 2.0 | Volumes des toits, hauteur des façades |
| BD TOPO, couche `batiment` | IGN | LO 2.0 | Contours, hauteurs, parfois étages et matériaux |
| [Nuage de points LiDAR 2023](https://www.data.gouv.fr/datasets/nuage-de-points-lidar-2023-de-la-metropole-de-lyon) | Métropole de Lyon | LO 2.0 | Position et taille des arbres, relief |
| [Orthophotographie 2023](https://www.data.gouv.fr/datasets/orthophotographie-2023-de-la-metropole-de-lyon) | Métropole de Lyon | LO 2.0 | Sol vu du ciel à 5 cm par pixel |

## Écartée

- **Modèles 3D de la place Bellecour** (recherche du 31/12/2026) : rien d'exploitable après 2024. [« Bellecour Réaliste »](https://sketchfab.com/3d-models/bellecour-realiste-816e0026d0fb4f8fa84ddbc87aa8e193) et [« Bellecour Vide Réaliste »](https://sketchfab.com/3d-models/bellecour-vide-realiste-9069268403b742cdaf428b57ea5232e5) (2025) montrent une chambre. [« Place Bellecour, Lyon »](https://sketchfab.com/3d-models/place-bellecour-lyon-f979f8e25dbb42f280fe3e72574cce7c) (2015, CC BY) se limite à des volumes sans texture. Le photomaillage de la Métropole n'a pas de version après 2023.

- **Google Photorealistic 3D Tiles** : indisponible pour les nouveaux projets facturés dans l'Espace économique européen ([page Google](https://developers.google.com/maps/comms/eea/map-tiles)).

## Documentation consultée

- Ouverture des données de l'IGN sous LO 2.0 depuis le 01/01/2021 : [article ActuIA](https://www.actuia.com/actualite/les-donnees-publiques-de-lign-relatives-a-la-topographie-au-relief-et-a-la-visualisation-du-territoire-libres-et-gratuites/)
- Cesium for Unreal ne lit pas le glTF 1.0 du photomaillage : [forum Cesium](https://community.cesium.com/t/add-3dtiles-gltf1-0/15171)

## Mention à afficher dans le jeu

> Photomaillage 3D 2023 et maquette 3D 2018, Métropole de Lyon, Licence Ouverte 2.0. Eau : IGN BD TOPO. Rendu CesiumJS.
