#!/usr/bin/env python3
"""Extrait d'un fichier .osm.pbf les voies routieres proches d'un ou plusieurs parcours GPX.

Sortie : JSON au format Overpass (elements de type way avec nodes, tags et geometry), lu par
tools/gpx_to_osm_route.py. Meme source OpenStreetMap que la carte (tools/osm_pbf_to_gvt.py), sans reseau.

Une voie est conservee entiere si l'un de ses points est a moins de --margin-m metres du parcours.
Pour un fichier PBF de la France entiere, prevoir beaucoup de memoire (index des positions de points) :
un extrait regional est plus leger.

Usage : pbf_extract_ways.py --pbf region.osm.pbf --gpx sortie.gpx [--gpx autre.gpx] --out extrait.json
"""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpx_to_osm_route import read_gpx, resample  # noqa: E402

M_PER_DEG = 111194.9


class Corridor:
    """Couloir autour d'un ou plusieurs parcours : test d'appartenance d'un point par grille."""

    def __init__(self, tracks, margin_m):
        self.margin = float(margin_m)
        lats = [p[0] for t in tracks for p in t]
        self.lat0 = sum(lats) / len(lats)
        self.kx = M_PER_DEG * math.cos(math.radians(self.lat0))
        self.grid = {}
        for track in tracks:
            for lat, lon in resample(track, max(self.margin / 4.0, 5.0)):
                x, y = self._xy(lat, lon)
                self.grid.setdefault((int(x // self.margin), int(y // self.margin)), []).append((x, y))

    def _xy(self, lat, lon):
        return lon * self.kx, (lat - self.lat0) * M_PER_DEG

    def near(self, lat, lon):
        x, y = self._xy(lat, lon)
        cx, cy = int(x // self.margin), int(y // self.margin)
        limit = self.margin * self.margin
        for ix in (cx - 1, cx, cx + 1):
            for iy in (cy - 1, cy, cy + 1):
                for px, py in self.grid.get((ix, iy), ()):
                    if (px - x) ** 2 + (py - y) ** 2 <= limit:
                        return True
        return False


def extract(pbf, corridor):
    import osmium

    class Handler(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.ways = []
            self.without_location = 0
            self.seen = 0
            self.started = self.last_report = time.monotonic()

        def way(self, w):
            self.seen += 1
            if self.seen % 50000 == 0 and time.monotonic() - self.last_report >= 60:
                self.last_report = time.monotonic()
                print('  ... %d voies lues, %d gardees, %d min ecoulees' % (
                    self.seen, len(self.ways), (self.last_report - self.started) / 60), file=sys.stderr, flush=True)
            tags = dict(w.tags)
            if not tags.get('highway'):
                return
            try:
                nodes = [(n.ref, n.lat, n.lon) for n in w.nodes]
            except osmium.InvalidLocationError:
                self.without_location += 1
                return
            if len(nodes) < 2 or not any(corridor.near(lat, lon) for _, lat, lon in nodes):
                return
            self.ways.append({'type': 'way', 'id': w.id, 'nodes': [n[0] for n in nodes], 'tags': tags,
                              'geometry': [{'lat': n[1], 'lon': n[2]} for n in nodes]})

    handler = Handler()
    handler.apply_file(pbf, locations=True)
    return handler.ways, handler.without_location


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pbf', required=True, help='fichier .osm.pbf source')
    ap.add_argument('--gpx', required=True, nargs='+', help='un ou plusieurs parcours GPX')
    ap.add_argument('--out', required=True, help='JSON de sortie, format Overpass')
    ap.add_argument('--margin-m', type=float, default=150.0, help='largeur du couloir de chaque cote du parcours (defaut 150 m)')
    args = ap.parse_args()
    if not os.path.isfile(args.pbf):
        print('Fichier PBF introuvable : %s' % args.pbf, file=sys.stderr)
        return 2
    if args.margin_m < 10:
        print('--margin-m doit etre au moins 10', file=sys.stderr)
        return 2
    tracks = []
    for path in args.gpx:
        try:
            tracks.append(read_gpx(path))
        except Exception as exc:   # GPX illisible : message court, pas de trace Python
            print('GPX illisible : %s (%s)' % (path, exc), file=sys.stderr)
            return 2
    try:
        import osmium  # noqa: F401
    except ImportError:
        print("Pyosmium est requis : python3 -m pip install -r requirements.txt", file=sys.stderr)
        return 2
    corridor = Corridor(tracks, args.margin_m)
    print('Lecture de %s (peut durer longtemps sur un grand fichier : un extrait regional est plus rapide)...' % args.pbf, file=sys.stderr, flush=True)
    ways, skipped = extract(args.pbf, corridor)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump({'version': 0.6, 'generator': 'tools/pbf_extract_ways.py', 'elements': ways}, f, ensure_ascii=False)
    print('%d voies ecrites dans %s (couloir de %.0f m)%s' % (
        len(ways), args.out, args.margin_m,
        ', %d voies ignorees (position de point inconnue)' % skipped if skipped else ''))
    if not ways:
        print('Aucune voie trouvee : le fichier PBF ne couvre peut-etre pas ce parcours.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
