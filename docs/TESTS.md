# Tests

Statut : brouillon. Dernière mise à jour : 8 décembre 2026, fusion de `feat/ble-make-test` dans `main` par la PR #10 (`bd6e04b`).

Ce document explique comment lancer les tests et consigne chaque rejeu avec sa date, son commit et son environnement (règle de `CLAUDE.md`). Le niveau de preuve de chaque fonctionnalité est dans `docs/ETAT_DU_PROJET.md`.

## Commandes

| Commande | Ce qu'elle lance | Fichiers personnels requis |
|---|---|---|
| `make test` | Alertes, guidage, décodage BLE, format de `gps.csv`, moteur du simulateur, montées, noms de cols, trace, FIT, puis `verify_fit.py`, sur un jeu fictif généré | aucun (python3, `garmin-fit-sdk` et `fitdecode` requis, sinon arrêt à `verify_fit.py`, voir B12) |
| `make ble-test` | Décodage des trames BLE : fréquence cardiaque, contact, intervalles RR, CSC (cadence et vitesse) et puissance | aucun |
| `make gcr1-test` | Lecteur C GCR1 (tampon et fichier produit par le script), conversion route vers GCR1, GPX vers OSM | aucun (inclus dans `make test`) |
| `make cols-format-test` | Lecture du format de `gps.csv` | aucun |
| `make gvt-test` | Carte GVT1 (format, lecture, vue, remplissage, tracé de lignes) et conversion de fixtures GeoJSON synthétiques ; ne teste pas le convertisseur PBF | aucun |
| `make map-test` | Ancien format de carte GVM1 | aucun (`tests/data/fixture_overpass.geojson` est versionné) |
| `make nommage` | Nommage des montées avec une vraie base de cols | `tests/data/sortie.gpx` et `tests/data/gps.csv` |
| `make ui` | Six scénarios d'aperçu de l'interface, télécharge LVGL 9.2.2 ; charge `tests/data/guidage.gcr1` s'il existe (flèches de virage) | `tests/data/replay2.csv`, généré depuis `tests/data/sortie.gpx` |
| `make sim GPX=... [GCR1=...]` | Simulateur interactif, SDL2 requis | un GPX avec heures (voir `docs/simulateur.md`) |
| `make clean` | Supprime `build/`, `tests/data/ride*.fit`, `tests/data/replay*.csv` et `tests/data/synthetique/` | |

`make ui` et `make sim` téléchargent des dépendances ou ouvrent une fenêtre : ne les lancer qu'avec l'accord de Nicolas (`CLAUDE.md`).

## Jeu de test fictif

`make test` génère `tests/data/synthetique/` avec `tests/make_synthetique.py` (résultat identique à chaque exécution, environ 4 Mo, ignoré par Git). Aucune donnée personnelle : la position est fictive (plein Atlantique, lat 10, lon -30).

- `synthetique.gpx` : 13 938 points à 1 Hz, 66 km, 13 937 s, avec heures et fréquence cardiaque.
- `cols.csv` : base fabriquée de 7 lignes de données, dont 6 entrées chargées (la ligne de type `eau` est comptée à part, selon `docs/cols.md`).

| Montée | Détectée (km) | Nom attendu | Ce que ça vérifie |
|---|---|---|---|
| 1 | 3,4 à 10,5 | Col des Essais | col accepté |
| 2 | 17,4 à 21,0 | Montée de Marnezac | lieu à environ 440 m du sommet |
| 3 | 26,4 à 36,0 | Col de la Pierre Fictive | col accepté avec 3 m d'écart d'altitude |
| 4 | 44,4 à 47,0 | (sans nom) | col à 200 m trop haut refusé, lieu à 5 km trop loin |
| 5 | 51,4 à 58,0 | Montée des Rochettes | lieu à environ 770 m du sommet |

Pourquoi ce jeu : les anciens tests s'appuyaient sur la sortie personnelle de référence de Nicolas (environ 103 km, au moins deux montées). `test_sim` exige une sortie de plus d'une heure avec deux montées et plus de 50 km, et `test_cols` attendait sept noms de montées propres à cette sortie (voir `docs/DECISIONS.md`, D15).

## Inventaire des tests

