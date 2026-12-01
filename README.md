# Collecte de l'état des voitures Citiz

Ce dépôt interroge à intervalles réguliers les flux GBFS publiés en données ouvertes par plusieurs réseaux d'autopartage Citiz, et enregistre l'état de chaque voiture (réservée ou non). Au bout de quelques semaines, on obtient des taux de réservation par voiture, par station, par heure et par jour : un indicateur d'usage réel, à confronter aux hypothèses de demande d'un modèle d'implantation de stations.

Étude personnelle, sans lien avec Citiz.

## Réseaux suivis

| Dossier | Réseau | Source |
|---|---|---|
| `hauts-de-france` | Lille, Roubaix, Tourcoing, Villeneuve-d'Ascq, Arras, Douai… | fournisseur Citiz 16 |
| `grand-poitiers` | Grand Poitiers | fournisseur 9 |
| `la-rochelle` | Agglomération de La Rochelle | fournisseur 18 |
| `bourgogne-franche-comte` | Besançon, Dijon, Autun… | fournisseur 2 |
| `grand-est` | Strasbourg, Metz, Nancy, Mulhouse… | fournisseur 1 |
| `auvergne-rhone-alpes` | Grenoble, Saint-Étienne, Chambéry… | fournisseur 5 |
| `lyon` | Métropole de Lyon (Citiz LPA) | flux publié par la Métropole de Lyon sur data.grandlyon.com |

