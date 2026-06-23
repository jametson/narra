"""
core/shot_list.py — hasilkan shot-list.txt kebaca manusia (panduan editing CapCut).
Diimplementasi penuh.
"""
from .duration import durasi_shot


def buat_shot_list(data, urutan, motion_cfg, skipped=None):
    """
    urutan = iterable (no_bab, no_shot, shot)
    Kembalikan string siap tulis ke shot-list.txt
    """
    skipped = skipped or []
    baris = []
    baris.append(f"SHOT LIST — {data.get('video','(tanpa judul)')}")
    baris.append("=" * 60)
    baris.append("Urutan global. Susun di CapCut sesuai urutan ini.\n")

    bab_terakhir = None
    for no_bab, no_shot, shot in urutan:
        if no_bab != bab_terakhir:
            nama = data["bab"][no_bab].get("nama", "")
            baris.append(f"\n── BAB {no_bab}: {nama} ──")
            bab_terakhir = no_bab

        t = shot["type"]
        if t == "illustration":
            d = durasi_shot(shot["text"], shot["weight"], motion_cfg)
            mot = shot.get("motion", f"(default {shot['weight']})")
            baris.append(
                f"  [{no_shot}] ILUSTRASI · {shot['weight']} · ~{d['total']}s · motion: {mot}"
            )
            baris.append(f"      file: output/illustration/bab{no_bab}/{no_shot}.mp4")
            baris.append(f"      teks: {shot['text']}")
        elif t == "reveal":
            p = shot["pattern"]
            njpoin = _hitung_poin(shot)
            baris.append(f"  [{no_shot}] REVEAL:{p} · {njpoin} elemen · (durasi diatur di CapCut)")
            baris.append(f"      file: output/reveal/bab{no_bab}/{no_shot}_poin1..{njpoin}.mov")
            baris.append(f"      teks: {shot['text']}")
        elif t == "data":
            baris.append(f"  [{no_shot}] DATA:{shot.get('jenis','?')} · (fase mendatang)")
            baris.append(f"      teks: {shot['text']}")

    if skipped:
        baris.append("\n" + "=" * 60)
        baris.append("⚠ GAMBAR TIDAK DITEMUKAN (di-skip):")
        for s in skipped:
            baris.append(f"  - {s}")

    return "\n".join(baris) + "\n"


def _hitung_poin(shot):
    p = shot["pattern"]
    if p == "sebab-akibat":
        return len(shot.get("points", []))
    if p == "proses":
        return len(shot.get("steps", []))
    if p == "perbandingan":
        return 2
    if p == "struktur":
        return 1 + len(shot.get("children", []))
    if p == "angka":
        return 1
    return 1
