#!/usr/bin/env python3
"""Map-match a GPX to a connected OSM bicycle-road graph.

Input OSM files are JSON in Overpass format with way geometry, as written by
tools/pbf_extract_ways.py (Overpass ``out body geom`` output is also accepted;
geometry-only files too, using coordinates as node identifiers). This is an offline preprocessing tool, not an on-device router.
"""
import argparse
import bisect
import heapq
import json
import math
import sys
import xml.etree.ElementTree as ET

EARTH_R = 6371008.8
TURN_MIN_DEG = 35.0   # meme seuil que core/guidance
SPAN_M = 15.0         # meme fenetre de calcul du changement de cap que core/guidance
SKIP_HIGHWAYS = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'construction', 'proposed'}


def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(min(1.0, math.sqrt(h)))


def local_xy(point, origin):
    return (math.radians(point[1] - origin[1]) * EARTH_R * math.cos(math.radians(origin[0])),
            math.radians(point[0] - origin[0]) * EARTH_R)


def project_to_segment(p, a, b):
    ax, ay = local_xy(a, p)
    bx, by = local_xy(b, p)
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    t = 0.0 if den == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / den))
    q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    return hav(p, q), t, q


def read_gpx(path):
    root = ET.parse(path).getroot()
    pts = []
    for el in root.iter():
        if el.tag.rsplit('}', 1)[-1] not in ('trkpt', 'rtept'):
            continue
        try:
            pts.append((float(el.attrib['lat']), float(el.attrib['lon'])))
        except (KeyError, ValueError):
            continue
    if len(pts) < 2:
        raise ValueError('GPX must contain at least two track or route points')
    return pts


def resample(points, spacing=80.0):
    """Keep the GPX order and create anchors at a bounded distance interval."""
    out = [points[0]]
    distance = 0.0
    next_anchor = spacing
    for a, b in zip(points, points[1:]):
        length = hav(a, b)
        if length == 0:
            continue
        end_distance = distance + length
        while next_anchor < end_distance:
            t = (next_anchor - distance) / length
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            next_anchor += spacing
        distance = end_distance
    if hav(out[-1], points[-1]) > 0.01:
        out.append(points[-1])
    return out


MIN_ANCHOR_GAP_M = 25.0


def resample_anchors(points, spacing=80.0):
    """Ancres le long du GPX et leur distance cumulee le long de la trace (comme core/route.c).

    Une ancre au plus tous les `spacing` m, et un point d'origine n'est gardé que s'il est à au moins
    min(spacing / 2, 25) m de l'ancre précédente : un GPX dense (un point tous les 5 m) ne multiplie pas les ancres."""
    gap = min(spacing / 2.0, MIN_ANCHOR_GAP_M)
    out, dists = [points[0]], [0.0]
    total = 0.0
    for a, b in zip(points, points[1:]):
        length = hav(a, b)
        if length == 0:
            continue
        while dists[-1] + spacing < total + length:
            d = dists[-1] + spacing
            t = (d - total) / length
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            dists.append(d)
        total += length
        if total - dists[-1] >= gap:
            out.append(b)
            dists.append(total)
    if total - dists[-1] > 0.5:
        out.append(points[-1])
        dists.append(total)
    return out, dists


def node_key(node, point):
    if node is not None:
        return ('id', int(node))
    return ('xy', round(point[0], 7), round(point[1], 7))


