"""
core/json_reader.py — baca & validasi narasi.json, ratakan jadi urutan global.
Diimplementasi penuh (parsing deterministik).
"""
import json
from pathlib import Path


POLA_REVEAL = {"sebab-akibat", "proses", "perbandingan", "struktur", "angka", "dramatic"}
TIPE_SAH = {"illustration", "reveal", "data"}


def baca_narasi(path) -> dict:
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    validasi(data)
    return data


def validasi(data: dict):
    assert "bab" in data, "narasi.json wajib punya 'bab'"
    for no_bab, bab in data["bab"].items():
        assert "shots" in bab, f"bab {no_bab} tanpa 'shots'"
        for no_shot, shot in bab["shots"].items():
            t = shot.get("type")
            assert t in TIPE_SAH, f"bab{no_bab}/shot{no_shot}: type '{t}' tidak sah"
            assert "text" in shot, f"bab{no_bab}/shot{no_shot}: tanpa 'text'"
            if t == "illustration":
                assert "weight" in shot, f"bab{no_bab}/shot{no_shot}: illustration tanpa 'weight'"
                assert "visual" in shot, f"bab{no_bab}/shot{no_shot}: illustration tanpa 'visual'"
            elif t == "reveal":
                p = shot.get("pattern")
                assert p in POLA_REVEAL, f"bab{no_bab}/shot{no_shot}: pattern '{p}' tidak sah"


def urutan_global(data: dict):
    """
    Yield (no_bab, no_shot, shot) dalam urutan: bab naik, lalu shot naik.
    Nomor dipertahankan apa adanya (boleh 'lompat' di tipe tertentu — itu disengaja).
    """
    for no_bab in sorted(data["bab"].keys(), key=lambda x: int(x)):
        bab = data["bab"][no_bab]
        for no_shot in sorted(bab["shots"].keys(), key=lambda x: int(x)):
            yield no_bab, no_shot, bab["shots"][no_shot]


if __name__ == "__main__":
    import sys
    d = baca_narasi(sys.argv[1] if len(sys.argv) > 1 else "konten/Contoh - Sumpah yang Diingkari/narasi.json")
    print("Valid ✓  video:", d.get("video"))
    for nb, ns, s in urutan_global(d):
        label = s["type"] if s["type"] != "reveal" else f"reveal:{s['pattern']}"
        print(f"  bab{nb}/shot{ns}  [{label}]  {s['text'][:50]}...")
