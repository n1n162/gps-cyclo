# Tests

Statut : mise à jour le 28 novembre 2026. Les résultats sont consignés avec la date, le commit, la machine et la commande.

## Commandes

| Commande | Ce qu'elle lance | Données personnelles |
|---|---|---|
| `make test` | Alertes, guidage, format des cols, simulateur, montées, trace et FIT | aucune |
| `make gcr1-test` | Lecteur C GCR1 (tampon et fichier produit par le script), conversion route vers GCR1, GPX vers OSM | aucune |
| `make cols-format-test` | Lecture du format `gps.csv` | aucune |
| `make gvt-test` | Carte GVT1, rendu et conversion Overpass | aucune |
| `make map-test` | Ancien format GVM1 | aucune |
| `make nommage` | Nommage avec une vraie base | `sortie.gpx`, `gps.csv` |
| `make ui` | Aperçu LVGL | `sortie.gpx` |
| `make sim GPX=...` | Simulateur interactif | GPX avec heures |
| `make clean` | Supprime les fichiers générés | aucune |

## Jeu fictif

`make test` génère `tests/data/synthetique/` : 66 km, 13 938 points à 1 Hz, cinq montées et une base de cols synthétique. Aucun fichier personnel n'est nécessaire.

## Inventaire GCR1

| Fichier | Module testé | Cible |
|---|---|---|
| `tests/test_osm_guidance.c` | `core/osm_guidance`, tampon fabriqué à la main | `make gcr1-test` |
| `tests/test_osm_guidance_file.c`, `tests/make_gcr1_fixture.py` | `core/osm_guidance` sur un fichier produit par `route_to_gcr1.py` | `make gcr1-test` |
| `tests/test_sim.c` (section GCR1) | `sim_load_osm_guidance` : 100 manoeuvres, dépassement de capacité, fichier absent | `make test` |
| `tests/test_route_to_gcr1.py` | `tools/route_to_gcr1.py` | `make gcr1-test` |
| `tests/test_gpx_to_osm_route.py` | `tools/gpx_to_osm_route.py` | `make gcr1-test` |

Voir [GUIDAGE_OSM.md](GUIDAGE_OSM.md) pour le format GCR1 et son pipeline.

## Rejeu GCR1 sur le Mac de Nicolas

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

Ces rejoues portent sur le code des outils et du lecteur C. Ils ne constituent pas une validation sur l'ESP32-S3. Ils ne couvraient pas la lecture d'un fichier produit par le script : le test C lisait un tampon fabriqué à la main, ce qui masquait le défaut B13.

## Rejeu complet après l'aperçu de l'interface, Codespaces, 28 novembre 2026

- Date : 28 novembre 2026
- Commit : `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e`, arbre propre (`git status --short` vide)
- Machine : GitHub Codespaces, même environnement que les rejeux précédents (Linux 6.8.0-1070-azure, gcc 13.3.0, Python 3.14.2) ; versions non relevées de nouveau
- Commande : `make clean` puis `make test`
- Code retour : 0, aucun échec dans la sortie
- Contrôles réussis : 8 tests Python GPX vers OSM, 2 tests Python route vers GCR1, `test_osm_guidance`, `test_osm_guidance_file`, section GCR1 de `test_sim`, `verify_fit.py`
- Non couvert : `ui/app.c`, `ui/app_preview.c`, `make ui`, `make sim`, CI GitHub Actions, vraie sortie

## Aperçu de l'interface avec le guidage OSM, bac à sable Linux, 27 novembre 2026

- Commit : aucun (modifications de `ui/app_preview.c` non commitées au moment de l'essai, sur un arbre identique à `9d48e58103177bee202cc4ea6cc85c4ef7e8511b` pour le reste)
- Machine : bac à sable Linux, gcc 13.3.0, LVGL 9.2.2 (compilé à `-O1`), Python 3.12.3, Pillow 13.0.0
- Données : parcours synthétique copié en `sortie.gpx`, `replay2.csv`, et un `guidage.gcr1` fictif de 43 manoeuvres (types en rotation, tous les 1,5 km)
- Commande : `sh ui/build_preview.sh a`
- Résultat : le guidage est chargé (43 manoeuvres) et l'interface affiche une flèche et « 196 m » à 29,8 km, pour un demi-tour à gauche prévu à 30 km (vérification visuelle, sans test automatique). Les autres types de flèche n'ont pas été regardés
- Huit contrôles du mode `a` affichent ECHEC : ils sont identiques avec la version précédente de l'interface (construite à partir du commit d'avant D19). Cause probable : ce mode attend une vraie sortie (première montée entre le km 21 et le km 36), pas le parcours synthétique
- À refaire sur un commit et sur le Mac

