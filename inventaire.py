"""Inventaire des stations d'autopartage (France, Bade-Wurtemberg et régions voisines, Suisse) et
extraction de la grille européenne de population 2021 (1 km², recensement) autour de ces stations.

Sorties, dans inventaires/ :
- stations_france.csv, stations_mobidata_bw.csv, stations_suisse.csv : une ligne par station ;
- grille_1km.csv : cellules de la grille situées à moins de RAYON_GRILLE m d'une station ;
- rapport.json : sources interrogées, flux retenus, erreurs, effectifs.

Sources (données ouvertes) :
- France : flux GBFS du point d'accès national transport.data.gouv.fr (Licence Ouverte 2.0 pour la plupart) ;
- Bade-Wurtemberg : MobiData BW (Datenlizenz Deutschland Namensnennung 2.0) ;
- Suisse : sharedmobility.ch, Office fédéral de l'énergie (usage libre, source à citer) ;
- grille : Eurostat, recensement 2021 sur grille de 1 km² (© Union européenne, Eurostat/GISCO).
"""
import csv
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SORTIE = Path(os.environ.get("INVENTAIRE_SORTIE", "inventaires"))
PAN_API = os.environ.get("PAN_API", "https://transport.data.gouv.fr/api/datasets")
MOBIDATA_WFS = os.environ.get(
    "MOBIDATA_WFS",
    "https://api.mobidata-bw.de/geoserver/MobiData-BW/ows?service=WFS&version=1.0.0&request=GetFeature"
    "&typeName=MobiData-BW%3Asharing_stations&CQL_FILTER=num_cars_available%3E%3D0&maxFeatures=50000&outputFormat=csv")
SHAREDMOBILITY = os.environ.get("SHAREDMOBILITY", "https://sharedmobility.ch")
GRILLES = os.environ.get("GRILLES", "https://gisco-services.ec.europa.eu/census/2021/Eurostat_Census-GRID_2021_V2.2.zip "
                                    "https://gisco-services.ec.europa.eu/census/2021/Eurostat_Census-GRID_2021_V2-0.zip").split()
RAYON_GRILLE = 10_000          # m
# Territoires sans station à couvrir aussi par la grille (lat, lon, rayon en m) : territoires étudiés
ZONES_SUPPLEMENTAIRES = {
    "Communauté urbaine de Dunkerque": (51.02, 2.30, 25_000),
}
DEPOT = os.environ.get("GITHUB_REPOSITORY", "")
ENTETES = {"User-Agent": f"inventaire-autopartage/1.0 (etude personnelle; github.com/{DEPOT})"}
COLONNES = ["source", "systeme", "operateur", "station_id", "nom", "lat", "lon", "capacite", "voitures"]
rapport = {"date": datetime.now(timezone.utc).isoformat(timespec="minutes"), "sources": {}}


def lire_octets(url, timeout=60, essais=2):
    for k in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=ENTETES), timeout=timeout) as r:
                return r.read()
        except Exception:
            if k == essais - 1:
                raise
            time.sleep(3)


def lire(url, **kw):
    return json.loads(lire_octets(url, **kw).decode("utf-8-sig"))


def flux_gbfs(url):
    """Adresses des fichiers d'un système GBFS (2.x par langue, ou 3.0)."""
    data = lire(url)["data"]
    if isinstance(data, list):
        feeds = data
    elif "feeds" in data:
        feeds = data["feeds"]
    else:
        feeds = next(iter(data.values()))["feeds"]
    return {f["name"]: f["url"] for f in feeds}


def ecrire(nom, lignes):
    SORTIE.mkdir(parents=True, exist_ok=True)
    with open(SORTIE / nom, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLONNES)
        w.writerows(sorted(lignes, key=lambda l: (str(l[1]), str(l[3]))))


def voitures_par_station(urls):
    """Nombre de voitures rattachées à chaque station, si le flux publie la liste des véhicules."""
    cle = next((k for k in ("vehicle_status", "free_bike_status") if k in urls), None)
    if not cle:
        return {}
    d = lire(urls[cle])["data"]
    return Counter(str(v.get("station_id") or v.get("home_station_id") or "") for v in (d.get("vehicles") or d.get("bikes") or []))


