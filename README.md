# Branche `collecte` : état des voitures d'autopartage, au quart d'heure

Cette branche ne contient que les données écrites par la tâche « Collecte » (`scripts/collecte.py`, sur la branche `main`) : une ligne par voiture et par passage, pour chaque réseau suivi. Elle est séparée de `main` pour que le projet reste léger et que son historique ne soit pas noyé sous les commits automatiques.

Format des fichiers et conditions de réutilisation : voir le README de la branche `main` (section « Collecte de l'état des voitures »).

Récupérer les données sans la branche `main` :

```
git clone --branch collecte --single-branch https://github.com/EleazarJ/autopartage.git autopartage-collecte
```
