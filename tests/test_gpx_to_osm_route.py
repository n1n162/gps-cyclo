#!/usr/bin/env python3
"""Integration tests for the GPX-to-OSM route matcher."""
import json
import math
import os
import subprocess
import tempfile
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'tools', 'gpx_to_osm_route.py')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from gpx_to_osm_route import hav as hav_m  # points (lat, lon), meme formule que core/route.c


def distance_m(a, b):
    radius = 6371008.8
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    dp, dl = p2 - p1, math.radians(b[0] - a[0])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(h)))


class GpxToOsmRouteTests(unittest.TestCase):
    def run_converter(self, points, ways, expected_success=True):
        with tempfile.TemporaryDirectory() as tmp:
            gpx_path = os.path.join(tmp, 'route.gpx')
            osm_path = os.path.join(tmp, 'osm.json')
            out_path = os.path.join(tmp, 'matched.geojson')
            track = ''.join('<trkpt lat="%.7f" lon="%.7f"/>' % p for p in points)
            with open(gpx_path, 'w', encoding='utf-8') as f:
                f.write('<gpx><trk><trkseg>%s</trkseg></trk></gpx>' % track)
            with open(osm_path, 'w', encoding='utf-8') as f:
                json.dump({'elements': ways}, f)
            proc = subprocess.run(
                ['python3', SCRIPT, gpx_path, osm_path, '--out', out_path,
                 '--spacing-m', '1000', '--max-snap-m', '20'],
                text=True, capture_output=True)
            if expected_success:
                self.assertEqual(proc.returncode, 0, proc.stderr)
                with open(out_path, encoding='utf-8') as f:
                    return json.load(f)
            self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            return None

    def test_straight_way_does_not_create_detour_or_backtrack(self):
        a, b = (45.0, 5.0), (45.001, 5.0)
        result = self.run_converter([a, b], [{
            'type': 'way', 'id': 1, 'nodes': [101, 102],
            'tags': {'highway': 'residential', 'name': 'Rue droite'},
            'geometry': [{'lat': a[0], 'lon': a[1]}, {'lat': b[0], 'lon': b[1]}],
        }])
        coords = result['features'][0]['geometry']['coordinates']
        self.assertLess(distance_m((coords[0][1], coords[0][0]), a), 1.0)
        self.assertLess(distance_m((coords[-1][1], coords[-1][0]), b), 1.0)
        length = sum(distance_m((p[1], p[0]), (q[1], q[0])) for p, q in zip(coords, coords[1:]))
        self.assertLess(length, distance_m(a, b) * 1.1)

    def test_unconnected_osm_components_are_rejected(self):
        a, b = (45.0, 5.0), (45.001, 5.0)
        mid_a, mid_b = (45.00045, 5.0), (45.00055, 5.0)
        ways = [
            {'type': 'way', 'id': 1, 'nodes': [1, 2],
             'tags': {'highway': 'residential'},
             'geometry': [{'lat': a[0], 'lon': a[1]}, {'lat': mid_a[0], 'lon': mid_a[1]}]},
            {'type': 'way', 'id': 2, 'nodes': [3, 4],
             'tags': {'highway': 'residential'},
             'geometry': [{'lat': mid_b[0], 'lon': mid_b[1]}, {'lat': b[0], 'lon': b[1]}]},
        ]
        self.run_converter([a, b], ways, expected_success=False)

    def test_oneway_direction_is_respected(self):
        a, b = (45.0, 5.0), (45.001, 5.0)
        way = {'type': 'way', 'id': 1, 'nodes': [1, 2],
               'tags': {'highway': 'residential', 'oneway': 'yes'},
               'geometry': [{'lat': b[0], 'lon': b[1]}, {'lat': a[0], 'lon': a[1]}]}
        self.run_converter([a, b], [way], expected_success=False)


    def test_maneuver_distance_is_distance_along_the_gpx(self):
        """distance_from_start_m doit etre la distance cumulee sur le GPX (comme core/route.c),
        au point de la manoeuvre : c'est la cle de jointure avec la position du simulateur."""
        a, b, c = (45.0, 5.0), (45.001, 5.0), (45.001, 5.001)
        ways = [
            {'type': 'way', 'id': 1, 'nodes': [1, 2], 'tags': {'highway': 'residential', 'name': 'Rue A'},
             'geometry': [{'lat': a[0], 'lon': a[1]}, {'lat': b[0], 'lon': b[1]}]},
            {'type': 'way', 'id': 2, 'nodes': [2, 3], 'tags': {'highway': 'residential', 'name': 'Rue B'},
             'geometry': [{'lat': b[0], 'lon': b[1]}, {'lat': c[0], 'lon': c[1]}]},
        ]
        result = self.run_converter([a, b, c], ways)
        self.assertEqual(len(result['maneuvers']), 1)
        m = result['maneuvers'][0]
        along = [0.0, hav_m(a, b), hav_m(a, b) + hav_m(b, c)]
        vertices = [a, b, c]
        nearest = min(range(3), key=lambda i: hav_m(vertices[i], (m['lat'], m['lon'])))
        self.assertLess(hav_m(vertices[nearest], (m['lat'], m['lon'])), 5.0)
        self.assertAlmostEqual(m['distance_from_start_m'], along[nearest], delta=1.0)


    @staticmethod
    def way(way_id, name, coords, **tags):
        tags.update({'highway': 'residential', 'name': name})
        return {'type': 'way', 'id': way_id, 'tags': tags,
                'geometry': [{'lat': p[0], 'lon': p[1]} for p in coords]}

    @staticmethod
    def offset(origin, east_m, north_m):
        lat = origin[0] + north_m / 111194.9
        return (lat, origin[1] + east_m / (111194.9 * math.cos(math.radians(lat))))

    def turn_case(self, third_point, name_b='Rue B'):
        a, b = (45.0, 5.0), (45.001, 5.0)
        ways = [self.way(1, 'Rue A', [a, b]), self.way(2, name_b, [b, third_point])]
        return self.run_converter([a, b, third_point], ways)['maneuvers']

    def test_right_and_left_turns_get_a_type_and_a_precise_position(self):
        b = (45.001, 5.0)
        right = self.turn_case(self.offset(b, 100, 0))
        self.assertEqual([m['type'] for m in right], ['right'])
        self.assertAlmostEqual(right[0]['turn_deg'], 90, delta=3)
        self.assertAlmostEqual(right[0]['distance_from_start_m'], hav_m((45.0, 5.0), b), delta=5.0)
        self.assertLess(hav_m((right[0]['lat'], right[0]['lon']), b), 5.0)
        self.assertEqual((right[0]['from_name'], right[0]['to_name']), ('Rue A', 'Rue B'))
        left = self.turn_case(self.offset(b, -100, 0))
        self.assertEqual([m['type'] for m in left], ['left'])

    def test_slight_turn_and_u_turn_categories(self):
        b = (45.001, 5.0)
        slight = self.turn_case(self.offset(b, 100 * math.sin(math.radians(40)), 100 * math.cos(math.radians(40))))
        self.assertEqual([m['type'] for m in slight], ['slight_right'])
        sharp = self.turn_case(self.offset(b, 100 * math.sin(math.radians(150)), 100 * math.cos(math.radians(150))))
        self.assertEqual([m['type'] for m in sharp], ['u_turn_right'])

    def test_going_straight_only_keeps_a_change_of_street_name(self):
        b = (45.001, 5.0)
        named = self.turn_case(self.offset(b, 0, 100))
        self.assertEqual([m['type'] for m in named], ['straight'])
        self.assertEqual(self.turn_case(self.offset(b, 0, 100), name_b='Rue A'), [])

    def test_roundabout_gives_one_maneuver_at_the_entry(self):
        center = (45.001, 5.0)
        ring = [self.offset(center, 25 * math.sin(math.radians(t)), 25 * math.cos(math.radians(t)))
                for t in range(180, 89, -22)]            # du sud vers l'est, par pas de 22 degres
        south = self.offset(center, 0, -25)
        east = self.offset(center, 25, 0)
        circle = [south] + ring[1:-1] + [east]
        full_ring = circle + [self.offset(center, 0, 25), self.offset(center, -25, 0), south]
        start, end = self.offset(south, 0, -100), self.offset(east, 100, 0)
        ways = [self.way(1, 'Rue A', [start, south]),
                self.way(2, 'Rond-point', full_ring, junction='roundabout'),
                self.way(3, 'Rue B', [east, end])]
        maneuvers = self.run_converter([start, south] + circle[1:-1] + [east, end], ways)['maneuvers']
        self.assertEqual([m['type'] for m in maneuvers], ['roundabout'])
        self.assertEqual((maneuvers[0]['from_name'], maneuvers[0]['to_name']), ('Rue A', 'Rue B'))
        self.assertAlmostEqual(maneuvers[0]['distance_from_start_m'], 100.0, delta=20.0)


if __name__ == '__main__':
    unittest.main()
