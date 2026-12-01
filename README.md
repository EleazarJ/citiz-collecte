# Collecte de l'état des voitures Citiz

Ce dépôt interroge à intervalles réguliers les flux GBFS publiés en données ouvertes par plusieurs réseaux d'autopartage Citiz, et enregistre l'état de chaque voiture (réservée ou non). Au bout de quelques semaines, on obtient des taux de réservation par voiture, par station, par heure et par jour : un indicateur d'usage réel, à confronter aux hypothèses de demande d'un modèle d'implantation de stations.

Étude personnelle, sans lien avec Citiz.

## Réseaux suivis

| Dossier | Réseau | Fournisseur Citiz |
|---|---|---|
| `hauts-de-france` | Lille, Roubaix, Tourcoing, Villeneuve-d'Ascq, Arras, Douai… | 16 |
| `grand-poitiers` | Grand Poitiers | 9 |
| `la-rochelle` | Agglomération de La Rochelle | 18 |
| `bourgogne-franche-comte` | Besançon, Dijon, Autun… | 2 |

Pour ajouter un réseau : ouvrir sa page sur [transport.data.gouv.fr](https://transport.data.gouv.fr/datasets?q=citiz), lire le numéro dans l'adresse « Lien vers l'API » (`https://backend.citiz.fr/public/provider/<numéro>/gbfs/...`) et l'ajouter au dictionnaire `RESEAUX` de `collecte.py`.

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
- `donnees/<réseau>/stations/<jour>.json` : la liste des stations, archivée seulement quand elle change.

**Les coordonnées GPS des voitures ne sont pas conservées.** Le flux publie la dernière position des voitures en location ; en garder l'historique permettrait de reconstituer des trajets d'usagers. Seule l'indication « hors de sa station » est gardée.

## Cadre

- Les flux sont publiés par Citiz sur le point d'accès national aux données de mobilité, au titre de l'article L. 1115-1 du code des transports, sous **Licence Ouverte 2.0** : réutilisation libre, y compris la republication, à condition de citer la source et la date de mise à jour. Mention à reprendre : *Source : Citiz, flux GBFS publiés sur transport.data.gouv.fr (Licence Ouverte 2.0), collectés du … au …*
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

**Volume.** Environ 6 Ko par passage pour les Hauts-de-France (163 voitures), soit 1 à 2 Mo par jour pour les quatre réseaux en collecte au quart d'heure : quelques dizaines de Mo par mois avant compression par Git.

**Interruptions.** GitHub peut décaler un passage de quelques minutes, voire en sauter un aux heures chargées : le fichier `journal.csv` permet de repérer les trous. Dans un dépôt public, GitHub désactive les tâches programmées après 60 jours sans activité ; les commits de la collecte devraient suffire à l'éviter, et GitHub prévient par courriel avant de le faire.

**Arrêter.** Actions → Collecte Citiz → « … » → *Disable workflow*.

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
