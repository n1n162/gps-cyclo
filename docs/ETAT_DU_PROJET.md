# État du projet

Statut : brouillon. Référence : commit `ea7a114` de `main` (19 novembre 2026). L'analyse du code porte sur `1280ca9` ; les commits de `main` jusqu'à `44f51bc` ne modifient que de la documentation, le `.gitignore` et la suppression du `Modelfile`. La PR #6 (`65ad3c0`) modifie aussi `sim/sim_engine.c`, le `Makefile` et `tests/test_cols.c`.

Dernière mise à jour : 8 décembre 2026, fusion de `feat/ble-make-test` dans `main` par la PR #10 (`bd6e04b`). Les rejeux datés restent consignés dans les compléments ci-dessous.

Dernière vérification historique : 19 novembre 2026, par Claude, en lisant GitHub (commits, branches, `.gitignore`, `Makefile`, listes de fichiers). Aucun test n'avait alors été rejoué.

Complément du 20 novembre 2026 (`main` à `83d008c`) : historique des trois branches distantes, captures de `docs/captures/` et fichiers `tests/data/ride*.fit` examinés (voir `docs/DECISIONS.md`, D04). Rejeu partiel dans un bac à sable Linux (`b1744a1`).

Complément du 21 novembre 2026 : `make test` complet sur un jeu de test fictif dans un bac à sable Linux (branche `tests/jeu-synthetique`, code au commit `02def03`), et `make test` partiel sur le Mac de Nicolas (`44f51bc`, arrêté à `test_sim` sur sa propre sortie). Voir `docs/TESTS.md`.

Complément du 22 novembre 2026 : PR #6 fusionnée (`main` à `65ad3c0`). `make test` complet rejoué sur le Mac de Nicolas avec le jeu fictif, `verify_fit.py` inclus après installation des bibliothèques Python. Voir `docs/TESTS.md`.

Complément du 25 novembre 2026 : `make test` et `make ble-test` rejoués dans GitHub Codespaces sur le commit `c403a8cf9770c943f5863a6321525d811db6f2bc`. Tous les tests affichés ont réussi, après installation de `garmin-fit-sdk` et `fitdecode`. Le décodage BLE couvre notamment les mesures de fréquence cardiaque, le contact et les intervalles RR, les données CSC, la cadence, la vitesse et la puissance, ainsi que les entrées invalides et les débordements. Les tests FIT ont été validés par le SDK Garmin et `fitdecode`, avec CRC vérifié et aucune erreur de décodage. Voir le détail dans `docs/TESTS.md`. Versions exactes des outils de cet environnement non consignées. Aucun essai sur la carte Waveshare.

Complément du 8 décembre 2026 : fusion de `feat/ble-make-test` dans `main` par la PR #10 (`bd6e04b`). Un seul conflit, sur la ligne `.PHONY` du `Makefile`, résolu en conservant les cibles de `main` et en ajoutant `ble-test`. Rejeu dans GitHub Codespaces : `make ble-test` (TOUT OK), `make test`, `make gvt-test` et `make map-test` (code retour 0). Commit `450b3e0`, fusionné par la PR #10 (`bd6e04b`). Rejeu sur `main` à `bd6e04b` dans GitHub Codespaces le 8 décembre 2026 : `make ble-test` (TOUT OK), `make test`, `make gvt-test` et `make map-test` (code retour 0). Aucun essai sur la carte Waveshare.

## Niveaux de preuve

- **Codé** : le code existe.
- **Test présent (non rejoué)** : un test existe et est branché dans une cible Make. Il n'a pas été exécuté lors de l'audit.
- **Rejoué** : test exécuté avec succès, résultat consigné avec date, commit et environnement.
- **Validé sur matériel** : vérifié sur la carte Waveshare.

