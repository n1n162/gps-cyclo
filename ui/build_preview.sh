#!/bin/sh
# Apercu des ecrans sur ordinateur (sans carte) : compile LVGL, rend les pages et simule le toucher.
# Necessite git, gcc, python3 avec Pillow, et dans tests/data : sortie.gpx, replay2.csv (voir tests/make_replay.py),
# et facultativement gps.csv (base de cols) pour afficher les noms de montees, et guidage.gcr1 (voir docs/GUIDAGE_OSM.md)
# pour afficher les fleches de virage (sans lui, l'interface n'en affiche aucune).
set -e
cd "$(dirname "$0")"
LVGL_TAG=v9.2.2
[ -d lvgl ] || git clone --depth 1 --branch "$LVGL_TAG" https://github.com/lvgl/lvgl.git lvgl
mkdir -p build/obj
if [ ! -f build/liblvgl.a ]; then
  for f in $(find lvgl/src -name '*.c'); do
    o=build/obj/$(echo "$f" | tr '/' '_' | sed 's/\.c$/.o/')
    [ -f "$o" ] || gcc -O1 -w -I. -Ilvgl -DLV_CONF_INCLUDE_SIMPLE -c "$f" -o "$o"
  done
  ar rcs build/liblvgl.a build/obj/*.o
fi
gcc -O1 -Wall -Wextra -I. -Ilvgl -I../core -DLV_CONF_INCLUDE_SIMPLE app.c app_preview.c \
    ../core/alerts.c ../core/cols.c ../core/climb.c ../core/route.c ../core/matcher.c ../core/osm_guidance.c ../core/gvt.c ../core/mapview.c ../core/polyfill.c ../core/linedraw.c fonts/ui_font_*.c build/liblvgl.a -lm -o build/app_preview
cd ../tests/data
../../ui/build/app_preview "$@"
python3 ../../ui/rgb565_to_png.py
