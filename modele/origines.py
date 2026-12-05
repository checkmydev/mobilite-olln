# Ajoute à osm-data.json la commune d'origine du trafic de chaque rue (modèle, heure de pointe du matin).
#   cd modele && python traffic.py && python origines.py
# Pour chaque rue du site (osm-data.json, champ s), on prend les tronçons OpenStreetMap de même nom
# à moins de 2 km de son point, puis le tronçon le plus chargé (deux sens additionnés), comme pour le
# trafic affiché. Sa répartition par origine est enregistrée en pourcentages dans sx[i]["org"] :
# [[indice dans olabs, %], ...], parts d'au moins 3 %, pour les rues d'au moins 500 véhicules par jour.
# Le trafic journalier publié n'est pas modifié : seules les parts sont ajoutées.
import json, math
from collections import defaultdict
import numpy as np

E = json.load(open("roads.json"))["elements"]
z = np.load("flow.npz")
po, ew, eu, ev = z["porig"], z["ew"], z["eu"], z["ev"]
ORIG = json.load(open("dn.json"))["ORIG"]
LAB = {"Ottignies-Louvain-la-Neuve": "Ottignies-LLN", "Court-Saint-Etienne": "Court-Saint-Étienne",
       "Extérieur": "Hors des 8 communes (trafic entrant et transit)"}
olabs = [LAB.get(n, n) for n in ORIG]

D = json.load(open("../osm-data.json", encoding="utf-8"))

# répartition du tronçon le plus chargé de chaque way OpenStreetMap
by_name = defaultdict(list)
for w, x in enumerate(E):
    n = x["tags"].get("name")
    if n:
        g = x["geometry"][len(x["geometry"]) // 2]
        by_name[n].append((w, g["lat"], g["lon"]))
seg_of = defaultdict(lambda: defaultdict(lambda: np.zeros(po.shape[0])))
for e in range(len(ew)):
    w = int(ew[e])
    if w >= 0:
        seg_of[w][(min(eu[e], ev[e]), max(eu[e], ev[e]))] += po[:, e]

def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 70.6)

n_ok = 0
for i, s in enumerate(D["s"]):
    name, daily, lat, lon = s[0], s[3] * 10, s[5] / 1e5, s[6] / 1e5
    if daily < 500:
        continue
    best = None
    for w, la, lo in by_name.get(name, []):
        if km(la, lo, lat, lon) > 2:
            continue
        for v in seg_of[w].values():
            if best is None or v.sum() > best.sum():
                best = v
    if best is None or best.sum() <= 0:
        continue
    pct = best / best.sum() * 100
    org = [[int(k), int(round(pct[k]))] for k in np.argsort(-pct) if pct[k] >= 3]
    D["sx"].setdefault(str(i), {})["org"] = org
    n_ok += 1

D["olabs"] = olabs
json.dump(D, open("../osm-data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("rues avec origine :", n_ok)
lam = [i for i, s in enumerate(D["s"]) if s[0] == "Avenue Lambermont" and s[1] == 0]
for i in lam:
    print("Avenue Lambermont :", [(olabs[k], p) for k, p in D["sx"][str(i)]["org"]])
