# État du projet

Dernière mise à jour : 25 novembre 2026.

## Niveaux de preuve

- **Codé** : le code existe.
- **Test présent (non rejoué)** : un test existe mais n'a pas été exécuté dans l'environnement actuel.
- **Rejoué** : test exécuté avec succès, avec commande, date, commit et environnement consignés.
- **Validé sur matériel** : vérifié sur la carte Waveshare.

## Fonctionnalités

| Fonctionnalité | Module | Niveau actuel | Remarque |
|---|---|---|---|
| Lecture GPX en flux | `core/route` | Rejoué | Jeu fictif sur Mac et Linux |
| Positionnement sur la trace | `core/matcher` | Rejoué | Jeu fictif sur Mac et Linux |
| Détection des montées | `core/climb` | Rejoué | Cinq montées détectées sur le jeu fictif |
| Noms de montées | `core/cols` | Rejoué | Quatre montées nommées sur cinq dans le jeu fictif |
| Enregistrement FIT | `core/fit` | Rejoué | Relu par Garmin SDK et `fitdecode` |
| Alertes | `core/alerts` | Rejoué | Suite passée sur Mac |
| Guidage de virage | `core/guidance` | Rejoué | Utilisé par `ui/app.c` |
| Carte GVT1 | `core/gvt` | Rejoué | `make gvt-test` sur bac à sable Linux |
| Rendu carte | `core/mapview`, `polyfill`, `linedraw` | Rejoué | Hors matériel |
| Conversion OSM vers GVT1 | `tools/osm_to_gvt.py` | Rejoué | Données synthétiques |
| Map-matching GPX vers OSM | `tools/gpx_to_osm_route.py` | Test présent (non rejoué) | Distance des manoeuvres alignée sur la distance GPX le 25 novembre 2026, rejouée dans le bac à sable Linux seulement ; ne produit que le type `intersection` |
| Conversion vers GCR1 | `tools/route_to_gcr1.py` | Test présent (non rejoué) | Troncature UTF-8 corrigée le 25 novembre 2026, rejouée dans le bac à sable Linux seulement |
| Lecture GCR1 | `core/osm_guidance` | Test présent (non rejoué) | Désaccord d'un octet avec l'écrivain Python corrigé le 25 novembre 2026 (B13) ; test sur un vrai fichier ajouté, rejoué dans le bac à sable Linux seulement |
| Chargement GCR1 dans le moteur du simulateur | `sim/sim_engine` | Test présent (non rejoué) | `sim_load_osm_guidance` testée (100 manoeuvres, dépassement de capacité, fichier absent) ; jamais appelée par `sim/sim_main.c` (B14) |
| Guidage GCR1 dans l'interface | `ui/app.c` | Non développé | `ui/app.c` utilise `core/guidance` (géométrie de la trace) ; ni `sim/sim_main.c` ni `ui/app.c` ne lisent la manoeuvre OSM |
| Décodage BLE | `core/ble_decode` | Codé | Test présent, aucune cible Make |
| Interface LVGL | `ui/` | Codé | Aperçus PC ; matériel non validé |
| Simulateur interactif | `sim/` | Moteur rejoué | Fenêtre SDL2 non relancée sur toutes les machines |
| Projet ESP-IDF, GNSS, carte SD, BLE réel | n/a | Non développé | |

## Vérifications GCR1

Vérification du 23 novembre 2026 (Mac de Nicolas) : sa conclusion « lu par le lecteur C » n'est pas probante. Le test C lisait un tampon fabriqué à la main, presque entièrement à zéro, et non un fichier produit par `tools/route_to_gcr1.py`. Le lecteur C lisait 14 octets fixes par manoeuvre alors que l'écrivain en écrit 13 : un vrai fichier était refusé (B13).

Rejeu du 25 novembre 2026 (bac à sable Linux) :

- Machine : Ubuntu 24.04, gcc 13.3.0, Python 3.12.3
- Base : branche `feat/true-guidance` à `e2f2135`, avec le patch du 25 novembre 2026, non commité au moment du rejeu (pas de commit à consigner)
- Avant correctif : `make gcr1-test` échoue sur `tests/test_osm_guidance_file.c` (le lecteur refuse le fichier) ; `tests/test_gpx_to_osm_route.py` échoue sur le test de distance (111,2 m annoncés pour une manoeuvre située à 189,8 m)
- Après correctif : `make test` code retour 0
- À faire : rejouer sur le Mac de Nicolas, consigner le commit, puis élever les niveaux du tableau ci-dessus.

## Problèmes connus

- Le guidage GCR1 n'est chargé ni par `sim/sim_main.c` ni par l'application, et n'est pas relié à la position GPS.
- `tools/gpx_to_osm_route.py` ne produit que le type `intersection` (sans sens du virage ni arrivée), à chaque changement d'identifiant de voie OSM : une rue coupée en deux voies OSM donnerait une manoeuvre sans changement de nom (déduit de la lecture du code, non mesuré).
- Distance d'une manoeuvre GCR1 : précise à l'espacement des ancres près (80 m par défaut), car elle est datée à l'ancre où le changement de voie est constaté (lecture du code).
- Capacité du simulateur : 512 manoeuvres (`OSM_SIM_MAX`, 72 Ko), valeur choisie sans mesure sur une vraie sortie.
- `make ui` et `make nommage` exigent des fichiers personnels.
- `gvt-test`, `map-test` et `gcr1-test` restent distincts de certaines cibles historiques.
- `core/ble_decode` n'est pas lancé par une cible Make.
- `ui/app.c` reste monolithique.
- Deux `lv_conf.h` peuvent diverger.
- `requirements.txt` fixe les versions du bac à sable Linux (Python 3.12), non vérifiées sur le Mac. L'image CI `ubuntu-latest` et la version de Python ne sont pas épinglées ; le résultat des exécutions GitHub Actions n'a pas été vérifié.
- Le test FIT peut manquer de dépendances Python locales.

## Mise à jour

N'élever un niveau qu'après une preuve : test rejoué avec date, commit et environnement, ou essai sur matériel.