# --------------------------------------------------------------------- France
def france():
    jeux = lire(PAN_API, timeout=120)
    candidats = []
    for j in jeux:
        for r in j.get("resources", []):
            if str(r.get("format", "")).lower() == "gbfs":
                candidats.append((j.get("title", ""), r.get("original_url") or r.get("url")))
    lignes, retenus, ecartes, erreurs = [], [], [], {}
    for titre, url in sorted(set(candidats)):
        try:
            urls = flux_gbfs(url)
            formes = set()
            if "vehicle_types" in urls:
                types = lire(urls["vehicle_types"])["data"].get("vehicle_types", [])
                formes = {t.get("form_factor") for t in types}
            autopartage = "car" in formes or (not formes and "autopartage" in titre.lower())
            if not autopartage:
                ecartes.append(titre)
                continue
            if "station_information" not in urls:
                retenus.append({"titre": titre, "url": url, "stations": 0, "remarque": "sans stations (free-floating ?)"})
                continue
            info = lire(urls["station_information"])
            systeme = titre
            try:
                si = lire(urls["system_information"])["data"] if "system_information" in urls else {}
                systeme = si.get("system_id") or titre
                operateur = si.get("operator") or si.get("name") or ""
                if isinstance(operateur, list):
                    operateur = operateur[0].get("text", "")
            except Exception:
                operateur = ""
            n_vehicules = voitures_par_station(urls)
            stations = info["data"]["stations"]
            for s in stations:
                nom = s.get("name")
                if isinstance(nom, list):
                    nom = nom[0].get("text", "") if nom else ""
                lignes.append(["france", systeme, operateur or titre, s["station_id"], nom, s["lat"], s["lon"],
                               s.get("capacity", ""), n_vehicules.get(str(s["station_id"]), "") if n_vehicules else ""])
            retenus.append({"titre": titre, "url": url, "systeme": systeme, "stations": len(stations),
                            "voitures": sum(n_vehicules.values()) if n_vehicules else None})
        except Exception as e:
            erreurs[titre] = f"{type(e).__name__}: {e}"[:300]
    ecrire("stations_france.csv", lignes)
    rapport["sources"]["france"] = {"flux_gbfs": len(set(candidats)), "retenus": retenus,
                                    "ecartes_non_voiture": len(ecartes), "erreurs": erreurs, "stations": len(lignes)}
    return lignes


# ----------------------------------------------------- Bade-Wurtemberg (WFS)
def point(ligne):
    for cle_lat, cle_lon in (("lat", "lon"), ("latitude", "longitude"), ("y", "x")):
        if ligne.get(cle_lat) not in (None, "") and ligne.get(cle_lon) not in (None, ""):
            return float(ligne[cle_lat]), float(ligne[cle_lon])
    for valeur in ligne.values():
        m = re.match(r"\s*POINT\s*\(\s*([-\d.]+)\s+([-\d.]+)\s*\)", str(valeur or ""))
        if m:
            x, y = float(m.group(1)), float(m.group(2))
            return (y, x) if abs(x) < 30 and 40 < abs(y) < 60 else (x, y)
    return None


def mobidata_bw():
    brut = lire_octets(MOBIDATA_WFS, timeout=180).decode("utf-8-sig")
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / "mobidata_bw_brut.csv").write_text(brut, encoding="utf-8")
    lignes_brutes = list(csv.DictReader(io.StringIO(brut)))
    colonnes = list(lignes_brutes[0].keys()) if lignes_brutes else []

    def champ(l, *noms):
        return next((l[n] for n in noms if l.get(n) not in (None, "")), "")

    lignes, sans_point = [], 0
    for l in lignes_brutes:
        p = point(l)
        if not p:
            sans_point += 1
            continue
        lignes.append(["mobidata_bw", champ(l, "feed_id", "system_id", "source"), champ(l, "operator", "provider", "feed_id"),
                       champ(l, "station_id", "id", "FID"), champ(l, "name", "station_name"), p[0], p[1],
                       champ(l, "capacity"), champ(l, "num_cars_available", "num_vehicles_available")])
    ecrire("stations_mobidata_bw.csv", lignes)
    rapport["sources"]["mobidata_bw"] = {"colonnes": colonnes, "lignes": len(lignes_brutes),
                                         "sans_coordonnees": sans_point, "stations": len(lignes)}
    return lignes


# --------------------------------------------------------------------- Suisse
def suisse():
    try:
        urls = flux_gbfs(f"{SHAREDMOBILITY}/gbfs.json")
    except Exception:
        urls = {}
    url_fournisseurs = urls.get("providers", f"{SHAREDMOBILITY}/providers.json")
    url_stations = urls.get("station_information", f"{SHAREDMOBILITY}/station_information.json")
    fournisseurs = lire(url_fournisseurs)["data"]["providers"]
    voitures = {p["provider_id"]: p.get("name", "") for p in fournisseurs
                if str(p.get("vehicle_type", "")).lower() in ("car", "e-car")}
    stations = lire(url_stations, timeout=120)["data"]["stations"]
    lignes = [["suisse", s["provider_id"], voitures[s["provider_id"]], s["station_id"], s.get("name", ""),
               s["lat"], s["lon"], s.get("capacity", ""), ""]
              for s in stations if s.get("provider_id") in voitures]
    ecrire("stations_suisse.csv", lignes)
    rapport["sources"]["suisse"] = {"fournisseurs_voiture": voitures, "stations": len(lignes),
                                    "stations_tous_modes": len(stations)}
    return lignes


