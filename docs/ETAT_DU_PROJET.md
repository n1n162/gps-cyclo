# État du projet

Dernière mise à jour : 28 novembre 2026.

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
| Guidage de virage (géométrie de la trace) | `core/guidance` | Rejoué | N'est plus utilisé par l'interface ni par les scripts depuis le 26 novembre 2026 (D19) ; fichier et test conservés, suppression à décider |
| Carte GVT1 | `core/gvt` | Rejoué | `make gvt-test` sur bac à sable Linux |
| Rendu carte | `core/mapview`, `polyfill`, `linedraw` | Rejoué | Hors matériel |
| Conversion OSM vers GVT1 | `tools/osm_to_gvt.py` | Rejoué | Données synthétiques |
| Map-matching GPX vers OSM | `tools/gpx_to_osm_route.py` | Rejoué | Sens du virage, rond-point (étiquette `junction`) et position affinée ajoutés (D19) ; 8 tests passés (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`) |
| Conversion vers GCR1 | `tools/route_to_gcr1.py` | Rejoué | Deux types de demi-tour ajoutés (9 et 10), troncature UTF-8 ; 2 tests passés (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`) |
| Lecture GCR1 | `core/osm_guidance` | Rejoué | `osm_guidance_next_turn` (flèche, angle, distance, rond-point) testée sur un tampon et sur un fichier produit par le script (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`) |
| Chargement GCR1 dans le moteur du simulateur | `sim/sim_engine`, `sim/sim_main.c` | Rejoué (moteur) | Moteur : `sim_load_osm_guidance` testée (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`). L'appel par `sim/sim_main.c` avec `--guidage` n'a pas été exécuté (SDL2 absent) |
| Guidage GCR1 dans l'interface | `ui/app.c`, `ui/app_preview.c` | Codé | Le virage vient de `ui_sample_t.turn` (guidage OSM). Aperçu sans fenêtre exécuté dans le bac à sable avec un GCR1 fictif de 43 manoeuvres : flèche et distance affichées dans la barre du haut (vérification visuelle, aucun test automatique ; seul le cas demi-tour à gauche a été regardé). `make sim` (SDL2) jamais lancé ; sans GCR1, aucune flèche |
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

Rejeu du 25 ou 26 novembre 2026, date exacte non relevée (GitHub Codespaces) :

- Machine : Linux 6.8.0-1070-azure, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commit : `22851ffd165ce1d1e18be9e0757ff8cefc5b9506`, branche `feat/true-guidance` en avance de 7 commits sur `origin`, arbre propre hors le fichier du patch non suivi
- Commande : `make test`, code retour 0, aucun échec, y compris `verify_fit.py`
- Limites : ce rejeu a eu lieu sous Linux, pas sur le Mac de Nicolas ; la CI GitHub Actions n'a pas été vérifiée ; le niveau « Rejoué » du tableau s'appuie sur ce rejeu.

Rejeu du 26 ou 27 novembre 2026, date exacte non relevée, après le guidage OSM des flèches (GitHub Codespaces) :

- Machine : Linux 6.8.0-1070-azure, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commit : `9d48e58103177bee202cc4ea6cc85c4ef7e8511b`, branche `feat/true-guidance` en avance de 13 commits sur `origin`, arbre propre
- Commande : `make clean` puis `make test`, code retour 0, aucun échec : 8 tests Python GPX vers OSM, 2 tests Python route vers GCR1, lecture d'un fichier GCR1, section « Guidage OSM (GCR1) dans le moteur », `verify_fit.py`
- Non exécuté : `ui/app.c` (compilé sans avertissement dans le bac à sable avec LVGL 9.2.2, jamais lancé), `make sim` et `make ui`, la CI GitHub Actions, toute vraie sortie
- Conséquence : les lignes du tableau concernant l'interface restent à « Codé ».

Rejeu du 28 novembre 2026 après l'aperçu de l'interface (GitHub Codespaces) :

- Machine : même Codespace que les rejeux précédents (Linux 6.8.0-1070-azure, gcc 13.3.0, Python 3.14.2) ; les versions n'ont pas été relevées de nouveau
- Commit : `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`, arbre propre (`git status --short` vide), après abandon d'une modification non commitée du titre de l'écran d'accueil
- Commande : `make clean` puis `make test`, code retour 0, aucun échec dans la sortie
- Non exécuté : `ui/app.c` et `ui/app_preview.c` (non compilés par `make test`), `make sim`, `make ui`, la CI GitHub Actions, toute vraie sortie
- Conséquence : le niveau « Rejoué » des lignes GCR1 s'appuie désormais sur ce commit ; les lignes de l'interface restent à « Codé ».

## Problèmes connus

- Sans fichier GCR1 (`--guidage` pour le simulateur, `tests/data/guidage.gcr1` pour l'aperçu `make ui`), l'interface n'affiche aucune flèche de virage : il n'y a plus de repli sur la géométrie de la trace. Le guidage n'est pas relié à la position GPS de l'appareil (phase 2).
- Un virage n'est annoncé que s'il se produit à un changement de voie OSM : une courbe sur la même voie ne donne plus de flèche, contrairement à l'ancien guidage géométrique. La qualité de la classification (seuils de 35, 50 et 120 degrés) n'est pas mesurée sur une vraie sortie. Le nom de la rue à prendre est dans le GCR1 mais non affiché ; l'arrivée n'est pas annoncée.
- Distance d'une manoeuvre GCR1 : le point de virage est cherché sur la trace GPX tous les 5 m entre deux ancres (précision de l'ordre de 5 m, non mesurée sur une vraie sortie).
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
