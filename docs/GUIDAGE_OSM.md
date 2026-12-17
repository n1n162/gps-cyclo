# Guidage OSM et format GCR1

## Statut

Le branchement GPX vers OpenStreetMap et le format de guidage compact GCR1 sont implémentés côté outils et code commun. Un test de lecture d'un fichier produit par le script a été ajouté le 25 novembre 2026 (voir `docs/TESTS.md`). Les rejeux du 23 novembre sur le Mac de Nicolas ne couvraient pas cette lecture.

Depuis le 26 novembre 2026, le virage affiché par l'interface vient du guidage OSM (D22) : le simulateur charge le GCR1 avec `--guidage` et passe le virage à l'interface. Rien n'est encore relié à la position GPS en temps réel sur le matériel.

## Pipeline

1. Extraire du fichier `.osm.pbf` de la carte les voies routières proches du parcours, en JSON au format Overpass (`tools/pbf_extract_ways.py`).
2. Faire correspondre un parcours GPX au graphe routier.
3. Produire une route GeoJSON au format `GPS-CYCLO-ROUTE-1`.
4. Compacter cette route dans le format `GCR1` pour la microSD.
5. Lire ce fichier avec le lecteur C commun `core/osm_guidance.c`.

```text
GPX + JSON OSM
  -> tools/gpx_to_osm_route.py
  -> route GeoJSON GPS-CYCLO-ROUTE-1
  -> tools/route_to_gcr1.py
  -> fichier GCR1
  -> core/osm_guidance.c
```

## Scripts

| Fichier | Rôle |
|---|---|
| `tools/pbf_extract_ways.py` | Extraction, depuis un `.osm.pbf` lu avec Pyosmium, des voies routières à moins de 150 m du parcours (JSON au format Overpass), sans réseau |
| `tools/gpx_to_osm_route.py` | Calage du GPX sur un graphe OSM connecté, contrôle des sens uniques et génération des manoeuvres (sens du virage, ronds-points) |
| `tools/route_to_gcr1.py` | Conversion d'une GeoJSON GPS-CYCLO-ROUTE-1 vers GCR1 |
| `core/osm_guidance.h`, `core/osm_guidance.c` | Chargement et parcours des manoeuvres GCR1 en C |
| `tests/test_gpx_to_osm_route.py` | Droite, composants déconnectés, sens unique et distance des manoeuvres |
| `tests/test_pbf_extract_ways.py` | Extracteur sur un vrai petit fichier `.osm.pbf` fabriqué avec Pyosmium, puis chaîne complète jusqu'à la manoeuvre |
| `tests/make_gcr1_fixture.py` | Fabrique un itinéraire fictif GeoJSON pour les tests du format GCR1 |
| `tests/test_osm_guidance_file.c` | Lecture C d'un fichier produit par `route_to_gcr1.py`, champ par champ |
| `tests/test_route_to_gcr1.py` | Mise en forme binaire GCR1 |
| `tests/test_osm_guidance.c` | Lecture C d'un tampon fabriqué à la main, comptage et sélection |

## Utilisation

Pour extraire les voies proches d'un parcours (le `.osm.pbf` est celui de la carte, voir `docs/carte.md` ; un extrait régional est plus léger qu'un fichier de la France entière) :

```sh
python3 -m pip install -r requirements.txt
python3 tools/pbf_extract_ways.py --pbf region.osm.pbf --gpx sortie.gpx --out extrait.json
```

Pour obtenir une route OSM depuis un GPX :

```sh
python3 tools/gpx_to_osm_route.py sortie.gpx extrait.json --out route.geojson --allow-gaps
```

Pour produire le fichier compact :

```sh
python3 tools/route_to_gcr1.py route.geojson route.gcr1
```

Pour voir les flèches dans le simulateur :

```sh
make sim GPX=sortie.gpx GCR1=route.gcr1
```

Pour l'aperçu de l'interface sans fenêtre, copier `route.gcr1` en `tests/data/guidage.gcr1` (fichier ignoré par git), puis lancer `make ui` : `ui/app_preview.c` le charge s'il existe.

Seul `pbf_extract_ways.py` exige Pyosmium (`osmium`, dans `requirements.txt`) ; les autres scripts n'utilisent que la bibliothèque standard Python. L'ancienne chaîne Overpass (`tools/overpass_fetch.py`) a été retirée de `main` (D16) et reste consultable sous le tag `archive/chaine-overpass`.

## Appariement : ancres, coupures et annonces proches

- **Ancres.** Une ancre au plus tous les 80 m (`--spacing-m`), et un point du GPX n'est gardé que s'il est à au moins 25 m de l'ancre précédente : un GPX dense (un point tous les 5 m) ne multiplie plus les ancres. La distance de chaque ancre est mesurée le long de la trace GPX (D20).
- **Candidats.** Pour chaque ancre, au plus deux arcs par voie et par sens (le plus proche, puis un autre à au moins 15 m), 12 au total, dans un rayon de 30 m (`--max-snap-m`). Les petits segments d'une bretelle à sens unique ne cachent plus la route à deux sens voisine.
- **Coupures.** Par défaut, un réseau coupé ou absent le long du GPX est une erreur. Avec `--allow-gaps`, les ancres sans route sont ignorées et chaque coupure est signalée sur `stderr` et dans le fichier (`breaks`, `unmatched_anchors`) ; aucune manoeuvre n'est inventée à travers une coupure.
- **Annonces proches.** Les manoeuvres à moins de 25 m l'une de l'autre sont fusionnées : un carrefour découpé en plusieurs petites voies OSM ne donne qu'une annonce (le virage le plus net, avec la rue de départ de la première et la rue d'arrivée de la dernière).

