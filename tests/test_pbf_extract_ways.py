#!/usr/bin/env python3
"""Teste tools/pbf_extract_ways.py sur un vrai petit fichier .osm.pbf fabrique ici avec Pyosmium,
puis la chaine complete jusqu'a la manoeuvre (extraction, map-matching)."""
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

import osmium

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from pbf_extract_ways import Corridor  # noqa: E402
EXTRACT = os.path.join(ROOT, 'tools', 'pbf_extract_ways.py')
MATCH = os.path.join(ROOT, 'tools', 'gpx_to_osm_route.py')


def offset(origin, east_m, north_m):
    lat = origin[0] + north_m / 111194.9
    return (lat, origin[1] + east_m / (111194.9 * math.cos(math.radians(lat))))


A, B, C = (45.0, 5.0), (45.001, 5.0), (45.001, 5.001)
NEAR = offset((45.0005, 5.0), 100, 0)       # a 100 m du parcours
FAR_1 = offset((45.0005, 5.0), 300, 0)      # a 300 m du parcours
FAR_2 = offset(FAR_1, 0, 100)
REMOTE_1, REMOTE_2 = (45.05, 5.05), (45.051, 5.05)
MID_1, MID_2 = offset(A, 140, 1500), offset(A, 140, 1520)   # a 140 m du milieu d'un parcours rectiligne de 2 km
LONG_END = offset(A, 0, 2000)
NAME_A = "Rue de l'Église"


def write_pbf(path):
    writer = osmium.SimpleWriter(path)
    points = {1: A, 2: B, 3: C, 4: REMOTE_1, 5: REMOTE_2, 6: NEAR, 7: FAR_1, 8: FAR_2, 20: MID_1, 21: MID_2}
    for node_id, (lat, lon) in points.items():
        writer.add_node(osmium.osm.mutable.Node(id=node_id, location=(lon, lat)))
    ways = [(10, [1, 2], {'highway': 'residential', 'name': NAME_A}),
            (11, [2, 3], {'highway': 'residential', 'name': 'Rue B'}),
            (12, [4, 5], {'highway': 'residential', 'name': 'Rue lointaine'}),
            (13, [1, 2], {'building': 'yes'}),
            (14, [7, 6, 8], {'highway': 'track', 'junction': 'roundabout'}),   # le point proche est au milieu
            (15, [7, 8], {'highway': 'track'}),
            (16, [20, 21], {'highway': 'residential', 'name': 'Rue du milieu'})]
    for way_id, nodes, tags in ways:
        writer.add_way(osmium.osm.mutable.Way(id=way_id, nodes=nodes, tags=tags))
    writer.close()


