# Tests

Statut : brouillon. Dernière mise à jour : 8 décembre 2026, fusion de `feat/ble-make-test` préparée dans la branche `integration/ble`, à partir de `main` (`8e04e2c`), pas encore fusionnée dans `main`.

Ce document explique comment lancer les tests et consigne chaque rejeu avec sa date, son commit et son environnement (règle de `CLAUDE.md`). Le niveau de preuve de chaque fonctionnalité est dans `docs/ETAT_DU_PROJET.md`.

## Commandes

| Commande | Ce qu'elle lance | Fichiers personnels requis |
|---|---|---|
| `make test` | Alertes, guidage, décodage BLE, format de `gps.csv`, moteur du simulateur, montées, noms de cols, trace, FIT, puis `verify_fit.py`, sur un jeu fictif généré | aucun (python3, `garmin-fit-sdk` et `fitdecode` requis, sinon arrêt à `verify_fit.py`, voir B12) |
| `make ble-test` | Décodage des trames BLE : fréquence cardiaque, contact, intervalles RR, CSC (cadence et vitesse) et puissance | aucun |
| `make cols-format-test` | Lecture du format de `gps.csv` | aucun |
| `make gvt-test` | Carte GVT1 (format, lecture, vue, remplissage, tracé de lignes) et conversion de fixtures GeoJSON synthétiques ; ne teste pas le convertisseur PBF | aucun |
| `make map-test` | Ancien format de carte GVM1 | aucun (`tests/data/fixture_overpass.geojson` est versionné) |
| `make nommage` | Nommage des montées avec une vraie base de cols | `tests/data/sortie.gpx` et `tests/data/gps.csv` |
| `make ui` | Six scénarios d'aperçu de l'interface, télécharge LVGL 9.2.2 | `tests/data/replay2.csv`, généré depuis `tests/data/sortie.gpx` |
| `make sim GPX=...` | Simulateur interactif, SDL2 requis | un GPX avec heures (voir `docs/simulateur.md`) |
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
| `test_fit.c`, `verify_fit.py` | `core/fit` | `make test` | jeu fictif (`replay2.csv`, le test écrit `ride*.fit`) |
| `test_gvt.c`, `test_mapview.c`, `test_polyfill.c`, `test_linedraw.c`, `verify_gvt.py` | Carte GVT1, rendu, verification sur donnees synthetiques | `make gvt-test` | données synthétiques de `make_gvt_fixture.py` |
| `test_map_data.c` | `core/map_data` (GVM1) | `make map-test` | `fixture_overpass.geojson` |
| `name_real.c` | Nommage avec la vraie base | `make nommage` | `sortie.gpx`, `gps.csv` personnels |

Scripts de préparation : `make_synthetique.py` (jeu fictif), `make_replay.py` (génère `replay.csv` et `replay2.csv` depuis un GPX) et `make_gvt_fixture.py` (données de carte synthétiques). `make_gvt_demo.py` n'est référencé par aucune règle du Makefile.

`test_route` et `test_fit` n'ont aucune assertion en C : `test_route` affiche des mesures, `test_fit` écrit les fichiers que `verify_fit.py` vérifie. `test_climb` exige seulement au moins une montée.

## Résultats consignés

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

### `make test` complet sur le jeu fictif, bac à sable Linux, 21 novembre 2026

- Environnement : bac à sable Linux de Claude, **pas la machine de Nicolas**. Ubuntu 24.04.5 LTS, gcc 13.3.0, Python 3.12.3, GNU Make 4.3, `garmin-fit-sdk` 21.222.0, `fitdecode` 0.11.0, options `-O2 -Wall -Wextra`.
- Commit : `02def03` (branche `tests/jeu-synthetique`, avant sa fusion), clone neuf, aucun fichier personnel. Après le test, `git status` est vide : les fichiers générés sont ignorés.

| Test | Résultat |
|---|---|
| `make test` | Code retour 0, 0 avertissement de compilation, 0 échec |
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
