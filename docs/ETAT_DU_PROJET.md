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
| Map-matching GPX vers OSM | `tools/gpx_to_osm_route.py` | Rejoué | Quatre tests passés (Codespaces Linux, 25 novembre 2026, `22851ff`, voir `docs/TESTS.md`) ; distance des manoeuvres alignée sur la distance GPX (D17) ; ne produit que le type `intersection` |
| Conversion vers GCR1 | `tools/route_to_gcr1.py` | Rejoué | Deux tests passés (Codespaces Linux, 25 novembre 2026, `22851ff`) ; troncature UTF-8 corrigée |
| Lecture GCR1 | `core/osm_guidance` | Rejoué | Lecture d'un fichier produit par le script passée (Codespaces Linux, 25 novembre 2026, `22851ff`) ; désaccord d'un octet avec l'écrivain corrigé (B13) |
| Chargement GCR1 dans le moteur du simulateur | `sim/sim_engine` | Rejoué | `sim_load_osm_guidance` testée : 100 manoeuvres, dépassement de capacité, fichier absent (Codespaces Linux, 25 novembre 2026, `22851ff`) ; jamais appelée par `sim/sim_main.c` (B14) |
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

Rejeu du 25 novembre 2026 (GitHub Codespaces) :

- Machine : Linux 6.8.0-1070-azure, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commit : `22851ffd165ce1d1e18be9e0757ff8cefc5b9506`, branche `feat/true-guidance` en avance de 7 commits sur `origin`, arbre propre hors le fichier du patch non suivi
- Commande : `make test`, code retour 0, aucun échec, y compris `verify_fit.py`
- Limites : ce rejeu a eu lieu sous Linux, pas sur le Mac de Nicolas ; la CI GitHub Actions n'a pas été vérifiée ; le niveau « Rejoué » du tableau s'appuie sur ce rejeu.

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
- `requirements.txt` fixe `garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0 (retenues sous Python 3.12 dans le bac à sable) ; `verify_fit.py` a réussi sous Python 3.14.2 (Codespaces) ; non vérifié sur le Mac. L'image CI `ubuntu-latest` et la version de Python ne sont pas épinglées ; le résultat des exécutions GitHub Actions n'a pas été vérifié.
- Le test FIT peut manquer de dépendances Python locales.

## Mise à jour

N'élever un niveau qu'après une preuve : test rejoué avec date, commit et environnement, ou essai sur matériel.
