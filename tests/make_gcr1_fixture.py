#!/usr/bin/env python3
"""Fabrique un itineraire fictif GPS-CYCLO-ROUTE-1 pour tester le format GCR1.

Usage : make_gcr1_fixture.py sortie.geojson [--count N]

Avec N = 3 (defaut) : une manoeuvre avec noms accentues, une avec noms vides,
une arrivee dont le nom d'origine depasse 63 octets. Avec N > 3, des
manoeuvres 'straight' espacees de 300 m sont inserees avant l'arrivee.
"""
import argparse
import json

FROM_1 = "Rue de l'Église"
TO_1 = "Allée des Tilleuls"
FROM_LONG = "A" * 100
TO_LAST = "Place Victor Hugo"


def build(count):
    if count < 3:
        raise ValueError("count doit etre au moins 3")
    maneuvers = [
        {'type': 'right', 'distance_from_start_m': 1234,
         'lat': 45.12, 'lon': 5.34, 'from_name': FROM_1, 'to_name': TO_1},
        {'type': 'left', 'distance_from_start_m': 2500,
         'lat': 45.13, 'lon': 5.35, 'from_name': '', 'to_name': ''},
    ]
    for i in range(count - 3):
        maneuvers.append({'type': 'straight',
                          'distance_from_start_m': 5000 + 300 * i,
                          'lat': 45.14, 'lon': 5.36,
                          'from_name': 'Rue %d' % i, 'to_name': 'Rue %d' % (i + 1)})
    maneuvers.append({'type': 'arrival',
                      'distance_from_start_m': 5000 + 300 * (count - 3),
                      'lat': 45.15, 'lon': 5.37,
                      'from_name': FROM_LONG, 'to_name': TO_LAST})
    return {'properties': {'format': 'GPS-CYCLO-ROUTE-1'}, 'maneuvers': maneuvers}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output')
    ap.add_argument('--count', type=int, default=3)
    args = ap.parse_args()
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(build(args.count), f, ensure_ascii=False)


if __name__ == '__main__':
    main()