## Rejeu complet après le guidage OSM des flèches, Codespaces, 26 ou 27 novembre 2026

- Date : 26 ou 27 novembre 2026, date exacte non relevée
- Commit : `9d48e58103177bee202cc4ea6cc85c4ef7e8511b`, branche `feat/true-guidance`, arbre propre
- Machine : GitHub Codespaces, Linux 6.8.0-1070-azure
- Versions : gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commande : `make clean` puis `make test`
- Code retour : 0, aucun échec, aucun avertissement de compilation
- Contrôles réussis : 8 tests Python GPX vers OSM (types de virage, catégories, rond-point, distance), 2 tests Python route vers GCR1, `test_osm_guidance` (tampon de 8 manoeuvres), `test_osm_guidance_file`, section GCR1 de `test_sim`, `verify_fit.py`
- Non couvert : interface (`ui/app.c`), `make ui`, `make sim`, CI GitHub Actions, vraie sortie

## Rejeu complet sous Codespaces, 25 ou 26 novembre 2026 (avant le guidage des flèches)

- Date : 25 ou 26 novembre 2026, date exacte non relevée
- Commit : `22851ffd165ce1d1e18be9e0757ff8cefc5b9506`, branche `feat/true-guidance`, arbre propre hors le fichier du patch non suivi
- Machine : GitHub Codespaces, Linux 6.8.0-1070-azure
- Versions : gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.14.2
- Commande : `make test`
- Code retour : 0, aucun échec
- Contrôles nouveaux, tous réussis : lecture d'un fichier GCR1 produit par le script, 2 tests Python route vers GCR1, 4 tests Python GPX vers OSM, section « Guidage OSM (GCR1) dans le moteur » de `test_sim`, `verify_fit.py`
- Écarts connus : rejeu sous Linux et non sur le Mac ; installation des dépendances Python non observée ; CI GitHub Actions non vérifiée

## Contrôle des nouveaux tests de guidage par mutation, 26 novembre 2026 (bac à sable Linux)

Principe : casser volontairement le code dans une copie et vérifier qu'un test échoue.

- Python (`gpx_to_osm_route.py`) : 4 mutations (rond-point ignoré, seuil de léger modifié, demi-tour confondu avec un virage, côté inversé), toutes détectées.
- C (`osm_guidance_next_turn`) : 5 mutations. Une a survécu au premier essai (type « gauche » inversé, aucun test ne l'utilisait) : tests complétés, puis les mutations « gauche », « léger à droite » et « demi-tour à gauche » sont détectées. « Distance négative acceptée » et « type inconnu ignoré » étaient détectées dès le premier essai.
- Ces contrôles n'ont pas été rejoués sur le Mac ni sous Codespaces.

## Rejeu GCR1 dans le bac à sable Linux, 25 novembre 2026

- Machine : Ubuntu 24.04, gcc 13.3.0, Python 3.12.3 ; `garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0
- Base : branche `feat/true-guidance` à `e2f2135`, avec le patch du 25 novembre 2026. Le patch n'était pas commité : aucun commit à consigner. Le rejeu sur commit est consigné dans la section précédente.

| Commande | Avant correctif | Après correctif |
|---|---|---|
| `make test` sur `e2f2135` seul | code retour 0 (le défaut n'était pas vu) | sans objet |
| `make gcr1-test` avec `tests/test_osm_guidance_file.c` seul | échec : `osm_guidance_load` refuse le fichier | réussi |
| `python3 tests/test_gpx_to_osm_route.py` avec le test de distance seul | échec : 111,2 m annoncés, 189,8 m attendus | réussi (4 tests) |
| `make test` complet | sans objet | code retour 0 |

Mesure : `core/route.c` et la somme haversine Python donnent 66 000,04 m sur `synthetique.gpx` (13 938 points).

## Inventaire principal

| Fichier | Module | Cible |
|---|---|---|
| `test_alerts.c` | `core/alerts` | `make test` |
| `test_guidance.c` | `core/guidance` | `make test` |
| `test_cols_format.c` | `core/cols` | `make test` |
| `test_climb.c`, `test_cols.c`, `test_route.c` | Montées, cols, trace | `make test` |
| `test_sim.c` | Simulateur | `make test` |
| `test_fit.c`, `verify_fit.py` | FIT | `make test` |
| `test_gvt.c`, `test_mapview.c`, `test_polyfill.c`, `test_linedraw.c` | Carte | `make gvt-test` |
| `test_map_data.c` | Ancien GVM1 | `make map-test` |
| `test_ble.c` | BLE | aucune cible Make |

## Consigner un rejeu

Une entrée doit contenir : date, commit complet, machine ou bac à sable, versions du compilateur et de Python, commande, code retour, nombre d'échecs et éventuels écarts connus.