| Fichier de `tests/` | Module testé | Lancé par | Données utilisées |
|---|---|---|---|
| `test_alerts.c` | `core/alerts` | `make test` | aucune |
| `test_guidance.c` | `core/guidance` | `make test` | aucune |
| `test_ble.c` | `core/ble_decode` | `make ble-test`, `make test` | aucune |
| `test_cols_format.c` | `core/cols` (format de `gps.csv`) | `make test`, `make cols-format-test` | aucune |
| `test_climb.c` | `core/climb`, `core/route` | `make test` | jeu fictif |
| `test_cols.c` | `core/cols` (grammaire, nommage) | `make test` | jeu fictif (`synthetique.gpx`, `cols.csv`) |
| `test_route.c` | `core/route`, `core/matcher` | `make test` | jeu fictif (`replay.csv`) |
| `test_sim.c` | `sim/sim_engine` | `make test` | jeu fictif |
| `test_osm_guidance.c` | `core/osm_guidance` sur un tampon fabriqué à la main (dont `osm_guidance_next_turn`) | `make test`, `make gcr1-test` | aucune |
| `test_osm_guidance_file.c`, `make_gcr1_fixture.py` | `core/osm_guidance` sur un fichier produit par `route_to_gcr1.py` | `make test`, `make gcr1-test` | fichier GCR1 généré |
| `test_route_to_gcr1.py`, `test_gpx_to_osm_route.py` | `tools/route_to_gcr1.py`, `tools/gpx_to_osm_route.py` | `make test`, `make gcr1-test` | données construites dans le test |
| `test_pbf_extract_ways.py` | `tools/pbf_extract_ways.py` : 6 tests sur un petit `.osm.pbf` fabriqué par Pyosmium (couloir, marge, grille, erreurs, chaîne jusqu'à la manoeuvre) | `make test`, `make gcr1-test` | PBF et GPX construits dans le test |
| `test_sim.c` (section « Guidage OSM ») | `sim_load_osm_guidance` : 100 manoeuvres, dépassement de capacité, fichier absent | `make test` | GCR1 fabriqués par `make_gcr1_fixture.py` |
| `test_fit.c`, `verify_fit.py` | `core/fit` | `make test` | jeu fictif (`replay2.csv`, le test écrit `ride*.fit`) |
| `test_gvt.c`, `test_mapview.c`, `test_polyfill.c`, `test_linedraw.c`, `verify_gvt.py` | Carte GVT1, rendu, verification sur donnees synthetiques | `make gvt-test` | données synthétiques de `make_gvt_fixture.py` |
| `test_map_data.c` | `core/map_data` (GVM1) | `make map-test` | `fixture_overpass.geojson` |
| `name_real.c` | Nommage avec la vraie base | `make nommage` | `sortie.gpx`, `gps.csv` personnels |

Scripts de préparation : `make_synthetique.py` (jeu fictif), `make_replay.py` (génère `replay.csv` et `replay2.csv` depuis un GPX) et `make_gvt_fixture.py` (données de carte synthétiques). `make_gvt_demo.py` n'est référencé par aucune règle du Makefile.

`test_route` et `test_fit` n'ont aucune assertion en C : `test_route` affiche des mesures, `test_fit` écrit les fichiers que `verify_fit.py` vérifie. `test_climb` exige seulement au moins une montée.

## Résultats consignés

### `idf.py build` sur le MacBook Air de Nicolas, 25 décembre 2026

- Commit : `72c4c95`
- Outils : ESP-IDF 5.4.5
- Commande : `idf.py build`, code retour 0
- Image : 0x48aa0 octets, 96 % de la partition libre
- La compilation utilisait un `sdkconfig` et un `partitions.csv` locaux, non versionnés.
- Second essai le même jour, sur `72c4c95` avec les modifications non commitées de `fix/config-firmware` : `idf.py -B /tmp/gps-verif -D SDKCONFIG=/tmp/gps-verif/sdkconfig build`, `sdkconfig` neuf tiré de `sdkconfig.defaults`, code retour 0, flash 16 Mo, partitions `ota_0` et `ota_1` de 8128K, image 0x48aa0 octets. Aucun essai sur la carte.

### `make test` et `make ble-test` dans GitHub Codespaces, 25 novembre 2026

- Environnement : GitHub Codespaces sous Linux. Les versions exactes de l'OS, de gcc, de Python et de Make n'ont pas été relevées.
- Commit testé : `c403a8cf9770c943f5863a6321525d811db6f2bc` (branche `feat/ble-make-test`).
- Dépendances Python : `garmin-fit-sdk` et `fitdecode` installés pendant la session afin que la vérification FIT puisse s'exécuter.
- Résultat : tous les tests affichés par `make test` et `make ble-test` ont réussi.

| Test | Résultat |
|---|---|
| Décodage BLE (`test_ble`) | Tous les cas annoncés OK : fréquence cardiaque sur mesures uint8/uint16, contact, intervalles RR, CSC, puissance, cadence, vitesse, débordements et entrées invalides |
| Format de `gps.csv` | `test_cols_format` réussi |
| Alertes | `test_alerts` : tous les tests réussis |
| Guidage | `test_guidance` réussi |
| Moteur du simulateur | `test_sim` réussi |
| Montées | `test_climb` et `test_cols` réussis |
| Trace et positionnement | `test_route` exécuté : erreur moyenne 3,0 m, 95 % des erreurs sous 7,3 m, maximum 11,2 m |
| Reprise GPS et hors parcours | Récupération après perte du signal réussie ; décalage de 120 m détecté et traité comme hors parcours |
| FIT complet et récupéré | Vérifiés par le SDK Garmin et `fitdecode`, CRC vérifié, aucune erreur de décodage |

Ce rejeu valide le décodage logiciel des trames BLE standard, pas la réception BLE réelle ni l'intégration à l'interface ou à la carte ESP32-S3. Les cibles `make gvt-test`, `make map-test`, `make ui`, `make sim` et `make nommage` ne sont pas couvertes par ce rejeu.

### `make sim` sur le Mac de Nicolas, tour du lac de Vouglan, 25 décembre 2026

- Commit : `73c4566f9f69d808d79f6910e330721e5f724316` (`main` avant la PR #14)
- Machine : MacBook Air ; versions du compilateur et de Python non relevées
- Commande : `make sim GPX=... CARTE=... COLS=... GCR1=...`, puis la même sans `GCR1` ; code retour non relevé
- Parcours : 54,1 km
- Avec GCR1 : 63 manoeuvres ; flèches correctes ; carte couvrant 100 % du parcours ; 129 cols lus ; 3 montées nommées sur 4.
- Sans GCR1 : une flèche tout droit restait affichée. Correctif fusionné par la PR #14, non revérifié à l'écran.

### `make test` complet sur le jeu fictif, bac à sable Linux, 21 novembre 2026

- Environnement : bac à sable Linux de Claude, **pas la machine de Nicolas**. Ubuntu 24.04.5 LTS, gcc 13.3.0, Python 3.12.3, GNU Make 4.3, `garmin-fit-sdk` 21.222.0, `fitdecode` 0.11.0, options `-O2 -Wall -Wextra`.
- Commit : `02def03` (branche `tests/jeu-synthetique`, avant sa fusion), clone neuf, aucun fichier personnel. Après le test, `git status` est vide : les fichiers générés sont ignorés.

| Test | Résultat |
|---|---|
| `make test` | Code retour 0, 0 avertissement de compilation, 0 échec |
| `make gcr1-test` | Lecteur C GCR1 (tampon et fichier produit par le script), conversion route vers GCR1, GPX vers OSM | aucun (inclus dans `make test`) |
| Format de `gps.csv` | 13 vérifications OK |
| Alertes | 48 lignes OK, tous les tests réussis |
| Guidage | OK |
| Moteur du simulateur | 19 lignes OK. Position sur le parcours : écart moyen 1,3 m, maximal 5,3 m (seuils 8 m et 60 m). Montées suivante et précédente OK, aller à 50 km OK |
| Noms de cols | 14 lignes OK (8 de grammaire, 1 de lecture CSV, 5 montées). 5 montées détectées, 4 nommées, 1 sans nom comme attendu |
| Montées et trace | `test_climb` : 5 montées sur 66,0 km. `test_route` : exécuté, sans assertion |
| FIT | `ride.fit` : 13 839 enregistrements, 346 433 octets. Relu par le SDK Garmin (`is_fit` vrai, intégrité vraie, 0 erreur) et par `fitdecode` (CRC vérifié) : écarts maximaux nuls sur le temps, la distance (0,00 m) et la FC, 0,10 m sur l'altitude. Récupération après coupure : 6 989 points sur 7 000 écrits, 6 989 enregistrements relus |

### `make test` complet sur le Mac de Nicolas, jeu fictif, 22 novembre 2026

- Environnement : MacBook Air de Nicolas, macOS 26.6.2, Apple clang 21.0.0, Python 3.9.6 (outils en ligne de commande d'Apple), pip 21.2.4. `garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0 ont été installés pour l'utilisateur au cours du test. Le dossier de travail contient aussi les fichiers personnels de Nicolas, que `make test` n'utilise plus.
- Premier passage, sommet de la branche `tests/jeu-synthetique` (hash non affiché dans la sortie, déduit : `4d2ffed`, code identique à `02def03`) : tout réussit jusqu'à `test_fit`, puis `verify_fit.py` s'arrête (code retour 1) sur `No module named 'garmin_fit_sdk'` : bibliothèque non installée (B12).
- Second passage, `main` à `65ad3c0` (PR #6 fusionnée), après installation des bibliothèques : les 20 dernières lignes montrent `verify_fit.py` terminé, sans erreur ni ligne d'erreur de `make`. Le code retour n'a pas été relevé (sortie redirigée vers `tail`) et le début de cette sortie n'a pas été conservé.
- Après le test, `git status --short` est vide.

| Test | Résultat |
|---|---|
| Format de `gps.csv` | 13 vérifications OK |
| Alertes | Tous les tests réussis |
| Guidage | OK |
| Moteur du simulateur | 19 lignes OK. Écart de position moyen 1,3 m, maximal 5,3 m. Montées suivante et précédente OK, aller à 50 km OK |
| Noms de cols | 14 lignes OK. 5 montées détectées, 4 nommées, 1 sans nom comme attendu |
| Montées | `test_climb` : 5 montées sur 66,0 km |
| `test_route` (sans assertion) | Scénario A : erreur de distance moyenne 3,0 m, 95 % sous 7,3 m, maximale 11,2 m. Scénario B (400 positions sautées) : la position reste figée 5 s, avec une erreur d'environ 940 m, puis se corrige (erreur de 1 m). Scénario C (décalage de 120 m) : 200 positions sur 200 détectées hors parcours |
| FIT, écriture | `ride.fit` : 13 839 enregistrements, 346 433 octets. Récupération après coupure : 6 989 points sur 7 000 écrits |
| FIT, `verify_fit.py` (second passage) | `ride.fit` : écarts maximaux nuls sur le temps, la distance (0,00 m), la FC et la cadence, 0,10 m sur l'altitude. Session : 13 937 s et 66 000,0 m comme attendu, D+ 1 493 m et D- 1 395 m comme attendu, 2 tours. Fichier récupéré : SDK Garmin `is_fit` vrai, intégrité vraie, 0 erreur de décodage, 6 989 enregistrements relus aussi par `fitdecode` (CRC vérifié), 31 859,8 m comme attendu |

Observations :

- Les valeurs déterministes sont identiques à celles du bac à sable Linux : écarts de position, nombre d'enregistrements FIT, taille du fichier, points récupérés. Seule l'heure affichée par `test_sim` change (09:50 contre 08:50), parce qu'elle suit le fuseau horaire local ; le test vérifie seulement qu'elle est inférieure à 24.
- Pour le fichier récupéré, `verify_fit.py` affiche D+ 792 m contre 794 m attendus et D- 482 m contre 483 m. Ce script n'a pas de seuil d'échec. Cause non analysée.

### `make test` sur le Mac de Nicolas, 21 novembre 2026 (avant le jeu fictif)

- Environnement : MacBook Air de Nicolas, macOS 26.6.2 (25G83), Apple clang 21.0.0. Version de Python non relevée. `main` à `44f51bc`.
- Données : `sortie.gpx` personnel (3 466 points, 17,8 km, FC présente), `gps.csv`, pas de `cols_fixture.csv`.

| Test | Résultat |
|---|---|
| Format de `gps.csv` | 13 vérifications OK |
| Alertes | Tous les tests réussis |
| Guidage | OK |
| Moteur du simulateur | **5 échecs** : chargement (3 466 points, 3 465 s), montée suivante (position 0 m, départ de la montée 1 à 410 m), montée 2 inexistante, montée précédente, aller à 50 km. `make` s'arrête (code 1) |
| Montées, noms de cols, trace, FIT | **Non exécutés** : `make` s'est arrêté avant |

Cause des 5 échecs, lue dans `tests/test_sim.c` (lignes 29 à 59) : le test exige une sortie de plus de 3 600 s, au moins deux montées dont la première démarre après 500 m, et 50 km de parcours. La sortie de Nicolas dure 3 465 s et fait 17,8 km. Ce n'est pas un défaut du code. Non confirmé en rejouant la sortie de référence.

### Autres cibles, rejeu du 20 novembre 2026 (`b1744a1`, bac à sable Linux, mêmes versions d'outils)

| Test | Commande | Résultat |
|---|---|---|
| Carte GVT1, rendu et ancienne conversion GeoJSON/Overpass (historique) | `make gvt-test` | Réussi (code retour 0), cinq verdicts de synthèse OK |
| Ancien format GVM1 | `make map-test` | Réussi (code retour 0) |
| Décodage BLE | Compilation à la main : `gcc -O2 -Wall -Wextra -Icore tests/test_ble.c core/ble_decode.c -lm` | Réussi, 35 lignes OK. À cette date, aucune règle du Makefile ne lançait ce test |
| Nommage réel, interface, simulateur | `make nommage`, `make ui`, `make sim` | **Non lancés** : fichiers personnels, téléchargement de LVGL, SDL2 et accord de Nicolas requis |

### Branche `carte-france`, rejeu du 4 décembre 2026 (dernier commit de code « main : message de taille GVT1 plus exact », bac à sable Linux, gcc 13.3.0, Python 3.12.3, Pyosmium 4.3.2)

| Test | Commande | Résultat |
|---|---|---|
| Suite principale | `make test` | Réussi (code retour 0) |
| Carte GVT1, rendu, recherche d'index national synthétique, outil d'inspection | `make gvt-test` | Réussi (code retour 0), six verdicts OK. Recherche d'index : 16 lectures au plus (48 avant le retrait des contrôles de raccord) |
| Assemblage PBF vers GVT1, emprise, erreurs de surface | `make pbf-writer-test` | Réussi (code retour 0), deux verdicts OK. Le test d'emprise échoue avec l'ancien convertisseur |
| Mémoire et comportements indéfinis | Compilation à la main avec `-fsanitize=address,undefined` de `test_gvt`, `test_mapview` et `test_gvt_index` sur `build/synthetic.gvt` | Réussi (code retour 0), aucun rapport |
| Convertisseur sur un vrai PBF minuscule (3 chemins, fabriqué avec Pyosmium) | Essai manuel, hors dépôt | Emprise `[5.6, 45.1, 5.74, 45.2]` ; l'ancien convertisseur donnait `[5.6, 45.1, 20.001, 50.001]` à cause d'un bâtiment lointain non écrit |
| Carte nationale `france.gvt` | **Non lancée ici** (fichier absent du dépôt et du bac à sable) | Voir ci-dessous |
| Interface, simulateur, build ESP-IDF, matériel | `make ui`, `make sim`, `idf.py build` | **Non lancés** : SDL2, LVGL, chaîne ESP-IDF et appareil requis |

### Carte nationale, Mac de Nicolas, 30 novembre 2026

Test de validation adapté à la carte nationale, non versionné : 1 065 454 tuiles, 37 733 329 lignes, 196 804 367 points et 22 810 496 surfaces décodés, verdict `OK carte GVT1` (chiffres de `docs/carte.md`). Commande, commit, durée et sha256 non consignés. Niveau de preuve : rejoué, traçabilité incomplète.

### Mac de Nicolas, 4 décembre 2026 (branche `carte-france` après `git am` des deux patchs de revue)

| Test | Commande | Résultat |
|---|---|---|
| Suite principale, tests de la carte, assemblage PBF | `make test`, `make gvt-test`, `make pbf-writer-test` (commit local `81b4899`, tous les commits de revue appliqués) | Réussi : trois codes retour à 0. `make gvt-test` : six verdicts OK, dont `test_gvt_index` (16 lectures au plus par recherche) et `test_inspect_gvt`. `make pbf-writer-test` : deux verdicts OK |
| Inspection de la carte nationale | `python3 tools/inspect_gvt.py france.gvt` | Réussi : index à ordre strict, bornes valides, 1 065 454 tuiles, six tuiles de plus de 65 536 octets (90 865 octets au maximum, z12/2024/1443). sha256 avant correction `ad1a39cea3bc4695fb8cbe9a3974446debb8ac07ec9ead9d56c3a228ecc76d0a` |
| Correction de l'emprise | `python3 tools/inspect_gvt.py france.gvt --patch-bbox` (confirmation donnée) | Réussi : en-tête réécrit, relu identique à l'emprise des tuiles du zoom 15 `[-5.1525879, 41.3273263, 9.8547363, 51.3168805]`. sha256 après correction `098a4a045db72dca22a9034c98ce5b2b94229c8cb099da9cd268ac85d93ee18a` |
| Simulateur avec la carte nationale | `make sim GPX=Petit_tour_du_lac_de_Vouglan.gpx COLS=gps.csv CARTE=france.gvt` | Réussi : 1 065 454 tuiles, zooms 11 à 15, 100 % du parcours (54,1 km) couvert. Recherche de tuile en mode fichier (`gvt_find_entry`). Aucune mesure de temps, aucun essai sur l'appareil |
| Aperçus de l'interface | `make ui` | **Échec**, identique sur `9280699` (avant les changements de revue) : mode `h`, sept contrôles sur huit en échec, les autres modes non lancés. Cause déduite, non corrigée : fenêtre du km 21 au km 36 écrite en dur (`ui/app_preview.c`, lignes 122 et 123) alors que `tests/data/replay2.csv` s'arrête à 17 789,56 m. Voir B13 |

### Fusion du guidage avec main et extracteur PBF, Mac de Nicolas, 10 décembre 2026

- Date : 10 décembre 2026
- Commit : `6b04396892ca3d22ce0c0de781d82635c53aa569`, branche `integration/guidage-osm` (fusion de `main` à `a0e8d54` avec la branche du guidage et l'extracteur PBF)
- Machine : le Mac des rejeux précédents, `.venv` actif ; versions non relevées de nouveau
- Commande : `make clean` puis `make test`
- Code retour : 0, aucun échec : tests BLE, 8 tests Python GPX vers OSM, 6 tests de l'extracteur PBF, 2 tests Python route vers GCR1, `test_osm_guidance_file`, section « Guidage OSM » de `test_sim`, `verify_fit.py`
- Non couvert : extracteur sur un vrai `.osm.pbf` (temps, mémoire), `make sim` et `make ui` avec un GCR1, CI GitHub Actions sur ce commit, vraie sortie

### Extracteur PBF, bac à sable Linux, 6 décembre 2026

- Date : 6 décembre 2026
- Commit : `1afc129d68358b972638510b4a94d038ff9142a8` (clone du bac à sable, fusion de `main` et de la branche du guidage)
- Machine : bac à sable Linux, gcc 13.3.0, Python 3.12.3, Pyosmium 4.3.2
- Commande : `make clean` puis `make test`, code retour 0 ; `python3 tests/test_pbf_extract_ways.py` : 6 tests réussis
- Contrôle par mutation : 8 mutations de `tools/pbf_extract_ways.py` (premier ou dernier point seul testé, voisinage de grille réduit en x ou en y, échantillonnage du parcours trop espacé, marge élargie, filtre `highway` supprimé, identifiants de points supprimés) ; deux ont survécu au premier essai, les tests ont été complétés, les huit sont détectées
- Non couvert : vrai fichier `.osm.pbf` (temps et mémoire), Mac, CI GitHub Actions après la fusion

### Guidage OSM, Mac de Nicolas, 5 décembre 2026

- Date : 5 décembre 2026
- Commit : `5ae6b4cad1b13ea5d56157cab4ee22ae62e0369e`, branche `feat/true-guidance` après `git pull` (avant la fusion avec `main`)
- Machine : MacBook Air, macOS 26.6.2 (25G83), Apple clang 21.0.0 (clang-2100.1.1.101), Python 3.9.6 dans un `.venv` ; `garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0
- Commande : `make clean` puis `make test`
- Code retour : 0, aucun échec : 8 tests Python GPX vers OSM, 2 tests Python route vers GCR1, `test_osm_guidance_file`, section « Guidage OSM » de `test_sim`, `verify_fit.py`. L'heure locale de `test_sim` suit le fuseau (09:50 contre 08:50 sous Linux)
- Non couvert : `make sim` avec un GCR1, aperçu avec `guidage.gcr1`, vraie sortie (fichier `sortie.gpx` absent lors de l'essai)

### Rejeu complet après l'aperçu de l'interface, Codespaces, 28 novembre 2026

- Date : 28 novembre 2026
- Commit : `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`, arbre propre (`git status --short` vide)
- Machine : GitHub Codespaces, même environnement que les rejeux précédents (Linux 6.8.0-1070-azure, gcc 13.3.0, Python 3.14.2) ; versions non relevées de nouveau
- Commande : `make clean` puis `make test`
- Code retour : 0, aucun échec dans la sortie
- Contrôles réussis : 8 tests Python GPX vers OSM, 2 tests Python route vers GCR1, `test_osm_guidance`, `test_osm_guidance_file`, section GCR1 de `test_sim`, `verify_fit.py`
- Non couvert : `ui/app.c`, `ui/app_preview.c`, `make ui`, `make sim`, CI GitHub Actions, vraie sortie

### Aperçu de l'interface avec le guidage OSM, bac à sable Linux, 27 novembre 2026

- Commit : aucun (modifications de `ui/app_preview.c` non commitées au moment de l'essai, sur un arbre identique à `9d48e58103177bee202cc4ea6cc85c4ef7e8511b` pour le reste)
- Machine : bac à sable Linux, gcc 13.3.0, LVGL 9.2.2 (compilé à `-O1`), Python 3.12.3, Pillow 13.0.0
- Données : parcours synthétique copié en `sortie.gpx`, `replay2.csv`, et un `guidage.gcr1` fictif de 43 manoeuvres (types en rotation, tous les 1,5 km)
- Commande : `sh ui/build_preview.sh a`
- Résultat : le guidage est chargé (43 manoeuvres) et l'interface affiche une flèche et « 196 m » à 29,8 km, pour un demi-tour à gauche prévu à 30 km (vérification visuelle, sans test automatique). Les autres types de flèche n'ont pas été regardés
- Huit contrôles du mode `a` affichent ECHEC : ils sont identiques avec la version précédente de l'interface (construite à partir du commit d'avant D22). Cause : B13, le mode `a` de `make ui` est calé sur la sortie de référence de 103 km (tronçon du km 21 au km 36), pas sur le parcours synthétique
- À refaire sur un commit et sur le Mac

### Rejeu complet après le guidage OSM des flèches, Codespaces, 26 ou 27 novembre 2026

- Date : 26 ou 27 novembre 2026, date exacte non relevée
- Commit : `9d48e58103177bee202cc4ea6cc85c4ef7e8511b`, branche `feat/true-guidance`, arbre propre
- Machine : GitHub Codespaces, Linux 6.8.0-1070-azure
- Versions : gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commande : `make clean` puis `make test`
- Code retour : 0, aucun échec, aucun avertissement de compilation
- Contrôles réussis : 8 tests Python GPX vers OSM (types de virage, catégories, rond-point, distance), 2 tests Python route vers GCR1, `test_osm_guidance` (tampon de 8 manoeuvres), `test_osm_guidance_file`, section GCR1 de `test_sim`, `verify_fit.py`
- Non couvert : interface (`ui/app.c`), `make ui`, `make sim`, CI GitHub Actions, vraie sortie

### Rejeu complet sous Codespaces, 25 ou 26 novembre 2026 (avant le guidage des flèches)

- Date : 25 ou 26 novembre 2026, date exacte non relevée
- Commit : `22851ffd165ce1d1e18be9e0757ff8cefc5b9506`, branche `feat/true-guidance`, arbre propre hors le fichier du patch non suivi
- Machine : GitHub Codespaces, Linux 6.8.0-1070-azure
- Versions : gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commande : `make test`
- Code retour : 0, aucun échec
- Contrôles nouveaux, tous réussis : lecture d'un fichier GCR1 produit par le script, 2 tests Python route vers GCR1, 4 tests Python GPX vers OSM, section « Guidage OSM (GCR1) dans le moteur » de `test_sim`, `verify_fit.py`
- Écarts connus : rejeu sous Linux et non sur le Mac ; installation des dépendances Python non observée ; CI GitHub Actions non vérifiée

### Contrôle des nouveaux tests de guidage par mutation, 26 novembre 2026 (bac à sable Linux)

Principe : casser volontairement le code dans une copie et vérifier qu'un test échoue.

- Python (`gpx_to_osm_route.py`) : 4 mutations (rond-point ignoré, seuil de léger modifié, demi-tour confondu avec un virage, côté inversé), toutes détectées.
- C (`osm_guidance_next_turn`) : 5 mutations. Une a survécu au premier essai (type « gauche » inversé, aucun test ne l'utilisait) : tests complétés, puis les mutations « gauche », « léger à droite » et « demi-tour à gauche » sont détectées. « Distance négative acceptée » et « type inconnu ignoré » étaient détectées dès le premier essai.
- Ces contrôles n'ont pas été rejoués sur le Mac ni sous Codespaces.

### Rejeu GCR1 dans le bac à sable Linux, 25 novembre 2026

- Machine : Ubuntu 24.04, gcc 13.3.0, Python 3.12.3 ; `garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0
- Base : branche `feat/true-guidance` à `e2f2135`, avec le patch du 25 novembre 2026. Le patch n'était pas commité : aucun commit à consigner. Le rejeu sur commit est consigné dans la section précédente.

| Commande | Avant correctif | Après correctif |
|---|---|---|
| `make test` sur `e2f2135` seul | code retour 0 (le défaut n'était pas vu) | sans objet |
| `make gcr1-test` avec `tests/test_osm_guidance_file.c` seul | échec : `osm_guidance_load` refuse le fichier | réussi |
| `python3 tests/test_gpx_to_osm_route.py` avec le test de distance seul | échec : 111,2 m annoncés, 189,8 m attendus | réussi (4 tests) |
| `make test` complet | sans objet | code retour 0 |

Mesure : `core/route.c` et la somme haversine Python donnent 66 000,04 m sur `synthetique.gpx` (13 938 points).

### Rejeu GCR1 sur le Mac de Nicolas

- Date : 23 novembre 2026
- Machine : MacBook Air de Nicolas, macOS 26.6.2, Apple clang 21.0.0, Python 3.9.6
- Branche : `feat/true-guidance`
- Commit initial : `876910847fe139e5cf8cec9c9957f9a20dbc67a1` pour les premiers tests
- Correctif de map-matching : `c9f5f9d37cb2010b9b6815a9ef95f64264586770`
- Documentation : `9402bf15ebee86aa9690f575313de1e56bab15f2` puis mise à jour suivante

| Commande | Résultat |
|---|---|
| `make gcr1-test` | Réussi : lecteur C OK, route vers GCR1 OK, trois tests GPX/OSM OK |
| `make test` | Réussi : suite complète du jeu fictif OK |

Ces rejoues portent sur le code des outils et du lecteur C. Ils ne constituent pas une validation sur l'ESP32-S3. Ils ne couvraient pas la lecture d'un fichier produit par le script : le test C lisait un tampon fabriqué à la main, ce qui masquait le défaut B14.

### Rejeu sur la machine de Nicolas

| Date | Commit | Machine | `make test` | `make gvt-test` | `make map-test` | Remarques |
|---|---|---|---|---|---|---|
| 21 novembre 2026 | `44f51bc` | MacBook Air, macOS 26.6.2, Apple clang 21.0.0 | arrêté à `test_sim` (5 échecs, données) | à faire | à faire | avant le jeu fictif |
| 22 novembre 2026 | `65ad3c0` | MacBook Air, macOS 26.6.2, Apple clang 21.0.0, Python 3.9.6 | réussi, `verify_fit.py` inclus après installation des bibliothèques (code retour non relevé) | à faire | à faire | jeu fictif |

### Comment consigner un rejeu

Une ligne par rejeu : date, commit complet, machine ou bac à sable, versions du compilateur et de Python, commande, code retour, nombre de lignes OK et d'échecs. Ne rien conclure d'un test qui n'a pas pu s'exécuter.

## Constats

1. Les tests étaient calés sur la sortie de référence : sur la sortie de Nicolas, `test_sim` échouait cinq fois et `test_cols` exigeait un fichier absent. Corrigé par le jeu fictif (`docs/BUGS_CONNUS.md`, B03 et B08), rejoué sur le Mac le 22 novembre 2026.
2. « Montée précédente » restait bloquée : `sim_seek_pos` se place sur le premier point à la distance demandée, jusqu'à un pas plus loin (5 à 7 m ici), et `sim_next_climb` ne tolérait que 1 m. Constaté avec un programme de contrôle jetable : la position restait à 25 907 m à chaque appui. Après correction : 43 940 m, 25 907 m, 16 946 m, 2 925 m puis 0 m. Défaut du code, présent avec n'importe quel GPX (B09, commit `e5263a7`). Test de non-régression : `test_sim` sur le Mac et sur Linux.
3. `test_cols` plantait quand ses fichiers manquaient. Il affiche maintenant un message et rend le code 1 (B02).
4. Le rejeu manuel de `test_ble` du 20 novembre réussissait, mais aucune règle du Makefile ne le lançait à cette date (B04). Depuis, une cible `make ble-test` le compile et le lance, et `make test` l'inclut.
5. `make test` s'arrête sur une trace Python brute quand `garmin-fit-sdk` ou `fitdecode` manque. Reproduit sur le Mac le 22 novembre 2026 (B12).
6. Le fichier FIT récupéré affiche un D+ de 792 m contre 794 m attendus, sans que le script échoue (voir les observations ci-dessus).
