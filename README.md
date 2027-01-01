# Fly Lugdunum

Voler au-dessus de Lyon et Villeurbanne, ou marcher dans les rues de la Presqu'île, à l'échelle 1:1, à la troisième personne, dans le navigateur.

![Une rue près de Bellecour un soir de pluie](captures/rue-soir-pluie.jpg)

![Le pavillon de l'office du tourisme, place Bellecour](captures/pavillon-tourisme.jpg)

![Le nord de la place : piste cyclable, couloir de bus et feux](captures/rue-nord-bellecour.jpg)

![Le carrefour du métro, un soir de pluie](captures/carrefour-nuit.jpg)

![La rue de la République et ses fils de trolleybus](captures/republique-nord.jpg)

**État : prototype.** La Presqu'île (Lyon 2e) a été redessinée : immeubles, sol, arbres et lampadaires. Il n'y a aucun véhicule. La place Bellecour, ses abords et la rue de la République vont plus loin : vraies photos de façades mises en relief, pavillons modélisés, matières photographiées. Le reste de la ville affiche le photomaillage de la Métropole.

## Jouer

**En ligne : <https://neexs.github.io/flylugdunum/>** (ordinateur avec carte graphique dédiée ; compter environ 280 Mo au premier chargement, davantage en explorant la ville)

### Sur son ordinateur

Il faut Windows, [Python 3](https://www.python.org/downloads/), Chrome ou Edge, une connexion internet et, de préférence, une carte graphique dédiée.

1. Télécharger ou cloner ce dépôt.
2. Double-cliquer sur `lyon-vol/Lancer.cmd`.

Sur un autre système : `python lyon-vol/serveur.py`, puis ouvrir <http://localhost:8421>.

| Commande | Action |
|---|---|
| V | Passer du vol à la marche, et retour |
| T | Aller à une adresse : en volant jusque-là ou par téléportation |
| Souris | Diriger |
| ZQSD | Avancer, reculer, se décaler |
| Espace / C | Monter / descendre ; à pied, Espace fait sauter |
| Maj | Accélérer, ou courir |
| 1 à 7 | Changer de lieu |
| L | Changer d'ambiance (jour, lumière dorée, heure bleue, brume, bruine, soir…) |
| B | Comparer avec l'ancien décor |
| F | Images par seconde |

## Contenu

- `lyon-vol/` : le jeu (CesiumJS et Three.js, chargés en ligne) et le décor de la Presqu'île
- `outils/` : scripts Python qui fabriquent ce décor, avec leur [mode d'emploi](outils/LISEZMOI.md)
- `donnees/` : inventaire des arbres et tracé des rues. La maquette d'origine (3,1 Go) n'est pas incluse.
- [`sources.md`](sources.md) : toutes les sources et leurs licences

## Limites connues

- La marche n'est possible que sur la Presqu'île (Lyon 2e). Les murs arrêtent le marcheur, pas encore les arbres ni le mobilier.
- La recherche d'adresse envoie le texte tapé à la Base Adresse Nationale (data.geopf.fr).
- Pas de ray tracing : les reflets ne montrent que ce qui est déjà à l'écran.
- Marquages, bordures et passages piétons sont déduits du tracé des rues : ils ne sont pas exacts partout.
- Bellecour est représentée telle qu'en 2018. Le pavillon de l'office du tourisme, détruit par un incendie le 17 octobre 2026, y est donc intact.
- Autour de Bellecour, les vitrines, leur contenu et les étages cachés sur les photos aériennes sont reconstitués.
- Hors de Bellecour, façades et balcons sont inventés ; les positions viennent des données publiques.

## Données

Photomaillage 3D 2023, maquette 3D 2018 et arbres : Métropole de Lyon. Eau et routes : IGN, BD TOPO. Données sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Mobilier, feux et pistes cyclables des quartiers refaits : © contributeurs [OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. Bitume et trottoirs : photo aérienne de la maquette 2018. Autres matières : Poly Haven et ambientCG (CC0).
