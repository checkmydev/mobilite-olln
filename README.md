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
  - `traffic.py` retient aussi la commune de départ de chaque trajet ; `origines.py` ajoute ensuite à `osm-data.json` la répartition par commune d'origine du tronçon le plus chargé de chaque rue (champ `org`), sans modifier les volumes publiés. Exemple : avenue Lambermont, environ 43 % du trafic vient de Rixensart.
- `video/` : scripts qui extraient le plan du quartier de Limelette pour l'animation.
- `contexte.md` : base de connaissances du chatbot, générée par `chatbot/build.mjs` à partir des données du site.
- `supabase/` : sondage « Le trafic dans votre rue » (SQL) et relais du chatbot (Edge Function). Mise en service : [supabase/README.md](supabase/README.md).

## Chatbot et sondage

Le bouton « Poser une question » ouvre un assistant qui répond à partir des données du site et cite ses sources. Sur claude.ai, il utilise le compte Claude du visiteur ; sur le site public, il passe par l'Edge Function Supabase, qui garde la clé Anthropic côté serveur.

La page Consultation propose un sondage anonyme sur le trafic, le bruit et la sécurité dans la rue du répondant. Tant que `CFG` n'est pas renseigné dans `index.html`, le sondage reste fermé.

Les téléchargements OpenStreetMap bruts ne sont pas versionnés : `fetch.sh` les récupère.

## Limites

Le modèle est fait pour les rues secondaires et reste un ordre de grandeur (±40 %). Un seul point de contrôle local existe (Place de l'Europe : environ 5 000 véhicules par jour constatés, 6 800 selon le modèle) et la N4 est fortement sous-estimée. Aucune valeur ne remplace un comptage.

## Données

Fond de carte © contributeurs OpenStreetMap, licence ODbL.