À ce jour, des modules sont au niveau "Rejoué" sur le jeu fictif de `make test` : dans un bac à sable Linux (21 novembre 2026), sur le Mac de Nicolas (22 novembre 2026) et dans GitHub Codespaces (25 novembre 2026, commit indiqué ci-dessus). Les alertes, le guidage et le format de `gps.csv` l'ont aussi été sur le Mac le 21 novembre 2026. Aucune fonctionnalité n'est au niveau "Validé sur matériel". L'ancien README affirmait que le code commun était "testé sur ordinateur" (octobre 2026) : cette affirmation est maintenant confirmée pour les modules ci-dessous, sauf indication contraire.

## Fonctionnalités

| Fonctionnalité | Module | Niveau actuel | Remarque |
|---|---|---|---|
| Lecture GPX en flux, pas de 10 m | `core/route` | Rejoué (jeu fictif : Mac de Nicolas, 22 novembre 2026, et bac à sable Linux, 21 novembre 2026) | `make test` : 5 montées sur 66,0 km. `test_route` n'a aucune assertion (B11) |
| Positionnement sur la trace, hors parcours | `core/matcher` | Rejoué (jeu fictif : Mac de Nicolas, 22 novembre 2026, et bac à sable Linux, 21 novembre 2026) | `test_sim` : écart moyen 1,3 m, maximal 5,3 m, panne "hors parcours" OK. Pas de test dédié |
| Détection des montées, catégories, pente | `core/climb` | Rejoué (jeu fictif : Mac de Nicolas, 22 novembre 2026, et bac à sable Linux, 21 novembre 2026) | `test_cols` exige 5 montées détectées sur le jeu fictif |
| Noms de montées | `core/cols` | Rejoué (jeu fictif : Mac de Nicolas, 22 novembre 2026, et bac à sable Linux, 21 novembre 2026) | 4 montées nommées sur 5 comme attendu. Format de `gps.csv` rejoué aussi sur le Mac le 21 novembre 2026. Recherche cassée avec le nouveau `gps.csv` (B01), non reproduite |
| Enregistrement FIT et reprise | `core/fit` | Rejoué (jeu fictif : Mac de Nicolas, 22 novembre 2026, bac à sable Linux, 21 novembre 2026, et Codespaces, 25 novembre 2026) | Bac à sable : relu par deux décodeurs indépendants, 0 erreur. Mac : écarts nuls sur `ride.fit`, fichier récupéré sans erreur de décodage. D+ du fichier récupéré : 792 m contre 794 m attendus. Codespaces, 25 novembre : relu par le SDK Garmin et `fitdecode`, CRC vérifié, aucune erreur de décodage. Aucun essai avec un appareil réel |
| Alertes | `core/alerts` | Rejoué (Mac de Nicolas, 21 et 22 novembre 2026, et bac à sable Linux, 21 novembre 2026) | 48 vérifications OK |
| Guidage de virage | `core/guidance` | Rejoué (Mac de Nicolas, 21 et 22 novembre 2026, et bac à sable Linux, 21 novembre 2026) | `test_guidance` OK. Utilisé par `ui/app.c`. N'est plus utilisé par l'interface ni par les scripts depuis le 26 novembre 2026 (D22) ; fichier et test conservés, suppression à décider |
| Map-matching GPX vers OSM | `tools/gpx_to_osm_route.py` | Rejoué | Sens du virage, rond-point (étiquette `junction`) et position affinée ajoutés (D22) ; 8 tests passés (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e` ; Mac de Nicolas, 5 décembre 2026 (`5ae6b4cad1b13ea5d56157cab4ee22ae62e0369e`) puis 10 décembre 2026 (`6b04396892ca3d22ce0c0de781d82635c53aa569`)) |
| Conversion vers GCR1 | `tools/route_to_gcr1.py` | Rejoué | Deux types de demi-tour ajoutés (9 et 10), troncature UTF-8 ; 2 tests passés (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e` ; Mac de Nicolas, 5 décembre 2026 (`5ae6b4cad1b13ea5d56157cab4ee22ae62e0369e`) puis 10 décembre 2026 (`6b04396892ca3d22ce0c0de781d82635c53aa569`)) |
| Extraction des voies OSM depuis le PBF | `tools/pbf_extract_ways.py` | Rejoué | 6 tests sur un petit PBF fabriqué par Pyosmium, dont la chaîne jusqu'à la manoeuvre ; passés dans le bac à sable Linux le 6 décembre 2026 (`1afc129d68358b972638510b4a94d038ff9142a8`) et sur le Mac de Nicolas le 10 décembre 2026 (`6b04396892ca3d22ce0c0de781d82635c53aa569`) ; jamais lancé sur un vrai fichier PBF, temps et mémoire non mesurés (D23) |
| Lecture GCR1 | `core/osm_guidance` | Rejoué | `osm_guidance_next_turn` (flèche, angle, distance, rond-point) testée sur un tampon et sur un fichier produit par le script (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e` ; Mac de Nicolas, 5 décembre 2026 (`5ae6b4cad1b13ea5d56157cab4ee22ae62e0369e`) puis 10 décembre 2026 (`6b04396892ca3d22ce0c0de781d82635c53aa569`)) |
| Chargement GCR1 dans le moteur du simulateur | `sim/sim_engine`, `sim/sim_main.c` | Rejoué (moteur) | Moteur : `sim_load_osm_guidance` testée (Codespaces Linux, 28 novembre 2026, `61955cdb3dd9181c9dce3a2ca6d921c8a0165e0e` ; Mac de Nicolas, 5 décembre 2026 (`5ae6b4cad1b13ea5d56157cab4ee22ae62e0369e`) puis 10 décembre 2026 (`6b04396892ca3d22ce0c0de781d82635c53aa569`)). L'appel par `sim/sim_main.c` avec `--guidage` n'a pas été exécuté (SDL2 absent) |
| Guidage GCR1 dans l'interface | `ui/app.c`, `ui/app_preview.c` | Codé | Le virage vient de `ui_sample_t.turn` (guidage OSM). Aperçu sans fenêtre exécuté dans le bac à sable avec un GCR1 fictif de 43 manoeuvres : flèche et distance affichées dans la barre du haut (vérification visuelle, aucun test automatique ; seul le cas demi-tour à gauche a été regardé). `make sim` (SDL2) jamais lancé ; sans GCR1, aucune flèche |
| Carte GVT1 : format, lecture | `core/gvt` | Rejoué (bac à sable Linux puis Mac de Nicolas, 4 décembre 2026, branche `carte-france` avec les deux patchs de revue) | `make gvt-test`, hors `make test` : six verdicts OK, dont la recherche d'index national synthétique (16 lectures au plus par recherche, 48 avant le 4 décembre) et l'outil d'inspection. ASan et UBSan propres sur `test_gvt`, `test_mapview` et `test_gvt_index`. Sur le Mac : `inspect_gvt.py` et `make sim` avec `france.gvt` réussis (100 % du parcours de Vouglan couvert) ; `make test`, `make gvt-test` et `make pbf-writer-test` réussis (4 décembre 2026, commit local `81b4899`). Aucun essai sur l'appareil |
| Rendu carte | `core/mapview`, `polyfill`, `linedraw` | Rejoué (bac à sable Linux, 20 novembre 2026) | Dans `make gvt-test`. Utilisé par `ui/app.c`, `ui/map_preview.c`, `sim/sim_main.c` |
| Conversion OSM PBF vers GVT1 | `tools/osm_pbf_to_gvt.py` | Rejoué par Nicolas sur le PBF France le 30 novembre 2026 (1 701 574 518 octets), traçabilité incomplète ; de bout en bout sur un mini PBF Pyosmium le 4 décembre 2026 (bac à sable Linux) | Le précédent export France avait produit 0 surface : l'appel à inner_rings() omettait l'anneau extérieur requis par Pyosmium. Corrigé ; le bilan détaille les aires lues, non classées, sans anneau et en erreur. L'emprise de l'en-tête de `france.gvt`, fausse (ancienne version du convertisseur), a été corrigée le 4 décembre 2026 avec `tools/inspect_gvt.py --patch-bbox`. sha256 consigné dans `docs/carte.md` ; commit du convertisseur, durée et source du PBF restent à consigner |
| Ancien format GVM1 | `core/map_data` | Rejoué (bac à sable Linux, 20 novembre 2026) | `make map-test`. Seul appelant : `tests/test_map_data.c`. Aucun usage dans `ui/` ni `sim/` |
| Décodage BLE (FC, cadence, vitesse, puissance) | `core/ble_decode` | Rejoué (25 novembre 2026, GitHub Codespaces, commit `c403a8cf`) | `make ble-test` et `make test` réussis. Tests des mesures standard, entrées invalides et débordements. Module toujours non intégré à `ui/` ou au matériel ; aucun essai sur carte |
| Interface LVGL (pages, montée auto, champs, alertes, carte, thème, réglages) | `ui/` | Codé | Autotest du simulateur, non rejoué |
| Zones de fréquence cardiaque | `ui/app.c` | Codé (à clarifier) | Réglage des seuils présent dans l'interface. L'ancien README les classait "à faire" |
| Sauvegarde de la configuration | `ui/app.c` | Codé (à clarifier) | Encodage et décodage de la configuration présents. Lieu de stockage non vu |
| Simulateur interactif | `sim/` | Moteur rejoué (jeu fictif : Mac de Nicolas, 22 novembre 2026, et bac à sable Linux, 21 novembre 2026). Fenêtre : codé | 19 vérifications OK sur le moteur. Fenêtre SDL2 non lancée. Défaut de "montée précédente" corrigé (B09) |
| Export Strava par API | `tools/strava_upload.py` | Codé | Choix retenu : export manuel du FIT |
| Écran de démarrage | `ui/splash.c`, `ui/splash.h`, `tools/splash_to_c.py` | Codé (branche `ecran-demarrage`) | Non fusionné dans `main`. Aucune modification du Makefile ni de `ui/app.c` : non branché. L'image source est `docs/ecran acceuil.jpg` |
| Projet ESP-IDF, GNSS, carte SD, BLE réel, son, vibration, carte sur matériel | n/a | Non développé | |

## Branches (22 novembre 2026)

| Branche | État |
|---|---|
| `main` | `65ad3c0`, 35 commits. Contient la PR #6 (jeu de test fictif, correctif du simulateur, `.gitignore`, documentation) |
| `docs/rejeu-mac` | Part de `65ad3c0`. Rejeu sur le Mac de Nicolas consigné dans la documentation. En attente de revue |
| `ecran-demarrage` | Part de `1280ca9`. 1 commit (`b7df9ff`, 15 novembre) qui ajoute 3 fichiers (`tools/splash_to_c.py`, `ui/splash.c`, `ui/splash.h`) et n'en modifie aucun. En retard de 27 commits sur `main` au 22 novembre 2026. Fusion sans conflit attendue (fichiers distincts), non revérifiée depuis la PR #6 qui modifie `Makefile` |
| `docs/donnees-et-gitignore`, `docs/maj-documentation`, `docs/captures-verifiees`, `chore/retirer-modelfile`, `docs/suivi-tests-bugs-historique`, `tests/jeu-synthetique` | Branches fusionnées dans `main` (PR #1 à #6). Elles existent encore sur GitHub |
| `qwen` | Absente de GitHub. Abandonnée sur décision de Nicolas le 20 novembre 2026, jamais examinée (voir `docs/DECISIONS.md`, D14) |

## Vérifications GCR1

Vérification du 23 novembre 2026 (Mac de Nicolas) : sa conclusion « lu par le lecteur C » n'est pas probante. Le test C lisait un tampon fabriqué à la main, presque entièrement à zéro, et non un fichier produit par `tools/route_to_gcr1.py`. Le lecteur C lisait 14 octets fixes par manoeuvre alors que l'écrivain en écrit 13 : un vrai fichier était refusé (B14).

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

Rejeu du 5 décembre 2026 (Mac de Nicolas) :

- Machine : MacBook Air, macOS 26.6.2 (25G83), Apple clang 21.0.0 (clang-2100.1.1.101), Python 3.9.6 dans un `.venv` (`garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0 vus par `pip`)
- Commit : `5ae6b4cad1b13ea5d56157cab4ee22ae62e0369e`, branche `feat/true-guidance` après `git pull` (fichiers personnels non suivis présents, sans effet sur `make test`)
- Commande : `make clean` puis `make test`, code retour 0, aucun échec : 8 tests Python GPX vers OSM, 2 tests Python route vers GCR1, lecture d'un fichier GCR1, section GCR1 du simulateur, `verify_fit.py`. L'heure locale affichée par `test_sim` suit le fuseau (09:50 au lieu de 08:50 sous Linux)
- Non exécuté : `make sim` avec un GCR1, aperçu `make ui` avec `guidage.gcr1`, essai sur une vraie sortie (le fichier `sortie.gpx` n'existait pas à l'endroit de la commande)
- CI GitHub Actions : run vert déclaré par Nicolas le 5 décembre 2026, commit du run non relevé

