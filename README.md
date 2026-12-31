# Lyon en vol libre

Survol de Lyon et Villeurbanne à l'échelle 1:1, à la troisième personne, dans le navigateur.

![La place Bellecour un soir de pluie](captures/bellecour-soir-pluie.jpg)

**État : prototype.** La Presqu'île (Lyon 2e) a été redessinée : immeubles, sol, arbres, voitures et lampadaires. Le reste de la ville affiche le photomaillage de la Métropole.

## Jouer

**En ligne : <https://neexs.github.io/lyon-vol-libre/>** (ordinateur avec carte graphique dédiée ; compter environ 400 Mo de téléchargement pour une première partie, surtout la ville lointaine)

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
- Le sol des rues reste flou de près.
- Façades, balcons, modèles et couleurs des voitures sont inventés ; les positions viennent des données publiques.

## Données

Photomaillage 3D 2023, maquette 3D 2018 et arbres : Métropole de Lyon. Eau et routes : IGN, BD TOPO. Données sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).
