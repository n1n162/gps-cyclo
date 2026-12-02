#!/usr/bin/env python3
"""Test de tools/inspect_gvt.py : lecture seule, détection d'index corrompu, correction de l'emprise.
Usage : test_inspect_gvt.py fichier.gvt   (une copie est modifiée, jamais l'original)"""

import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "inspect_gvt.py")


def run(*args):
    return subprocess.run([sys.executable, TOOL, *args], capture_output=True, text=True)


def expected_bbox(path):
    with open(path, "rb") as f:
        raw = f.read(36)
        _, _, _, _, zmax, _, n, base = struct.unpack_from("<4sHHBBHII", raw, 0)
        f.seek(base)
        xs, ys = [], []
        for key, _, _ in struct.iter_unpack("<QII", f.read(n * 16)):
            if key >> 32 == zmax:
                xs.append((key >> 16) & 0xFFFF)
                ys.append(key & 0xFFFF)
    side = 1 << zmax
    lon = lambda x: x / side * 360.0 - 180.0
    lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / side))))
    return [int(round(v * 1e7)) for v in (lon(min(xs)), lat(max(ys) + 1), lon(max(xs) + 1), lat(min(ys)))]


def main():
    source = sys.argv[1]
    with tempfile.TemporaryDirectory(prefix="test_inspect_gvt_") as tmp:
        copy = os.path.join(tmp, "copie.gvt")
        shutil.copyfile(source, copy)
        original = open(copy, "rb").read()

        # 1) Lecture seule : le fichier n'est pas modifié.
        r = run(copy, "--no-sha")
        assert r.returncode == 0, r.stderr
        assert "ordre strict et bornes valides" in r.stdout, r.stdout
        assert open(copy, "rb").read() == original, "l'inspection ne doit rien écrire"

        # 2) --patch-bbox sans confirmation positive : rien n'est écrit.
        r = subprocess.run([sys.executable, TOOL, copy, "--no-sha", "--patch-bbox"],
                           input="non\n", capture_output=True, text=True)
        assert r.returncode == 0 and open(copy, "rb").read() == original, "refus de confirmation ignoré"

        # 3) Emprise fausse puis corrigée : seuls les 16 octets de l'emprise changent.
        wrong = bytearray(original)
        wrong[20:36] = struct.pack("<iiii", -200000000, 310000000, 290000000, 580000000)
        open(copy, "wb").write(wrong)
        r = run(copy, "--no-sha", "--patch-bbox", "--oui")
        assert r.returncode == 0, r.stderr
        patched = open(copy, "rb").read()
        assert len(patched) == len(original)
        assert patched[:20] == original[:20] and patched[36:] == original[36:], "octets hors emprise modifiés"
        got = list(struct.unpack_from("<iiii", patched, 20))
        want = expected_bbox(copy)
        assert got == want, (got, want)

        # 4) Index corrompu : anomalie signalée, aucune écriture.
        bad = bytearray(original)
        index_offset = struct.unpack_from("<I", bad, 16)[0]
        struct.pack_into("<I", bad, index_offset + 8, 0)   # décalage de la 1re entrée dans l'index
        open(copy, "wb").write(bad)
        r = run(copy, "--no-sha", "--patch-bbox", "--oui")
        assert r.returncode == 1 and "ANOMALIE" in r.stdout, (r.returncode, r.stdout)
        assert open(copy, "rb").read() == bytes(bad), "aucune écriture attendue sur un index en anomalie"

    print("OK inspection GVT1 : lecture seule, confirmation, correction de l'emprise, index corrompu")


if __name__ == "__main__":
    main()
