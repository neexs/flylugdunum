# Fly Lugdunum

Survol de Lyon et Villeurbanne à l'échelle 1:1, à la troisième personne, dans le navigateur.

![Une rue près de Bellecour un soir de pluie](captures/rue-soir-pluie.jpg)

![Le pavillon de l'office du tourisme, place Bellecour](captures/pavillon-tourisme.jpg)

![Le carrefour du métro Bellecour](captures/carrefour-bellecour.jpg)

**État : prototype.** La Presqu'île (Lyon 2e) a été redessinée : immeubles, sol, arbres, voitures et lampadaires. La place Bellecour et ses abords vont plus loin : vraies photos de façades mises en relief, pavillons modélisés, matières photographiées. Le reste de la ville affiche le photomaillage de la Métropole.

## Jouer

**En ligne : <https://neexs.github.io/flylugdunum/>** (ordinateur avec carte graphique dédiée ; compter environ 250 Mo au premier chargement, davantage en explorant la ville)

### Sur son ordinateur

Il faut Windows, [Python 3](https://www.python.org/downloads/), Chrome ou Edge, une connexion internet et, de préférence, une carte graphique dédiée.

1. Télécharger ou cloner ce dépôt.
2. Double-cliquer sur `lyon-vol/Lancer.cmd`.

Sur un autre système : `python lyon-vol/serveur.py`, puis ouvrir <http://localhost:8421>.

| Commande | Action |
|---|---|
| Souris | Diriger |
| ZQSD | Avancer, reculer, se décaler |
| Espace / C | Monter / descendre |
| Maj | Accélérer |
| 1 à 6 | Changer de lieu |
| L | Changer d'ambiance (jour, soir, brume, bruine…) |
| B | Comparer avec l'ancien décor |
| F | Images par seconde |

## Contenu

- `lyon-vol/` : le jeu (CesiumJS et Three.js, chargés en ligne) et le décor de la Presqu'île
- `outils/` : scripts Python qui fabriquent ce décor, avec leur [mode d'emploi](outils/LISEZMOI.md)
- `donnees/` : inventaire des arbres et tracé des rues. La maquette d'origine (3,1 Go) n'est pas incluse.
- [`sources.md`](sources.md) : toutes les sources et leurs licences

## Limites connues

- Pas de ray tracing : les reflets ne montrent que ce qui est déjà à l'écran.
- Marquages, bordures et passages piétons sont déduits du tracé des rues : ils ne sont pas exacts partout.
- Bellecour est représentée telle qu'en 2018. Le pavillon de l'office du tourisme, détruit par un incendie le 17 octobre 2026, y est donc intact.
- Autour de Bellecour, les vitrines, leur contenu et les étages cachés sur les photos aériennes sont reconstitués.
- Façades, balcons, modèles et couleurs des voitures sont inventés ; les positions viennent des données publiques.

## Données

Photomaillage 3D 2023, maquette 3D 2018 et arbres : Métropole de Lyon. Eau et routes : IGN, BD TOPO. Données sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Matières : Poly Haven et ambientCG (CC0).
