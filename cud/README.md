# Où implanter l'autopartage dans l'agglomération dunkerquoise ?

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/EleazarJ/autopartage/HEAD?labpath=cud%2FCUD_autopartage.ipynb)

Analyse exploratoire sur données ouvertes : où placer des stations d'autopartage en boucle dans les 17 communes de la Communauté urbaine de Dunkerque (CUD), et combien en prévoir ?

> Étude personnelle, conduite à titre d'exercice méthodologique sur des données publiques. Elle n'engage aucun opérateur d'autopartage ni la Communauté urbaine de Dunkerque, et ne s'appuie sur aucune de leurs données internes.

![Réseau de référence et scénarios](outputs/09_scenarios.png)

## Ce que fait le notebook

1. **Estime la part de ménages non motorisés au carreau de 200 m.** Un modèle d'estimation sur petits domaines est ajusté sur les données carroyées Filosofi, puis calé sur le recensement à l'IRIS. Erreur hors échantillon : 4,2 points, contre 7,3 avec le taux communal.
2. **Mesure l'accessibilité à pied** sur le réseau piéton OpenStreetMap : distance aux arrêts, puis offre de bus accessible, d'après les horaires GTFS du réseau DK'BUS.
3. **Construit les sites candidats** à partir de l'inventaire du stationnement publié par le SIG de la CUD : une station ne peut occuper qu'un emplacement existant.
4. **Distingue deux demandes**, la non-motorisation « choisie » (ménages non motorisés au-dessus du seuil de pauvreté, pondérés par l'offre de bus) et la non-motorisation « subie » (ménages non motorisés pauvres), dont le poids relatif est un choix politique. Les usagers motorisés, environ un quart des usagers de l'autopartage en boucle, entrent dans le calcul du nombre de stations viables.
5. **Résout exactement un problème de couverture maximale** (programmation linéaire en nombres entiers, HiGHS via `scipy`), avec un espacement minimal, une règle d'équité territoriale et une station imposée au plus près de la gare de Dunkerque. Le coût de chaque contrainte en couverture est mesuré.
6. **Discute le nombre de stations** : rendements décroissants, seuils de viabilité selon l'adhésion et le nombre de voitures par station, emboîtement des réseaux optimaux, et repères tirés de tous les réseaux français publiés en données ouvertes (section 7.6, d'après le modèle de l'offre du dossier `../analyses/`).
7. **Teste la robustesse** du réseau par simulation : la répartition des ménages, le lien entre pauvreté et motorisation et le poids du bus sont tirés au hasard.
8. **Restitue un déploiement par phases et quatre scénarios** (section 9.2) : un lancement test de 8 stations, un réseau de 20 stations au niveau des agglomérations bien équipées, une logique d'opérateur sans règle d'équité, un réseau pensé pour une marche courte. Chacun est comparé à la référence sur les mêmes indicateurs, et évalué avec la définition de la demande de chacun des autres.
9. **Propose un panneau de réglages** (`ipywidgets`, section 9.3) pour tester d'autres hypothèses sans écrire de code, et **un éditeur de réseau** (`ipyleaflet`, section 9.4) pour déplacer, ajouter ou retirer des stations à la main, en partant de la référence ou d'un scénario ; le score est recalculé à chaque geste, et la configuration s'enregistre en GeoJSON.

Le notebook garde la trace des tâtonnements (encadrés **Journal**) : données incomplètes ou trompeuses, erreurs corrigées, méthodes abandonnées. L'annexe A récapitule ce qui a changé d'une version à l'autre.

## Principaux résultats (exécution de décembre 2026)

- Le réseau de référence (35 stations, règle d'équité des 4 000 habitants, gare de Dunkerque) couvre environ 67 % de la demande à moins de 500 m à pied, et 42 % de la population. Sur une centaine de jeux d'hypothèses tirés au hasard, le conserver plutôt que de réoptimiser coûte au plus 1,3 % de demande couverte.
- L'équité territoriale et la gare coûtent ensemble environ 4 points de demande couverte à 35 stations ; à 20 stations, la seule règle d'équité en coûte 8.
- Le nombre de stations reste un pari sur l'adhésion. Avec une voiture par station et 17 adhérents par voiture, la demande justifie environ 26 stations si 5 % des ménages non motorisés adhèrent. Équipée comme l'agglomération française médiane de taille comparable, la CUD compterait 8 stations (14 en simple proportion de la population) ; 35 stations supposent un équipement que seule Chambéry dépasse parmi ces agglomérations.
- La distance que les usagers acceptent de parcourir est l'incertitude qui pèse le plus. Le réseau pensé pour une marche courte perdrait 3 points de demande couverte si la couverture à 500 m est la bonne mesure ; le réseau de référence en perdrait 7 dans le cas inverse.

## Exécuter le notebook

**En ligne, sans rien installer** : le bouton *launch binder* ouvre le dépôt dans un Jupyter hébergé gratuitement par [mybinder.org](https://mybinder.org). La première ouverture prend quelques minutes, le temps de construire l'environnement. Ensuite, *Run → Run All Cells* : le notebook s'exécute en quelques minutes à partir des données et des résultats fournis, et le panneau de réglages devient utilisable. Une session inactive plus de 10 minutes est fermée ; rien n'y est sauvegardé.

**En local** (Python 3.10 ou plus récent), depuis la racine du dépôt :

```bash
git clone https://github.com/EleazarJ/autopartage.git
cd autopartage
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab cud/CUD_autopartage.ipynb
```

Si JupyterLab était déjà ouvert pendant l'installation, le redémarrer : la carte de l'éditeur (ipyleaflet) a besoin de son extension.

Sur GitHub, le notebook s'affiche avec ses tableaux et ses figures, mais ni le panneau, ni l'éditeur, ni les cartes interactives : celles-ci sont enregistrées dans `outputs/` (`09_carte_reseau.html`, `09_carte_scenarios.html`), à télécharger et ouvrir dans un navigateur.

## Contenu du dossier

```
CUD_autopartage.ipynb   le notebook (analyse, journal, scénarios, panneau de réglages, éditeur)
donnees_cud/            extraits des sources sur le périmètre de la CUD
cache/                  résultats intermédiaires calculés avec les paramètres de référence
outputs/                figures, cartes interactives, réseaux exportés (CSV, GeoPackage), comparaison des scénarios
configurations/         configurations ajustées à la main dans l'éditeur (GeoJSON avec score)
```

Le notebook lit aussi deux dossiers voisins, pour les repères de la section 7.6 : `../inventaires/` (stations publiées par les opérateurs, mises à jour chaque lundi) et `../analyses/resultats/` (modèle de l'offre). Sans eux, la section 7.6 est sautée et le reste s'exécute normalement.

`donnees_cud/` contient tout ce dont le notebook a besoin : contours des communes et des IRIS, motorisation des ménages (recensement 2022), carreaux Filosofi 2021, passages de bus par arrêt, arrêts DK'BUS, inventaire du stationnement de la CUD, parkings et gares OpenStreetMap, réseaux piéton et routier (allégés : seules les longueurs, vitesses et types de voie sont conservés).

`cache/` évite de refaire les calculs longs (couverture, balayage des tailles de réseau, simulations, scénarios). Chaque fichier porte une signature des paramètres qui l'ont produit : changer un paramètre relance seulement les étapes qui en dépendent.

## Reconstruire les extraits depuis les sources

Pour repartir des sources nationales, par exemple avec un millésime plus récent, vider `donnees_cud/` et `cache/`, puis placer ces fichiers dans `cud/data/` (non versionné, car trop volumineux) :

| Donnée | Source | Fichier attendu dans `data/` |
|---|---|---|
| Revenus, pauvreté et niveau de vie, carreaux de 200 m (Filosofi 2021) | [Insee](https://www.insee.fr/fr/statistiques/8735162) | `carreaux_200m_met.shp` (avec `.shx`, `.dbf`, `.prj`) ou `carreaux_200m_met.gpkg` |
| Logement 2022 à l'IRIS (recensement) | [Insee](https://www.insee.fr/fr/statistiques/8647012) | `base-ic-logement-2022….csv` |
| Contours IRIS, édition 2024 | [IGN](https://cartes.gouv.fr/catalogue/dataset/IGNF_CONTOURS-IRIS) | un `.gpkg` ou `.shp` dont le nom contient `iris` |
| Horaires DK'BUS (GTFS) | [transport.data.gouv.fr](https://transport.data.gouv.fr/datasets/offre-de-transports-reseau-dk-bus-de-la-communaute-urbaine-de-dunkerque-gtfs) | dossier `gtfs/` (`stop_times.txt`, `trips.txt`, `routes.txt`, `calendar.txt`, `calendar_dates.txt`) |
| Arrêts DK'BUS | [Open data de la CUD](https://data.dunkerque-agglo.fr/explore/dataset/gtfs_dkbus_arrets/) | `gtfs_dkbus_arrets.geojson` |

Les autres sources (communes, inventaire du stationnement, OpenStreetMap) sont téléchargées automatiquement. Deux précautions :

- **Extraire l'archive Filosofi avec 7-Zip.** L'outil intégré de Windows a tronqué le fichier `.dbf` sans message d'erreur lors de la préparation de cette étude.
- **Adapter la date de référence.** `DATE_REFERENCE` (section 1) doit tomber un jour ouvré couvert par le GTFS téléchargé.

La reconstruction complète prend 20 à 30 minutes.

## Modifier les hypothèses

- **Sans écrire de code** : le panneau de la section 9.3 part de la référence ou de l'un des scénarios, puis règle finement le nombre de stations, la règle d'équité (seuil de population, communes ajoutées), les gares desservies, les sites imposés ou exclus, le nombre de phases et leurs tailles, la fonction objectif (poids de la non-motorisation subie, part des ménages motorisés, majoration de la demande loin du bus, décroissance de la couverture avec la distance, bonus par commune desservie, poids du bus, lien entre pauvreté et motorisation), le rayon de couverture et l'espacement. Il ne relance que l'optimisation, et affiche le résultat comme le réseau de référence : tableau, phases et carte interactive, avec le réseau de référence en surimpression. Le bouton « Enregistrer » écrit la carte, les stations et les réglages dans `outputs/`.
- **À la main, station par station** : l'éditeur de la section 9.4 part des 35 stations de référence ou d'un scénario. Une station déplacée s'accroche par défaut à l'emplacement de stationnement inventorié le plus proche ; le score (demande couverte, comparée à la référence et à l'optimum de même taille) et les contrôles (équité, espacement, gare, emplacement) se mettent à jour à chaque geste. « Enregistrer » écrit `configurations/<nom>.geojson`, qui se recharge dans l'éditeur et s'ouvre dans QGIS.
- **Ajouter ou modifier un scénario** : dictionnaire `SCENARIOS_RESEAU` de la cellule de paramètres (section 1). Chaque scénario ne précise que ce qui change par rapport à la référence.
- **Pour tout le notebook** : toutes les hypothèses sont regroupées dans la cellule de paramètres (section 1).
- **Imposer ou écarter un site précis** : repérer son identifiant au survol de la couche « Sites candidats » de la carte interactive (`outputs/09_carte_reseau.html`), puis l'ajouter à `SITES_IMPOSES` ou `SITES_EXCLUS`, ou le saisir dans le panneau.

## Limites

La demande modélisée est résidentielle : elle ignore les déplacements vers l'emploi, les usagers du train (hors stations imposées aux gares), les professionnels, et ne compte les ménages motorisés que dans une variante optionnelle dont la forme est une hypothèse (paramètre μ). La répartition des ménages non motorisés à l'intérieur des IRIS est modélisée, non observée. La couverture dépend fortement de la distance de marche retenue, d'où le scénario « marche courte ». Les repères de la section 7.6 décrivent où les opérateurs ont placé des stations, pas où elles sont utilisées. Aucune donnée de coût n'est mobilisée : les seuils de viabilité sont des hypothèses de lecture, que la collecte des données d'usage (branche `collecte` du dépôt) permettra de confronter aux taux d'occupation observés. Chaque site retenu reste à valider sur le terrain. La section 10 du notebook détaille ces limites et les suites possibles, et confronte le modèle à la façon dont les implantations se décident en pratique (stationnement négocié, garanties de recettes), avec ses références.

## Sources et licences des données

Les extraits de `donnees_cud/` restent soumis aux licences de leurs sources :

- Insee (Filosofi 2021, recensement 2022) et IGN (Contours IRIS) : Licence Ouverte / Open Licence 2.0.
- OpenStreetMap (réseaux, parkings, gares) : © contributeurs OpenStreetMap, licence ODbL.
- Horaires et arrêts DK'BUS : Communauté urbaine de Dunkerque, licence ODbL.
- Inventaire du stationnement : SIG de la Communauté urbaine de Dunkerque, service WFS public.
- Repères de la section 7.6 : flux GBFS des opérateurs (transport.data.gouv.fr, Licence Ouverte 2.0 pour la plupart ; MobiData BW ; sharedmobility.ch) et recensement européen 2021 sur grille de 1 km² (© Union européenne, Eurostat/GISCO), via `../inventaires/` et `../analyses/resultats/`.