def write_gpx(path, points):
    with open(path, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0"?><gpx version="1.1" creator="test"><trk><trkseg>')
        for lat, lon in points:
            f.write('<trkpt lat="%.7f" lon="%.7f"></trkpt>' % (lat, lon))
        f.write('</trkseg></trk></gpx>')


class PbfExtractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pbf = os.path.join(self.tmp.name, 'petit.osm.pbf')
        self.gpx = os.path.join(self.tmp.name, 'parcours.gpx')
        self.out = os.path.join(self.tmp.name, 'extrait.json')
        write_pbf(self.pbf)
        write_gpx(self.gpx, [A, B, C])

    def tearDown(self):
        self.tmp.cleanup()

    def run_extract(self, *extra, pbf=None, gpx=None):
        args = [sys.executable, EXTRACT, '--pbf', pbf or self.pbf, '--gpx', gpx or self.gpx, '--out', self.out] + list(extra)
        return subprocess.run(args, capture_output=True, text=True)

    def elements(self):
        with open(self.out, encoding='utf-8') as f:
            return {el['id']: el for el in json.load(f)['elements']}

    def test_keeps_ways_of_the_corridor_whole_and_drops_the_rest(self):
        proc = self.run_extract()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        found = self.elements()
        self.assertEqual(sorted(found), [10, 11, 14])      # 12, 15, 16 loin, 13 sans highway
        way = found[10]
        self.assertEqual(way['nodes'], [1, 2])
        self.assertEqual(way['tags'], {'highway': 'residential', 'name': NAME_A})
        self.assertAlmostEqual(way['geometry'][1]['lat'], B[0], places=6)
        self.assertAlmostEqual(way['geometry'][1]['lon'], B[1], places=6)
        self.assertEqual(found[14]['tags'], {'highway': 'track', 'junction': 'roundabout'})
        self.assertEqual(len(found[14]['geometry']), 3)    # voie gardee entiere, y compris ses points lointains
        self.assertAlmostEqual(found[14]['geometry'][0]['lon'], FAR_1[1], places=6)

    def test_margin_controls_the_width_of_the_corridor(self):
        self.assertEqual(self.run_extract('--margin-m', '50').returncode, 0)
        self.assertEqual(sorted(self.elements()), [10, 11])
        self.assertEqual(self.run_extract('--margin-m', '400').returncode, 0)
        self.assertEqual(sorted(self.elements()), [10, 11, 14, 15])

    def test_corridor_follows_the_whole_track_not_only_its_points(self):
        long_gpx = os.path.join(self.tmp.name, 'long.gpx')
        write_gpx(long_gpx, [A, LONG_END])               # deux points seulement, 2 km de ligne droite
        self.assertEqual(self.run_extract(gpx=long_gpx).returncode, 0)
        self.assertIn(16, self.elements())               # voie a 140 m du milieu du parcours

    def test_points_just_across_a_grid_cell_border_are_still_found(self):
        corridor = Corridor([[A, offset(A, 0, 10)]], 100.0)
        x, y = next(iter(next(iter(corridor.grid.values()))))
        m = corridor.margin
        cx, cy = int(x // m), int(y // m)
        across = [(x, (cy + 1) * m + 0.01), (x, cy * m - 0.01), ((cx + 1) * m + 0.01, y), (cx * m - 0.01, y)]
        for nx, ny in across:
            self.assertLess((nx - x) ** 2 + (ny - y) ** 2, m * m)          # bien a moins de la marge du point du parcours
            self.assertNotEqual((int(nx // m), int(ny // m)), (cx, cy))    # mais dans une autre cellule
            self.assertTrue(corridor.near(corridor.lat0 + ny / 111194.9, nx / corridor.kx))

    def test_errors_are_short_messages_not_tracebacks(self):
        proc = self.run_extract(pbf=os.path.join(self.tmp.name, 'absent.osm.pbf'))
        self.assertEqual(proc.returncode, 2)
        self.assertIn('introuvable', proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        proc = self.run_extract(gpx=os.path.join(self.tmp.name, 'absent.gpx'))
        self.assertEqual(proc.returncode, 2)
        self.assertIn('GPX illisible', proc.stderr)
        far = os.path.join(self.tmp.name, 'ailleurs.gpx')
        write_gpx(far, [(46.0, 6.0), (46.001, 6.0)])
        proc = self.run_extract(gpx=far)
        self.assertEqual(proc.returncode, 1)
        self.assertIn('Aucune voie', proc.stderr)

    def test_extract_then_map_matching_gives_the_turn(self):
        self.assertEqual(self.run_extract().returncode, 0)
        route = os.path.join(self.tmp.name, 'route.geojson')
        proc = subprocess.run([sys.executable, MATCH, self.gpx, self.out, '--out', route, '--spacing-m', '1000'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with open(route, encoding='utf-8') as f:
            maneuvers = json.load(f)['maneuvers']
        self.assertEqual([m['type'] for m in maneuvers], ['right'])
        self.assertEqual((maneuvers[0]['from_name'], maneuvers[0]['to_name']), (NAME_A, 'Rue B'))
        self.assertAlmostEqual(maneuvers[0]['distance_from_start_m'], 111.2, delta=5.0)


if __name__ == '__main__':
    unittest.main()