Pour ajouter un réseau : ouvrir sa page sur [transport.data.gouv.fr](https://transport.data.gouv.fr/datasets?q=citiz), lire le numéro dans l'adresse « Lien vers l'API » (`https://backend.citiz.fr/public/provider/<numéro>/gbfs/...`) et l'ajouter au dictionnaire `RESEAUX` de `collecte.py`. Pour un réseau publié ailleurs, on peut donner directement l'adresse de son fichier `gbfs.json`.

## Ce qui est collecté, et ce qui ne l'est pas

À chaque passage, une ligne par voiture dans `donnees/<réseau>/vehicules/<jour>.csv` :

| Colonne | Contenu |
|---|---|
| `heure` | heure de la collecte (heure de Paris) |
| `voiture`, `station` | identifiants Citiz |
| `reservee` | 1 si la voiture est réservée à ce moment (`is_reserved`) |
| `desactivee` | champ `is_disabled` du flux ; dans les Hauts-de-France, il semble fixe (il dépend de l'identifiant de la voiture) : à vérifier avant de s'en servir |
| `hors_station` | 1 si la dernière position connue est à plus de 150 m de la station |
| `dernier_signal` | date du dernier signal de la voiture |

Également :
- `donnees/<réseau>/journal.csv` : une ligne par passage (heure, date du flux, nombre de stations, de voitures, de voitures réservées) ;
- `donnees/<réseau>/stations/<jour>.json` : la liste des stations, archivée seulement quand elle change ;
- si un flux ne publie pas la liste de ses voitures (cas possible pour Lyon, dont le format n'a pas été vérifié), `donnees/<réseau>/stations_etat/<jour>.csv` à la place : une ligne par station (heure, station, voitures disponibles, station ouverte). Le message du passage l'indique : « flux sans liste de voitures ».

**Les coordonnées GPS des voitures ne sont pas conservées.** Le flux publie la dernière position des voitures en location ; en garder l'historique permettrait de reconstituer des trajets d'usagers. Seule l'indication « hors de sa station » est gardée.

## Cadre

- Les flux sont publiés sur le point d'accès national aux données de mobilité, au titre de l'article L. 1115-1 du code des transports, sous **Licence Ouverte 2.0** (vérifié pour les Hauts-de-France, La Rochelle, la Bourgogne-Franche-Comté et Lyon ; à vérifier sur la page des autres jeux) : réutilisation libre, y compris la republication, à condition de citer la source et la date de mise à jour. Mention à reprendre : *Source : Citiz, flux GBFS publiés sur transport.data.gouv.fr (Licence Ouverte 2.0), collectés du … au …*
- Le flux se met à jour toutes les 5 minutes ; la collecte l'interroge toutes les 15 (ou 30) minutes, et s'identifie auprès du serveur.

## Installation

1. Créer un dépôt vide sur GitHub (par exemple `citiz-collecte`), public ou privé.
2. Dans PowerShell, depuis le dossier décompressé :
   ```
   git init
   git add .
   git commit -m "Collecte Citiz"
   git branch -M main
   git remote add origin https://github.com/<pseudo>/citiz-collecte.git
   git push -u origin main
   ```
3. Sur GitHub, onglet **Actions** : accepter l'activation des workflows si GitHub le demande, puis **Collecte Citiz → Run workflow** pour un premier passage. Une minute plus tard, un commit « Collecte … » apparaît, avec le dossier `donnees/`.
4. La collecte tourne ensuite seule.

**Dépôt public ou privé.** Les deux fonctionnent. Public : gratuit et sans limite, collecte toutes les 15 minutes. Privé : le compte gratuit dispose de 2 000 minutes par mois, et chaque passage compte pour au moins une minute ; dans `.github/workflows/collecte.yml`, remplacer la ligne `cron` par `- cron: "7,37 * * * *"` (toutes les 30 minutes, environ 1 500 minutes par mois).

**Volume.** Environ 40 octets par voiture et par passage (6 Ko pour les Hauts-de-France et leurs 163 voitures). Avec les sept réseaux, de l'ordre de 5 à 6 Mo par jour en collecte au quart d'heure, soit 150 à 200 Mo par mois avant compression ; Git compresse fortement ce type de fichier, mais le dépôt grossit : prévoir d'arrêter la collecte, ou de retirer des réseaux, au bout de quelques mois.

**Interruptions.** GitHub peut décaler un passage de quelques minutes, voire en sauter un aux heures chargées : le fichier `journal.csv` permet de repérer les trous. Dans un dépôt public, GitHub désactive les tâches programmées après 60 jours sans activité ; les commits de la collecte devraient suffire à l'éviter, et GitHub prévient par courriel avant de le faire.

**Arrêter.** Actions → Collecte Citiz → « … » → *Disable workflow*.

## Inventaire des stations (chaque lundi)

Une seconde tâche, `inventaire.py`, dresse chaque semaine l'inventaire des stations d'autopartage publiées en données ouvertes, tous opérateurs confondus, et extrait la grille européenne de population autour de ces stations. Résultats dans `inventaires/` :

| Fichier | Contenu |
|---|---|
| `stations_france.csv` | stations de tous les flux GBFS d'autopartage du point d'accès national (transport.data.gouv.fr) ; un flux est retenu si ses véhicules sont des voitures |
| `stations_mobidata_bw.csv` | stations d'autopartage du Bade-Wurtemberg et des régions voisines (MobiData BW), plus `mobidata_bw_brut.csv` tel que publié |
| `stations_suisse.csv` | stations des opérateurs de voitures de sharedmobility.ch (dont Mobility) |
| `grille_1km.csv` | cellules de 1 km² du recensement européen 2021 situées à moins de 10 km d'une station : population, sexe, âge, actifs occupés, lieu de naissance, lieu de résidence un an avant |
| `rapport.json` | sources interrogées, flux retenus ou écartés, erreurs, effectifs |

Colonnes des fichiers de stations : `source, systeme, operateur, station_id, nom, lat, lon, capacite, voitures`.

Sources et licences : transport.data.gouv.fr (Licence Ouverte 2.0 pour la plupart des flux) ; MobiData BW (Datenlizenz Deutschland – Namensnennung 2.0) ; sharedmobility.ch, Office fédéral de l'énergie (usage libre, source à citer) ; grille : © Union européenne, Eurostat/GISCO, recensement 2021.

La tâche se lance aussi à chaque modification de `inventaire.py`, et à la main depuis l'onglet Actions (*Inventaire autopartage → Run workflow*).

## Analyses

- [`analyses/offre_multi_villes.ipynb`](analyses/offre_multi_villes.ipynb) : premier modèle de l'offre. Où les opérateurs placent-ils leurs stations (France, Allemagne du Sud-Ouest, Suisse), quelle est l'intensité d'équipement des agglomérations françaises, et combien de stations attendre dans la Communauté urbaine de Dunkerque à l'aune des agglomérations comparables. Lit `inventaires/` et `analyses/donnees/` (contours des intercommunalités, réseau de référence du projet [autopartage-cud](https://github.com/EleazarJ/autopartage-cud)). Bibliothèques : pandas, geopandas, statsmodels, scikit-learn, scipy, pyproj, matplotlib.

## Lire les données (Python)

```python
import pandas as pd
from pathlib import Path

def charger(reseau):
    morceaux = []
    for f in sorted(Path("donnees", reseau, "vehicules").glob("*.csv")):
        d = pd.read_csv(f, dtype={"voiture": str, "station": str})
        d["moment"] = pd.to_datetime(f.stem + " " + d["heure"])
        morceaux.append(d)
    return pd.concat(morceaux, ignore_index=True)

v = charger("hauts-de-france")
taux = v.groupby("station")["reservee"].mean().sort_values(ascending=False)   # taux de réservation par station
```

Une réservation n'est pas un trajet (voiture réservée pas encore prise, retour en retard) : le taux mesuré est un taux de réservation, l'indicateur que suivent les opérateurs.
