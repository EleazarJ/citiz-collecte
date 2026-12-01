# Autopartage en boucle : où implanter, combien prévoir, comment c'est utilisé

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/EleazarJ/autopartage/HEAD?labpath=cud%2FCUD_autopartage.ipynb)

Ce dépôt réunit trois travaux sur l'autopartage en station (« en boucle » : la voiture se prend et se rend à la même station), menés sur données ouvertes.

1. **Implanter un réseau dans la Communauté urbaine de Dunkerque** ([`cud/`](cud/)). Un notebook estime la demande au carreau de 200 m, choisit les stations par optimisation exacte parmi les emplacements de stationnement existants, mesure le prix des choix politiques (équité territoriale, desserte de la gare) et compare un réseau de référence de 35 stations à quatre scénarios. Un panneau de réglages et un éditeur cartographique permettent de tester d'autres hypothèses sans écrire de code.
2. **Comparer avec les réseaux existants** ([`inventaires/`](inventaires/), [`analyses/`](analyses/)). Une tâche hebdomadaire relève toutes les stations d'autopartage publiées en données ouvertes en France, en Allemagne du Sud-Ouest et en Suisse (environ 7 300). Un modèle de l'offre en déduit l'intensité d'équipement des agglomérations françaises et le nombre de stations qu'une agglomération comme celle de Dunkerque porterait si elle était équipée comme ses pareilles.
3. **Observer l'usage** (branche [`collecte`](../../tree/collecte)). Une tâche relève toutes les quinze minutes l'état des voitures de sept réseaux Citiz : au bout de quelques mois, des taux de réservation par station, par heure et par jour, pour confronter les hypothèses de demande à l'usage réel.

> Étude personnelle, conduite à titre d'exercice méthodologique sur des données publiques. Elle n'engage aucun opérateur d'autopartage ni aucune collectivité, et ne s'appuie sur aucune de leurs données internes.

![Réseau de référence et scénarios pour la Communauté urbaine de Dunkerque](cud/outputs/09_scenarios.png)

## Organisation

```
cud/                    notebook d'implantation pour la Communauté urbaine de Dunkerque (voir cud/README.md)
analyses/               modèle de l'offre (offre_multi_villes.ipynb), données auxiliaires, résultats relus par le notebook de la CUD
inventaires/            stations publiées par les opérateurs et grille de population, mis à jour chaque lundi
scripts/                collecte.py (état des voitures), inventaire.py (stations)
.github/workflows/      les deux tâches programmées (GitHub Actions)
requirements.txt        dépendances Python (Binder et installation locale)
```