## Format GCR1

Petit-boutiste :

| Décalage | Taille | Champ |
|---|---:|---|
| 0 | 4 | signature `GCR1` |
| 4 | 4 | nombre de manoeuvres (`uint32`) |

Chaque manoeuvre commence par :

| Décalage relatif | Taille | Champ |
|---|---:|---|
| 0 | 1 | type (`uint8`) |
| 1 | 4 | distance depuis le départ en mètres (`uint32`) |
| 5 | 4 | latitude en float32 |
| 9 | 4 | longitude en float32 |
| 13 | 2 | longueur du nom de départ UTF-8 (`uint16`) |
| 15 | 2 | longueur du nom d'arrivée UTF-8 (`uint16`) |
| 17 | variable | nom de départ puis nom d'arrivée |

Types du format : ligne droite, léger gauche, gauche, léger droite, droite, demi-tour (sans côté, ancien), rond-point, intersection, arrivée, demi-tour à gauche (9) et demi-tour à droite (10). `tools/gpx_to_osm_route.py` émet : léger (35 à 50 degrés), gauche ou droite (50 à 120), demi-tour avec côté (plus de 120), rond-point, et ligne droite quand seul le nom de la rue change. Il n'émet ni `intersection` ni `arrival`.

Le sens et l'angle viennent de la trace GPX (changement de cap sur 15 m de part et d'autre, comme l'ancien `core/guidance`), cherchés tous les 5 m entre deux ancres voisines là où la voie OSM change. Un rond-point (étiquette OSM `junction=roundabout` ou `circular`) donne une seule manoeuvre, à l'entrée, avec le nom de la rue de sortie. Un changement de voie sans virage ni changement de nom (voie coupée en deux dans OSM) ne donne rien.

L'interface reçoit le prochain virage par `osm_guidance_next_turn` : direction, valeur d'angle représentative (40, 90 ou 150 degrés, qui reproduit les seuils de dessin 50 et 120), rond-point, distance restante, nom de la rue à prendre. `ligne droite`, `intersection` et `arrivée` ne donnent pas de flèche.

Source de vérité du format : `tools/route_to_gcr1.py` et `tests/test_route_to_gcr1.py`. Le lecteur C s'y conforme (partie fixe de 13 octets, constante `GCR1_FIXED_SIZE`). Il lit au plus 63 octets de chaque nom et avance de la longueur annoncée dans le fichier.

## Distance d'une manoeuvre

`distance_from_start_m` est la distance cumulée le long du GPX (somme des segments, formule haversine, rayon 6 371 008,8 m), c'est-à-dire la mesure de `core/route.c` et de la position du simulateur. Sur le jeu fictif, les deux mesures donnent 66 000,04 m. Depuis le 26 novembre 2026, la valeur est la position du virage sur la trace, cherchée tous les 5 m entre deux ancres, et non la position de l'ancre. Avant, le script cumulait les longueurs des liens OSM avec un décalage d'une ancre (D20).

## Tests

```sh
make gcr1-test
make test
```

`make gcr1-test` lance :

- le lecteur C GCR1 sur un tampon fabriqué à la main ;
- le lecteur C sur un fichier produit par le script (jeu de `tests/make_gcr1_fixture.py`) ;
- le test de conversion route GeoJSON vers GCR1 ;
- les quatorze tests GPX vers route OSM (ancres, bretelles à sens unique, coupures du réseau, fusion des annonces proches) ;
- les six tests de l'extracteur PBF, sur un petit fichier `.osm.pbf` fabriqué avec Pyosmium.

Rejeux consignés dans `docs/TESTS.md`.

## Limites actuelles

- Le map-matching suppose des données OSM géométriques utilisables et des ancres à moins de 20 m par défaut dans les tests.
- Les noms sont tronqués à 63 octets lors de la conversion, sans couper un caractère UTF-8.
- Le moteur du simulateur charge au plus 512 manoeuvres (`OSM_SIM_MAX`) et signale l'erreur au-delà. Il est chargé par `sim/sim_main.c` avec `--guidage`.
- Sans GCR1 chargé, aucune flèche (pas de repli sur la géométrie). Une courbe sur la même voie OSM ne donne pas de flèche. Nom de rue et arrivée non affichés.
- Le format ne contient pas encore les arcs complets de toutes les routes ni une topologie embarquée plus riche.
- Le chargement depuis la microSD et la mise à jour avec la position GPS en temps réel n'existent pas encore (phase 2) ; le simulateur charge un fichier avec `--guidage`.
- Mesure de l'extracteur PBF (Mac de Nicolas, décembre 2026, date exacte non relevée) : 46 min 30 s sur `france-latest.osm.pbf` (5,1 Go) pour un parcours de 54 km, 850 voies gardées, un seul coeur de processeur utilisé. Un extrait régional est beaucoup plus rapide. Il affiche un message de progression toutes les minutes. Mémoire non mesurée.
- Mesure du map-matching : avant correction, 13 min 48 s sur le Mac pour 54 km (9 983 ancres), puis un échec « OSM graph is disconnected ». Après correction, 1,6 s dans le bac à sable pour 1 887 ancres, sur les mêmes fichiers.
