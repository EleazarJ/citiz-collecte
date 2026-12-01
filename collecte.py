"""Collecte périodique de l'état des voitures Citiz, à partir des flux GBFS publiés en données ouvertes
(transport.data.gouv.fr, Licence Ouverte 2.0).

À chaque passage et pour chaque réseau, une ligne par voiture est ajoutée au fichier du jour :
heure, voiture, station, réservée, désactivée, hors de sa station, dernier signal.
Les coordonnées GPS des voitures ne sont pas conservées : seule l'indication « à plus de 150 m de sa
station » l'est. La liste des stations est archivée à chaque changement.
"""
import csv
import json
import math
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# Nom du dossier : numéro du fournisseur Citiz (lu dans l'adresse « Lien vers l'API » du jeu de
# données sur transport.data.gouv.fr : https://backend.citiz.fr/public/provider/<numéro>/gbfs/...)
RESEAUX = {
    "hauts-de-france": 16,           # Lille, Roubaix, Tourcoing, Arras, Douai…
    "grand-poitiers": 9,
    "la-rochelle": 18,
    "bourgogne-franche-comte": 2,    # Besançon, Dijon, Autun…
}
BASE = os.environ.get("CITIZ_BASE", "https://backend.citiz.fr/public/provider")
VERSIONS = ("3.0", "v3.0")           # les deux chemins sont publiés selon les réseaux
SEUIL_HORS_STATION = 150             # m
DONNEES = Path(os.environ.get("CITIZ_DONNEES", "donnees"))
PARIS = ZoneInfo("Europe/Paris")
DEPOT = os.environ.get("GITHUB_REPOSITORY", "")
ENTETES = {"User-Agent": f"citiz-collecte/1.0 (etude personnelle sur l'autopartage; github.com/{DEPOT})"}
COLONNES = ["heure", "voiture", "station", "reservee", "desactivee", "hors_station", "dernier_signal"]


def lire(url, essais=3):
    for k in range(essais):
        try:
            requete = urllib.request.Request(url, headers=ENTETES)
            with urllib.request.urlopen(requete, timeout=30) as reponse:
                return json.load(reponse)
        except Exception:
            if k == essais - 1:
                raise
            time.sleep(5 * (k + 1))


def adresses(fournisseur):
    """Adresses des fichiers du réseau, lues dans gbfs.json (GBFS 3.0 ; 2.x accepté)."""
    erreur = None
    for version in VERSIONS:
        try:
            gbfs = lire(f"{BASE}/{fournisseur}/gbfs/{version}/gbfs.json")
            break
        except Exception as e:
            erreur = e
    else:
        raise erreur
    data = gbfs["data"]
    feeds = data["feeds"] if "feeds" in data else next(iter(data.values()))["feeds"]
    return {f["name"]: f["url"] for f in feeds}


def distance_m(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    return 6_371_000 * math.hypot((lon2 - lon1) * p * math.cos((lat1 + lat2) / 2 * p), (lat2 - lat1) * p)


def horodatage(valeur):
    """Date ISO à la minute, en heure de Paris (GBFS 3.0 : texte ; 2.x : secondes POSIX)."""
    if valeur in (None, ""):
        return ""
    if isinstance(valeur, (int, float)):
        return datetime.fromtimestamp(valeur, PARIS).strftime("%Y-%m-%dT%H:%M")
    try:
        return datetime.fromisoformat(str(valeur).replace("Z", "+00:00")).astimezone(PARIS).strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        return str(valeur)[:16]


def archiver_stations(dossier, stations, jour):
    """Copie de la liste des stations, seulement quand elle a changé depuis la dernière copie."""
    dossier.mkdir(parents=True, exist_ok=True)
    contenu = json.dumps(sorted(stations, key=lambda s: str(s["station_id"])), ensure_ascii=False, sort_keys=True)
    copies = sorted(dossier.glob("*.json"))
    if not copies or copies[-1].read_text(encoding="utf-8") != contenu:
        (dossier / f"{jour}.json").write_text(contenu, encoding="utf-8")


def ajouter(fichier, entetes, lignes):
    fichier.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not fichier.exists()
    with open(fichier, "a", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f)
        if nouveau:
            ecrivain.writerow(entetes)
        ecrivain.writerows(lignes)


def collecter(nom, fournisseur, maintenant):
    urls = adresses(fournisseur)
    stations = lire(urls["station_information"])["data"]["stations"]
    flux_vehicules = lire(urls["vehicle_status"])
    vehicules = flux_vehicules["data"].get("vehicles") or flux_vehicules["data"].get("bikes") or []
    position = {str(s["station_id"]): (s["lat"], s["lon"]) for s in stations}
    jour = maintenant.strftime("%Y-%m-%d")
    archiver_stations(DONNEES / nom / "stations", stations, jour)

    lignes = []
    for v in vehicules:
        station = str(v.get("station_id") or v.get("home_station_id") or "")
        hors = ""
        if station in position and v.get("lat") is not None and v.get("lon") is not None:
            hors = int(distance_m(v["lat"], v["lon"], *position[station]) > SEUIL_HORS_STATION)
        lignes.append([maintenant.strftime("%H:%M"), v.get("vehicle_id", v.get("bike_id")), station,
                       int(bool(v.get("is_reserved"))), int(bool(v.get("is_disabled"))), hors,
                       horodatage(v.get("last_reported"))])
    ajouter(DONNEES / nom / "vehicules" / f"{jour}.csv", COLONNES, lignes)
    reservees = sum(l[3] for l in lignes)
    ajouter(DONNEES / nom / "journal.csv", ["collecte", "maj_flux", "stations", "voitures", "reservees"],
            [[maintenant.isoformat(timespec="minutes"), horodatage(flux_vehicules.get("last_updated")),
              len(stations), len(lignes), reservees]])
    return len(stations), len(lignes), reservees


def main():
    maintenant = datetime.now(timezone.utc).astimezone(PARIS).replace(second=0, microsecond=0)
    echecs = 0
    for nom, fournisseur in RESEAUX.items():
        try:
            n_stations, n_voitures, n_reservees = collecter(nom, fournisseur, maintenant)
            print(f"{nom} : {n_stations} stations, {n_voitures} voitures dont {n_reservees} réservées")
        except Exception as e:
            echecs += 1
            print(f"{nom} : échec ({type(e).__name__}: {e})", file=sys.stderr)
    if echecs == len(RESEAUX):      # tout a échoué : la tâche apparaît en échec (et GitHub prévient par courriel)
        sys.exit(1)


if __name__ == "__main__":
    main()
