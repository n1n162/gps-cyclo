#!/usr/bin/env python3
"""Inspecte un fichier GVT1 (lecture seule par défaut).

Affiche la taille, le sha256, l'en-tête, l'état de l'index (ordre strict, bornes des
entrées), les tuiles par zoom avec leur étendue, et les tuiles de plus de 65 536 octets.

Option --patch-bbox : réécrit l'emprise de l'en-tête (16 octets à l'offset 20) à partir des
tuiles du zoom maximal. Elle demande confirmation, sauf avec --oui. Travailler sur une copie.
"""

import argparse
import hashlib
import math
import os
import struct
import sys

MAGIC = b"GVT1"
HEADER = struct.Struct("<4sHHBBHIIiiii")  # 36 octets, même format que osm_pbf_to_gvt.py
INDEX = struct.Struct("<QII")             # clé, décalage, taille
BBOX_OFFSET = 20
CACHE_LIMIT = 65536
CHUNK = 65536                              # entrées lues par bloc : l'index n'est jamais chargé en entier


def read_header(f):
    f.seek(0)
    raw = f.read(HEADER.size)
    if len(raw) != HEADER.size:
        raise SystemExit("fichier trop court pour un en-tête GVT1")
    h = HEADER.unpack(raw)
    if h[0] != MAGIC:
        raise SystemExit(f"signature inattendue : {h[0]!r}")
    return {"version": h[1], "tile_size": h[2], "zmin": h[3], "zmax": h[4], "n_tiles": h[6],
            "index_offset": h[7], "bbox": [h[8] / 1e7, h[9] / 1e7, h[10] / 1e7, h[11] / 1e7]}


def scan_index(f, header, file_size):
    """Parcourt l'index par blocs ; renvoie les statistiques par zoom et les anomalies."""
    n, base = header["n_tiles"], header["index_offset"]
    index_end = base + n * INDEX.size
    zooms = {}
    big = []
    anomalies = 0
    previous = -1
    f.seek(base)
    done = 0
    while done < n:
        count = min(CHUNK, n - done)
        raw = f.read(count * INDEX.size)
        if len(raw) != count * INDEX.size:
            raise SystemExit("index tronqué")
        for key, offset, size in INDEX.iter_unpack(raw):
            z, x, y = key >> 32, (key >> 16) & 0xFFFF, key & 0xFFFF
            if key <= previous or size == 0 or offset < index_end or offset + size > file_size \
                    or not header["zmin"] <= z <= header["zmax"] or x >= (1 << z) or y >= (1 << z):
                anomalies += 1
            previous = key
            s = zooms.setdefault(z, {"tiles": 0, "x": [x, x], "y": [y, y], "max": 0})
            s["tiles"] += 1
            s["x"] = [min(s["x"][0], x), max(s["x"][1], x)]
            s["y"] = [min(s["y"][0], y), max(s["y"][1], y)]
            s["max"] = max(s["max"], size)
            if size > CACHE_LIMIT:
                big.append((z, x, y, size))
        done += count
    return zooms, big, anomalies


def tile_lon(x, z):
    return x / (1 << z) * 360.0 - 180.0


def tile_lat(y, z):
    return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / (1 << z)))))


def bbox_from_tiles(zooms, zmax):
    s = zooms[zmax]
    return [tile_lon(s["x"][0], zmax), tile_lat(s["y"][1] + 1, zmax),
            tile_lon(s["x"][1] + 1, zmax), tile_lat(s["y"][0], zmax)]


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gvt")
    ap.add_argument("--no-sha", action="store_true", help="ne pas calculer le sha256")
    ap.add_argument("--patch-bbox", action="store_true", help="réécrire l'emprise de l'en-tête")
    ap.add_argument("--oui", action="store_true", help="ne pas demander confirmation avant d'écrire")
    args = ap.parse_args()

    size = os.path.getsize(args.gvt)
    with open(args.gvt, "rb") as f:
        header = read_header(f)
        zooms, big, anomalies = scan_index(f, header, size)

    print(f"Fichier : {args.gvt}")
    print(f"Taille  : {size:,} octets ({size / 1e9:.3f} Go)")
    if not args.no_sha:
        print(f"sha256  : {sha256_of(args.gvt)}")
    print(f"En-tête : version {header['version']}, zooms {header['zmin']} à {header['zmax']}, "
          f"{header['n_tiles']:,} tuiles, index à l'octet {header['index_offset']}")
    print(f"Emprise de l'en-tête (ouest, sud, est, nord) : {header['bbox']}")
    print(f"Index   : {'ordre strict et bornes valides' if anomalies == 0 else str(anomalies) + ' ANOMALIE(S)'}")
    print("Tuiles par zoom (x min-max, y min-max, plus grande tuile) :")
    for z in sorted(zooms):
        s = zooms[z]
        print(f"  z{z:02d} : {s['tiles']:,} tuiles, x {s['x'][0]}-{s['x'][1]}, y {s['y'][0]}-{s['y'][1]}, "
              f"max {s['max']:,} octets")
    print(f"Tuiles de plus de {CACHE_LIMIT:,} octets : {len(big)}")
    for z, x, y, sz in sorted(big, key=lambda t: -t[3])[:50]:
        print(f"  z{z}/{x}/{y} : {sz:,} octets")

    real = bbox_from_tiles(zooms, header["zmax"])
    print(f"Emprise des tuiles du zoom {header['zmax']} (alignée sur les tuiles) : "
          f"{[round(v, 7) for v in real]}")

    if anomalies:
        print("Index en anomalie : aucune écriture proposée.", file=sys.stderr)
        return 1
    if args.patch_bbox:
        new = [int(round(v * 1e7)) for v in real]
        print(f"\nAncienne emprise : {header['bbox']}\nNouvelle emprise : {[v / 1e7 for v in new]}")
        if not args.oui and input("Écrire dans le fichier ? (oui/non) ").strip().lower() != "oui":
            print("Rien n'a été écrit.")
            return 0
        with open(args.gvt, "r+b") as f:
            f.seek(BBOX_OFFSET)
            f.write(struct.pack("<iiii", *new))
        print("Emprise réécrite (16 octets à l'offset 20).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