# ------------------------------------------------------------ Grille 2021
def grille(points):
    """Cellules de la grille 1 km² (recensement 2021) à moins de RAYON_GRILLE m d'une station."""
    import numpy as np
    import pandas as pd
    from pyproj import Transformer
    from scipy.spatial import cKDTree

    vers_laea = Transformer.from_crs(4326, 3035, always_xy=True)
    x, y = vers_laea.transform([p[1] for p in points], [p[0] for p in points])
    arbre = cKDTree(list(zip(x, y)))
    zones = []
    for nom, (lat, lon, rayon) in ZONES_SUPPLEMENTAIRES.items():
        zx, zy = vers_laea.transform(lon, lat)
        zones.append((zx, zy, rayon))
    contenu, source, erreurs = None, None, {}
    for url in GRILLES:
        try:
            contenu, source = lire_octets(url, timeout=900), url
            break
        except Exception as e:
            erreurs[url] = f"{type(e).__name__}: {e}"[:300]
    if contenu is None:
        rapport["grille"] = {"erreurs": erreurs}
        return
    archive = zipfile.ZipFile(io.BytesIO(contenu))
    membres = archive.namelist()
    info = {"source": source, "membres": membres[:50], "erreurs": erreurs}

    def morceaux():
        """La grille par blocs de lignes : Parquet si présent, sinon CSV (éventuellement zippé dans l'archive)."""
        parquets = [m for m in membres if m.lower().endswith(".parquet")]
        if parquets:
            info["fichier"] = parquets[0]
            yield pd.read_parquet(io.BytesIO(archive.read(parquets[0])))
            return
        csvs = [m for m in membres if m.lower().endswith(".csv")]
        zips = [m for m in membres if m.lower().endswith(".csv.zip")]
        if csvs:
            info["fichier"] = csvs[0]
            flux = archive.open(csvs[0])
        elif zips:
            interne = zipfile.ZipFile(io.BytesIO(archive.read(zips[0])))
            nom = next(m for m in interne.namelist() if m.lower().endswith(".csv"))
            info["fichier"] = f"{zips[0]}/{nom}"
            flux = interne.open(nom)
        else:
            raise ValueError("ni Parquet ni CSV dans l'archive")
        yield from pd.read_csv(flux, chunksize=500_000, low_memory=False)

    gardees, colonnes, ident = [], None, None
    for morceau in morceaux():
        # sans la géométrie (reconstructible depuis GRD_ID) ni les indicateurs de confidentialité (*_CI)
        colonnes = [c for c in morceau.columns if c not in ("geometry", "geom") and not c.endswith("_CI")]
        ident = next((c for c in morceau.columns if c.upper() in ("GRD_ID", "GRD_NEWID", "GRID_ID")), None)
        if ident is None:
            break
        xy = morceau[ident].astype(str).str.extract(r"N(\d+)E(\d+)").astype(float)
        valides = xy.notna().all(axis=1).to_numpy()
        distance, _ = arbre.query(list(zip(xy.loc[valides, 1] + 500, xy.loc[valides, 0] + 500)),
                                  distance_upper_bound=RAYON_GRILLE)
        proches = valides.copy()
        proches[valides] = distance <= RAYON_GRILLE
        cx, cy = (xy[1] + 500).to_numpy(), (xy[0] + 500).to_numpy()
        for zx, zy, rayon in zones:
            proches |= valides & (np.hypot(cx - zx, cy - zy) <= rayon)
        gardees.append(morceau.loc[proches, colonnes])
    rapport["grille"] = {**info, "colonnes": colonnes, "identifiant": ident,
                          "zones_supplementaires": ZONES_SUPPLEMENTAIRES}
    if gardees:
        resultat = pd.concat(gardees).sort_values(ident)
        resultat.to_csv(SORTIE / "grille_1km.csv", index=False)
        rapport["grille"]["cellules"] = len(resultat)


def main():
    points = []
    for nom, fonction in (("france", france), ("mobidata_bw", mobidata_bw), ("suisse", suisse)):
        try:
            lignes = fonction()
            points += [(float(l[5]), float(l[6])) for l in lignes]
            print(f"{nom} : {len(lignes)} stations")
        except Exception as e:
            rapport["sources"].setdefault(nom, {})["erreur"] = f"{type(e).__name__}: {e}"[:500]
            print(f"{nom} : échec ({type(e).__name__}: {e})", file=sys.stderr)
    if points:
        try:
            grille(points)
            print(f"grille : {rapport.get('grille', {}).get('cellules', 0)} cellules")
        except Exception as e:
            rapport["grille"] = {**rapport.get("grille", {}), "erreur": f"{type(e).__name__}: {e}"[:500]}
            print(f"grille : échec ({type(e).__name__}: {e})", file=sys.stderr)
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / "rapport.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=1), encoding="utf-8")
    if not points:
        sys.exit(1)


if __name__ == "__main__":
    main()