class GpxLine:
    """Trace GPX avec distance cumulee (somme des segments, comme core/route.c)."""

    def __init__(self, points):
        self.points = points
        self.dist = [0.0]
        for a, b in zip(points, points[1:]):
            self.dist.append(self.dist[-1] + hav(a, b))
        self.total = self.dist[-1]

    def point_at(self, d):
        d = min(max(d, 0.0), self.total)
        i = min(bisect.bisect_right(self.dist, d) - 1, len(self.points) - 2)
        seg = self.dist[i + 1] - self.dist[i]
        t = (d - self.dist[i]) / seg if seg > 0 else 0.0
        a, b = self.points[i], self.points[i + 1]
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    def heading_change(self, d, span=SPAN_M):
        """Changement de cap en degres a la distance d (positif = virage a droite), comme core/guidance."""
        if d - span < 0 or d + span > self.total:
            return 0.0
        p0, p1, p2 = self.point_at(d - span), self.point_at(d), self.point_at(d + span)
        in_x, in_y = local_xy(p1, p0)
        out_x, out_y = local_xy(p2, p1)
        if in_x * in_x + in_y * in_y < 1.0 or out_x * out_x + out_y * out_y < 1.0:
            return 0.0
        delta = math.atan2(out_x, out_y) - math.atan2(in_x, in_y)
        while delta > math.pi:
            delta -= 2 * math.pi
        while delta < -math.pi:
            delta += 2 * math.pi
        return math.degrees(delta)

    def sharpest(self, lo, hi, step=5.0):
        """Distance et changement de cap du virage le plus net entre lo et hi."""
        lo, hi = max(lo, 0.0), min(hi, self.total)
        best_d, best_a = (lo + hi) / 2.0, 0.0
        d = lo
        while d <= hi:
            a = self.heading_change(d)
            if abs(a) > abs(best_a):
                best_d, best_a = d, a
            d += step
        return best_d, best_a


def turn_type(angle):
    """Categorie de manoeuvre selon le changement de cap (seuils de l'interface : 50 et 120 degres)."""
    a = abs(angle)
    side = 'right' if angle >= 0 else 'left'
    if a < TURN_MIN_DEG:
        return 'straight'
    if a < 50.0:
        return 'slight_' + side
    if a < 120.0:
        return side
    return 'u_turn_' + side


def load_graph(paths):
    graph, arcs = {}, []
    seen = set()
    for path in paths:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        for el in data.get('elements', []):
            if el.get('type') != 'way' or not el.get('tags', {}).get('highway'):
                continue
            if el.get('id') in seen:
                continue
            seen.add(el.get('id'))
            tags = el.get('tags', {})
            highway = tags.get('highway', '')
            if highway in SKIP_HIGHWAYS or tags.get('access') in ('no', 'private') or tags.get('bicycle') == 'no':
                continue
            geom = el.get('geometry') or []
            if len(geom) < 2:
                continue
            coords = [(float(p['lat']), float(p['lon'])) for p in geom]
            node_ids = el.get('nodes')
            if not isinstance(node_ids, list) or len(node_ids) != len(coords):
                node_ids = [None] * len(coords)
            name = tags.get('name', '')
            roundabout = tags.get('junction') in ('roundabout', 'circular')
            oneway = tags.get('oneway') in ('yes', '1', 'true', '-1')
            reverse_only = tags.get('oneway') == '-1'
            for i, (a, b) in enumerate(zip(coords, coords[1:])):
                u, v = node_key(node_ids[i], a), node_key(node_ids[i + 1], b)
                length = hav(a, b)
                if length <= 0.01:
                    continue
                if not reverse_only:
                    arc = {'u': u, 'v': v, 'a': a, 'b': b, 'len': length, 'way': el['id'], 'name': name,
                           'roundabout': roundabout, 'fwd': True}
                    arcs.append(arc)
                    graph.setdefault(u, []).append(arc)
                if not oneway or reverse_only:
                    arc = {'u': v, 'v': u, 'a': b, 'b': a, 'len': length, 'way': el['id'], 'name': name,
                           'roundabout': roundabout, 'fwd': False}
                    arcs.append(arc)
                    graph.setdefault(v, []).append(arc)
    if not arcs:
        raise ValueError('No usable OSM highway ways found')
    return graph, arcs