Rejeu du 10 décembre 2026 (Mac de Nicolas, branche `integration/guidage-osm`) :

- Machine : le Mac des rejeux précédents (`.venv` actif) ; versions de macOS, de clang et de Python non relevées de nouveau
- Commit : `6b04396892ca3d22ce0c0de781d82635c53aa569`, fusion de `main` à `a0e8d54` (PR #10 et #11, BLE) dans la branche du guidage, avec l'extracteur PBF
- Commande : `make clean` puis `make test`, code retour 0, aucun échec : tests BLE, 8 tests Python GPX vers OSM, 6 tests de l'extracteur PBF, 2 tests Python route vers GCR1, lecture d'un fichier GCR1, section GCR1 du simulateur, `verify_fit.py`
- Non exécuté : l'extracteur sur un vrai fichier `.osm.pbf`, `make sim` et `make ui` avec un GCR1, la CI GitHub Actions sur ce commit, toute vraie sortie

## Problèmes connus

Suivi détaillé : `docs/BUGS_CONNUS.md`.

1. **Recherche des cols cassée** : depuis la modification de `gps.csv` du 29 octobre (conservation de l'id OSM via `recup_cols.py`), le simulateur ne trouve plus les cols. Cause non analysée. Le script `recup_cols.py` n'est pas dans le dépôt (`tools/` vérifié le 19 novembre 2026) : l'analyse est impossible depuis GitHub seul.
2. **`make ui` et `make nommage` exigent des fichiers personnels** (B10) : `tests/data/sortie.gpx` et `gps.csv`. `make test` n'en exige plus (jeu fictif, rejoué sur le Mac le 22 novembre 2026).
3. **Tests dispersés** : `gvt-test` et `map-test` ne sont pas dans `make test`. Le test BLE est maintenant intégré à `make ble-test` et à `make test`.
4. **Code non intégré à l'application** : `core/ble_decode` n'est appelé que par son test ; il n'est pas encore utilisé dans `ui/` ni sur le matériel. `core/map_data` n'est appelé que par son test.
5. **`ui/app.c` monolithique** : environ 2100 lignes et 121 fonctions pour au moins douze responsabilités (widgets, profil, flèches de virage, configuration, zones de FC, pages de données, rendu de carte, navigation, altitude, montées, alertes, réglages).
6. **Deux `lv_conf.h`** (`ui/` et `sim/`) : risque de divergence.
7. **Nom de fichier fautif** : `docs/ecran acceuil.jpg` (B05).
8. **`requirements.txt`** ajouté avec la branche du guidage OSM (B06) : `garmin-fit-sdk` 21.222.0 et `fitdecode` 0.11.0, utilisés par la CI GitHub Actions ; image `ubuntu-latest` et version de Python non épinglées.
9. **`test_route` et `test_fit` n'ont aucune assertion en C** (B11).
10. **`make test` s'arrête sans `garmin-fit-sdk` et `fitdecode`** : trace Python brute au lieu d'un message (B12).
11. Sans fichier GCR1 (`--guidage` pour le simulateur, `tests/data/guidage.gcr1` pour l'aperçu `make ui`), l'interface n'affiche aucune flèche de virage : il n'y a plus de repli sur la géométrie de la trace. Le guidage n'est pas relié à la position GPS de l'appareil (phase 2).
12. Un virage n'est annoncé que s'il se produit à un changement de voie OSM : une courbe sur la même voie ne donne plus de flèche, contrairement à l'ancien guidage géométrique. La qualité de la classification (seuils de 35, 50 et 120 degrés) n'est pas mesurée sur une vraie sortie. Le nom de la rue à prendre est dans le GCR1 mais non affiché ; l'arrivée n'est pas annoncée.
13. Distance d'une manoeuvre GCR1 : le point de virage est cherché sur la trace GPX tous les 5 m entre deux ancres (précision de l'ordre de 5 m, non mesurée sur une vraie sortie).
14. Capacité du simulateur : 512 manoeuvres (`OSM_SIM_MAX`, 72 Ko), valeur choisie sans mesure sur une vraie sortie.
15. **Extracteur PBF jamais lancé sur un vrai fichier** : temps, mémoire et durée du map-matching sur un long parcours ne sont pas mesurés ; l'ancienne chaîne Overpass n'existe plus sur `main` (D23).

## Points non vérifiés

- Protection des données : `.gitignore` corrigé et fusionné (PR #1), étendu par la PR #6 (B07). Historique des trois branches distantes contrôlé en entier le 20 novembre 2026 : 18 commits, aucun fichier de données. Depuis le jeu fictif, `make test` n'écrit plus de données personnelles (D15). Captures de `docs/captures/` : les 19 examinées une par une, conservées telles quelles par décision de Nicolas (D04).
- Documents de `docs/` antérieurs à ce chantier : `avancement.md` lu le 20 novembre 2026 (état au 13 octobre 2026, affirmations historiques rejouées en partie seulement) ; `cols.md` et `simulateur.md` lus le 21 novembre 2026 (une correction chacun) ; `carte.md`, `carte_hors_ligne.md`, `carte_waveshare.md`, `export_strava.md` listés, non lus.
- Tests non rejoués sur le Mac : `make nommage` et `make map-test`. Rejoués le 4 décembre 2026 : `make sim` (réussi avec `france.gvt`) et `make ui` (échec, B13, identique avant les changements de revue). Le code retour de `make test` au second passage sur le Mac n'a pas été relevé. Les tests d'origine sur la sortie de référence d'environ 103 km n'ont pas été rejoués.
- Simulateur : l'arrêt avec "Sortie illisible" quand le GPX n'a pas d'heures est lu dans `sim/sim_main.c`, non lancé.
- Scripts `.sh` (`sim/build_sim.sh`, `ui/build_preview.sh`, `ui/build_map_preview.sh`) : non lus.
- Graphe des inclusions : incomplet dans l'index, les dépendances de `ui/` vers `core/` sont déduites des appels de fonctions.

## Mise à jour

Un niveau n'est relevé que sur preuve : test rejoué (commande, sortie, date, commit, environnement) ou essai sur matériel. Mettre à jour la date et le commit en tête de fichier.
