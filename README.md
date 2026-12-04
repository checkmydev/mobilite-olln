# Mobilité Centre BW

Diagnostic de mobilité d'Ottignies-Louvain-la-Neuve et de sept communes voisines, construit à partir de données publiques. Chaque chiffre du site renvoie à sa source ; les valeurs issues du modèle portent la mention « estimation ».

## Contenu

- `index.html` : le site (une seule page, interface en français). Il charge `osm-data.json` et la bibliothèque Leaflet depuis cdnjs.
- `osm-data.json` : fond de carte et trafic estimé par rue, dérivés d'OpenStreetMap.
- `destinataires.md` : contacts institutionnels pour recueillir des réactions.
- `modele/` : scripts Python du modèle de trafic (numpy, scipy).
  - `fetch.sh` télécharge les données OpenStreetMap via Overpass ;
  - `traffic.py` affecte les trajets de l'heure de pointe du matin sur le réseau ;
  - `tr.py` applique les seuils par rue ; `build.py` produit `osm-data.json`.
- `video/` : scripts qui extraient le plan du quartier de Limelette pour l'animation.

Les téléchargements OpenStreetMap bruts ne sont pas versionnés : `fetch.sh` les récupère.

## Limites

Le modèle est fait pour les rues secondaires et reste un ordre de grandeur (±40 %). Un seul point de contrôle local existe (Place de l'Europe : environ 5 000 véhicules par jour constatés, 6 800 selon le modèle) et la N4 est fortement sous-estimée. Aucune valeur ne remplace un comptage.

## Données

Fond de carte © contributeurs OpenStreetMap, licence ODbL.