class ArcGrid:
    """Grille d'arcs : une ancre n'est testée que contre les arcs de sa cellule, pas contre toutes les voies."""

    def __init__(self, arcs, margin_m, cell_m=100.0):
        self.cell = cell_m
        lat0 = sum(arc['a'][0] for arc in arcs) / len(arcs)
        self.kx = 111194.9 * math.cos(math.radians(lat0))
        self.ky = 111194.9
        self.cells = {}
        for arc in arcs:
            xs = [arc['a'][1] * self.kx, arc['b'][1] * self.kx]
            ys = [arc['a'][0] * self.ky, arc['b'][0] * self.ky]
            for ix in range(int((min(xs) - margin_m) // cell_m), int((max(xs) + margin_m) // cell_m) + 1):
                for iy in range(int((min(ys) - margin_m) // cell_m), int((max(ys) + margin_m) // cell_m) + 1):
                    self.cells.setdefault((ix, iy), []).append(arc)

    def near(self, point):
        return self.cells.get((int(point[1] * self.kx // self.cell), int(point[0] * self.ky // self.cell)), ())


def candidates(point, arcs, max_snap, limit=12, grid=None):
    """Arcs candidats pour une ancre : au plus deux par voie et par sens (le plus proche, puis un autre
    à au moins 15 m), pour que les petits segments d'une bretelle ne cachent pas les routes voisines."""
    best = {}
    for arc in (grid.near(point) if grid is not None else arcs):
        dist, t, q = project_to_segment(point, arc['a'], arc['b'])
        if dist <= max_snap:
            best.setdefault((arc['way'], arc.get('fwd')), []).append({'arc': arc, 't': t, 'point': q, 'snap': dist})
    found = []
    for group in best.values():
        group.sort(key=lambda c: c['snap'])
        kept = [group[0]]
        for c in group[1:]:
            if len(kept) < 2 and all(hav(c['point'], k['point']) >= 15.0 for k in kept):
                kept.append(c)
        found.extend(kept)
    found.sort(key=lambda c: c['snap'])
    return found[:limit]


def search_from(graph, start, limit, cache):
    """Plus courts chemins depuis un noeud jusqu'à `limit` m, gardés en cache."""
    key = (start, limit)
    hit = cache.get(key)
    if hit is None:
        if len(cache) > 3000:
            cache.clear()
        dist, prev = {start: 0.0}, {}
        heap = [(0.0, start)]
        while heap:
            cost, node = heapq.heappop(heap)
            if cost != dist.get(node):
                continue
            for arc in graph.get(node, ()):
                nd = cost + arc['len']
                if nd <= limit and nd < dist.get(arc['v'], float('inf')):
                    dist[arc['v']] = nd
                    prev[arc['v']] = (node, arc)
                    heapq.heappush(heap, (nd, arc['v']))
        hit = cache[key] = (dist, prev)
    return hit


def shortest(graph, start, goal, limit, cache=None):
    if start == goal:
        return 0.0, []
    dist, prev = search_from(graph, start, limit, cache if cache is not None else {})
    if goal not in dist:
        return None
    path, node = [], goal
    while node != start:
        parent, arc = prev[node]
        path.append(arc)
        node = parent
    path.reverse()
    return dist[goal], path


def connect(graph, left, right, expected, cache=None):
    """Return a directed, connected network path between two edge projections."""
    a, b = left['arc'], right['arc']
    if a is b and right['t'] >= left['t']:
        return (right['t'] - left['t']) * a['len'], []
    limit = max(500.0, math.ceil((expected * 4.0 + 100.0) / 100.0) * 100.0)
    middle = shortest(graph, a['v'], b['u'], limit, cache)
    if middle is None:
        return None
    cost, path = middle
    total = (1.0 - left['t']) * a['len'] + cost + right['t'] * b['len']
    return total, path


def route_match(anchors, graph, choices, allow_gaps=False):
    """Apparie les ancres au réseau (Viterbi). Retourne (selected, links, breaks) ; breaks = indices des
    ancres où le réseau est coupé (seulement avec allow_gaps, sinon une coupure est une erreur)."""
    cache = {}
    costs = [c['snap'] ** 2 for c in choices[0]]
    history = [costs]
    parents, links, breaks = [], [], []
    for i in range(1, len(choices)):
        expected = hav(anchors[i - 1], anchors[i])
        row_costs, row_parents, row_links = [], [], []
        for right in choices[i]:
            best_cost, best_parent, best_link = float('inf'), -1, None
            for j, left in enumerate(choices[i - 1]):
                if costs[j] == float('inf'):
                    continue
                link = connect(graph, left, right, expected, cache)
                if link is None:
                    continue
                length, path = link
                score = costs[j] + right['snap'] ** 2 + 0.25 * (length - expected) ** 2
                if score < best_cost:
                    best_cost, best_parent, best_link = score, j, (length, path)
            row_costs.append(best_cost)
            row_parents.append(best_parent)
            row_links.append(best_link)
        if min(row_costs) == float('inf'):
            if not allow_gaps:
                raise ValueError('OSM graph is disconnected between GPX anchors %d and %d (%.5f, %.5f); '
                                 'use --allow-gaps to keep the matched parts' % (i, i + 1, anchors[i][0], anchors[i][1]))
            breaks.append(i)
            row_costs = [c['snap'] ** 2 for c in choices[i]]
            row_parents = [-1] * len(choices[i])
            row_links = [None] * len(choices[i])
        costs = row_costs
        history.append(costs)
        parents.append(row_parents)
        links.append(row_links)
    selected = [None] * len(choices)
    selected[-1] = min(range(len(costs)), key=costs.__getitem__)
    for i in range(len(choices) - 1, 0, -1):
        parent = parents[i - 1][selected[i]]
        selected[i - 1] = parent if parent >= 0 else min(range(len(history[i - 1])), key=history[i - 1].__getitem__)
    return selected, links, breaks


def route_geometry(choices, selected, links):
    coords = []
    first = choices[0][selected[0]]
    coords.append(first['point'])
    for i in range(1, len(choices)):
        left = choices[i - 1][selected[i - 1]]
        right = choices[i][selected[i]]
        link = links[i - 1][selected[i]]
        if link is None:      # coupure du reseau : on saute a la nouvelle partie
            coords.append(right['point'])
            continue
        _, path = link
        if left['arc'] is right['arc'] and not path:
            coords.append(right['point'])
            continue
        coords.append(left['arc']['b'])
        for arc in path:
            coords.append(arc['b'])
        coords.append(right['arc']['a'])
        coords.append(right['point'])
    compact = []
    for p in coords:
        if not compact or hav(compact[-1], p) > 0.5:
            compact.append(p)
    return compact


MERGE_GAP_M = 25.0


def merge_close(maneuvers, gap=MERGE_GAP_M):
    """Fusionne les manoeuvres à moins de `gap` m l'une de l'autre : un carrefour découpé en plusieurs petites
    voies OSM ne doit donner qu'une annonce. On garde le virage le plus net (un rond-point l'emporte), avec
    la rue de départ de la première et la rue d'arrivée de la dernière."""
    merged = []
    group = []

    def flush():
        if not group:
            return
        def weight(m):
            return (m['type'] == 'roundabout', m['type'] != 'straight', abs(m['turn_deg']))
        best = dict(max(group, key=weight))
        best['from_way'], best['from_name'] = group[0]['from_way'], group[0]['from_name']
        best['to_way'], best['to_name'] = group[-1]['to_way'], group[-1]['to_name']
        merged.append(best)

    for m in maneuvers:
        if group and m['distance_from_start_m'] - group[-1]['distance_from_start_m'] > gap:
            flush()
            group = []
        group.append(m)
    flush()
    return merged


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('gpx')
    ap.add_argument('osm', nargs='+', help='Overpass JSON extracts')
    ap.add_argument('--out', required=True, help='output route GeoJSON')
    ap.add_argument('--max-snap-m', type=float, default=30.0)
    ap.add_argument('--spacing-m', type=float, default=80.0, help='GPX anchor interval')
    ap.add_argument('--allow-gaps', action='store_true', help='keep the matched parts when the OSM network is cut or missing along the GPX, instead of failing')
    args = ap.parse_args()
    if args.max_snap_m <= 0 or args.spacing_m <= 0:
        ap.error('--max-snap-m and --spacing-m must be positive')
    try:
        original = read_gpx(args.gpx)
        all_anchors, all_dists = resample_anchors(original, args.spacing_m)
        graph, arcs = load_graph(args.osm)
        grid = ArcGrid(arcs, args.max_snap_m)
        anchors, anchor_dist, choices, unmatched = [], [], [], 0
        for k, point in enumerate(all_anchors):
            found = candidates(point, arcs, args.max_snap_m, grid=grid)
            if not found:
                if not args.allow_gaps:
                    raise ValueError('No OSM road within %.0f m of GPX anchor %d (%.5f, %.5f); '
                                     'use --allow-gaps to skip such anchors' % (args.max_snap_m, k + 1, point[0], point[1]))
                unmatched += 1
                continue
            anchors.append(point)
            anchor_dist.append(all_dists[k])
            choices.append(found)
        if len(anchors) < 2:
            raise ValueError('fewer than two GPX anchors matched the OSM network')
        selected, links, breaks = route_match(anchors, graph, choices, args.allow_gaps)
        coords = route_geometry(choices, selected, links)
    except (OSError, ValueError, json.JSONDecodeError, ET.ParseError) as e:
        ap.exit(2, 'gpx_to_osm_route: %s\n' % e)
    maneuvers = []
    prev = None
    distance = 0.0
    for i in range(1, len(coords)):
        distance += hav(coords[i - 1], coords[i])
    chosen_arcs = [choices[i][selected[i]]['arc'] for i in range(len(choices))]
    # anchor_dist : distance cumulee le long du GPX a chaque ancre (comme core/route.c), la meme mesure
    # que la position du simulateur, donc la cle de jointure du guidage.
    break_set = set(breaks)
    line = GpxLine(original)

    def maneuver(kind, dist_m, angle, from_arc, to_arc):
        point = line.point_at(dist_m)
        return {'type': kind, 'lat': point[0], 'lon': point[1],
                'from_way': from_arc['way'], 'to_way': to_arc['way'],
                'from_name': from_arc['name'], 'to_name': to_arc['name'],
                'turn_deg': round(angle), 'distance_from_start_m': round(dist_m, 1)}

    # Un virage est cherche sur la trace GPX entre deux ancres voisines, la ou le cap change le plus ;
    # un rond-point (etiquette OSM junction) donne une seule manoeuvre, a l'entree, avec la rue de sortie.
    roundabout_entry = None
    for i, arc in enumerate(chosen_arcs):
        if i in break_set:      # coupure du reseau : pas de manoeuvre a travers la coupure
            roundabout_entry = None
            prev = arc
            continue
        if prev is not None and arc['way'] != prev['way']:
            dist_m, angle = line.sharpest(anchor_dist[i - 1] - SPAN_M, anchor_dist[i] + SPAN_M)
            if arc['roundabout'] and not prev['roundabout']:
                roundabout_entry = (dist_m, prev)
            elif prev['roundabout'] and not arc['roundabout']:
                if roundabout_entry is not None:
                    maneuvers.append(maneuver('roundabout', roundabout_entry[0], 0.0, roundabout_entry[1], arc))
                    roundabout_entry = None
            elif not arc['roundabout']:
                kind = turn_type(angle)
                if kind != 'straight' or arc['name'] != prev['name']:
                    maneuvers.append(maneuver(kind, dist_m, angle, prev, arc))
        prev = arc
    maneuvers = merge_close(maneuvers)
    output = {
        'type': 'FeatureCollection',
        'properties': {'format': 'GPS-CYCLO-ROUTE-1', 'source_gpx': args.gpx,
                       'anchors': len(all_anchors), 'matched_anchors': len(selected),
                       'unmatched_anchors': unmatched,
                       'breaks': [{'distance_from_start_m': round(anchor_dist[i], 1), 'lat': anchors[i][0], 'lon': anchors[i][1]}
                                  for i in breaks],
                       'network_distance_m': round(distance, 1)},
        'features': [{'type': 'Feature', 'properties': {'type': 'matched_route'},
                      'geometry': {'type': 'LineString', 'coordinates': [[lon, lat] for lat, lon in coords]}}],
        'maneuvers': maneuvers,
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print('Wrote connected OSM-matched route: %s (%d anchors, %d manoeuvres)' %
          (args.out, len(all_anchors), len(maneuvers)))
    if unmatched:
        print('Warning: %d anchors without OSM road within %.0f m were skipped' % (unmatched, args.max_snap_m), file=sys.stderr)
    for i in breaks:
        print('Warning: OSM network cut at %.1f km (%.5f, %.5f)' % (anchor_dist[i] / 1000.0, anchors[i][0], anchors[i][1]), file=sys.stderr)


if __name__ == '__main__':
    main()