Les données de la collecte vivent sur une branche à part, `collecte` : elles grossissent de plusieurs mégaoctets par jour, et leurs commits automatiques (un par quart d'heure) noieraient l'historique du projet. Les inventaires, hebdomadaires, restent sur `main`.

## Exécuter les notebooks

**En ligne, sans rien installer** : le bouton *launch binder* ouvre le notebook de la CUD dans un Jupyter hébergé par [mybinder.org](https://mybinder.org) ; le modèle de l'offre est dans `analyses/`. La première ouverture prend quelques minutes.

**En local** (Python 3.10 ou plus récent) :

```bash
git clone https://github.com/EleazarJ/autopartage.git
cd autopartage
python -m venv .venv
source .venv/bin/activate        # Windows (PowerShell) : .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab
```

Puis ouvrir `cud/CUD_autopartage.ipynb` ou `analyses/offre_multi_villes.ipynb`. Le notebook de la CUD lit les repères produits par celui de `analyses/` (dossier `analyses/resultats/`) : après une mise à jour des inventaires, exécuter d'abord le second, puis le premier.

**Récupérer les mises à jour.** Les tâches programmées ajoutent des commits sur GitHub (l'inventaire, chaque lundi). Pour les rapatrier dans sa copie locale : `git pull`, depuis le dossier du dépôt. Si des fichiers suivis ont été modifiés localement entre-temps (un notebook réexécuté, par exemple), Git refuse de les écraser : les enregistrer d'abord (`git add` puis `git commit`), ou mettre les modifications de côté (`git stash`, puis `git stash pop` après le `git pull`).

## Collecte de l'état des voitures (toutes les 15 minutes)

`scripts/collecte.py` interroge les flux GBFS publiés en données ouvertes par plusieurs réseaux Citiz et enregistre l'état de chaque voiture (réservée ou non), sur la branche `collecte`.

| Dossier | Réseau | Source |
|---|---|---|
| `hauts-de-france` | Lille, Roubaix, Tourcoing, Villeneuve-d'Ascq, Arras, Douai… | fournisseur Citiz 16 |
| `grand-poitiers` | Grand Poitiers | fournisseur 9 |
| `la-rochelle` | Agglomération de La Rochelle | fournisseur 18 |
| `bourgogne-franche-comte` | Besançon, Dijon, Autun… | fournisseur 2 |
| `grand-est` | Strasbourg, Metz, Nancy, Mulhouse… | fournisseur 1 |
| `auvergne-rhone-alpes` | Grenoble, Saint-Étienne, Chambéry… | fournisseur 5 |
| `lyon` | Métropole de Lyon (Citiz LPA) | flux publié par la Métropole de Lyon sur data.grandlyon.com |

Pour ajouter un réseau Citiz : ouvrir sa page sur [transport.data.gouv.fr](https://transport.data.gouv.fr/datasets?q=citiz), lire le numéro dans l'adresse « Lien vers l'API » (`https://backend.citiz.fr/public/provider/<numéro>/gbfs/...`) et l'ajouter au dictionnaire `RESEAUX` de `scripts/collecte.py`. Pour un réseau publié ailleurs, y compris d'un autre opérateur, on peut donner directement l'adresse de son fichier `gbfs.json`.

**Ce qui est collecté.** À chaque passage, une ligne par voiture dans `donnees/<réseau>/vehicules/<jour>.csv` :

| Colonne | Contenu |
|---|---|
| `heure` | heure de la collecte (heure de Paris) |
| `voiture`, `station` | identifiants de l'opérateur |
| `reservee` | 1 si la voiture est réservée à ce moment (`is_reserved`) |
| `desactivee` | champ `is_disabled` du flux ; dans les Hauts-de-France, il semble fixe (il dépend de l'identifiant de la voiture) : à vérifier avant de s'en servir |
| `hors_station` | 1 si la dernière position connue est à plus de 150 m de la station |
| `dernier_signal` | date du dernier signal de la voiture |

Également : `donnees/<réseau>/journal.csv` (une ligne par passage : heure, date du flux, nombre de stations, de voitures, de voitures réservées) ; `donnees/<réseau>/stations/<jour>.json` (la liste des stations, archivée seulement quand elle change) ; et, si un flux ne publie pas la liste de ses voitures, `donnees/<réseau>/stations_etat/<jour>.csv` à la place (une ligne par station : voitures disponibles, station ouverte).

**Ce qui ne l'est pas : les coordonnées GPS des voitures.** Le flux publie la dernière position des voitures en location ; en garder l'historique permettrait de reconstituer des trajets d'usagers. Seule l'indication « hors de sa station » est conservée.

**Récupérer les données**, sans la branche `main` :

```bash
git clone --branch collecte --single-branch https://github.com/EleazarJ/autopartage.git autopartage-collecte
cd autopartage-collecte
git pull        # plus tard, pour rapatrier les nouveaux passages
```

```python
import pandas as pd
from pathlib import Path

def charger(reseau, racine="autopartage-collecte"):
    morceaux = []
    for f in sorted(Path(racine, "donnees", reseau, "vehicules").glob("*.csv")):
        d = pd.read_csv(f, dtype={"voiture": str, "station": str})
        d["moment"] = pd.to_datetime(f.stem + " " + d["heure"])
        morceaux.append(d)
    return pd.concat(morceaux, ignore_index=True)

v = charger("hauts-de-france")
taux = v.groupby("station")["reservee"].mean().sort_values(ascending=False)   # taux de réservation par station
```

Une réservation n'est pas un trajet (voiture réservée pas encore prise, retour en retard) : le taux mesuré est un taux de réservation, l'indicateur que suivent les opérateurs.

**Fonctionnement.** La tâche « Collecte » (`.github/workflows/collecte.yml`) ne récupère de la branche `collecte` que les fichiers du jour, ajoute le passage et le pousse. GitHub peut décaler un passage de quelques minutes, voire en sauter un aux heures chargées : `journal.csv` permet de repérer les trous. Dépôt public : gratuit et sans limite. Dépôt privé : 2 000 minutes gratuites par mois, chaque passage comptant pour une minute ; remplacer alors la ligne `cron` par `- cron: "7,37 * * * *"` (toutes les 30 minutes). Volume : 5 à 6 Mo par jour pour les sept réseaux, que Git compresse fortement ; prévoir d'arrêter la collecte, ou de retirer des réseaux, au bout de quelques mois (Actions → Collecte → « … » → *Disable workflow*). Dans un dépôt public, GitHub désactive les tâches programmées après 60 jours sans activité dans le dépôt ; les commits hebdomadaires de l'inventaire devraient suffire à l'éviter, et GitHub prévient par courriel avant de le faire.

## Inventaire des stations (chaque lundi)

`scripts/inventaire.py` dresse chaque semaine l'inventaire des stations d'autopartage publiées en données ouvertes, tous opérateurs confondus, et extrait la grille européenne de population autour de ces stations. Résultats dans `inventaires/` :

| Fichier | Contenu |
|---|---|
| `stations_france.csv` | stations de tous les flux GBFS d'autopartage du point d'accès national (transport.data.gouv.fr) ; un flux est retenu si ses véhicules sont des voitures |
| `stations_mobidata_bw.csv` | stations d'autopartage du Bade-Wurtemberg et des régions voisines (MobiData BW), plus `mobidata_bw_brut.csv` tel que publié |
| `stations_suisse.csv` | stations des opérateurs de voitures de sharedmobility.ch (dont Mobility) |
| `grille_1km.csv` | cellules de 1 km² du recensement européen 2021 situées à moins de 10 km d'une station, ou dans la Communauté urbaine de Dunkerque : population, sexe, âge, actifs occupés, lieu de naissance, lieu de résidence un an avant |
| `rapport.json` | sources interrogées, flux retenus ou écartés, erreurs, effectifs |

Colonnes des fichiers de stations : `source, systeme, operateur, station_id, nom, lat, lon, capacite, voitures`. La tâche se lance aussi à chaque modification de `scripts/inventaire.py`, et à la main depuis l'onglet Actions (*Inventaire autopartage → Run workflow*).

## Sources et licences

- Flux GBFS des opérateurs, publiés sur le point d'accès national aux données de mobilité au titre de l'article L. 1115-1 du code des transports : **Licence Ouverte 2.0** pour la plupart (vérifié pour les réseaux Citiz des Hauts-de-France, de La Rochelle, de Bourgogne-Franche-Comté et de Lyon ; à vérifier sur la page des autres jeux). Réutilisation libre, y compris la republication, à condition de citer la source et la date de mise à jour. Mention à reprendre pour la collecte : *Source : Citiz, flux GBFS publiés sur transport.data.gouv.fr (Licence Ouverte 2.0), collectés du … au …*
- MobiData BW : Datenlizenz Deutschland – Namensnennung 2.0. sharedmobility.ch : Office fédéral de l'énergie, usage libre avec mention de la source.
- Grille de population : © Union européenne, Eurostat/GISCO, recensement 2021.
- Contours des intercommunalités (`analyses/donnees/`) : communes de [france-geojson](https://github.com/gregoiredavid/france-geojson), populations légales Insee via [@etalab/decoupage-administratif](https://www.npmjs.com/package/@etalab/decoupage-administratif).
- Données du notebook de la CUD (Insee, IGN, OpenStreetMap, DK'BUS, SIG de la CUD) : voir [`cud/README.md`](cud/README.md).
