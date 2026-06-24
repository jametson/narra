"""
core/dispatcher.py — otak Narra.
Baca narasi.json, loop tiap shot, lempar ke renderer sesuai `type`.

Status: kerangka + bagian fungsional (json_reader, duration, shot_list sudah jalan).
Bagian render (ken_burns, reveal) memanggil renderer yang akan diisi saat Vibe Code.
"""
import json
from pathlib import Path

from .json_reader import baca_narasi, urutan_global
from .shot_list import buat_shot_list
from renderers.reveal.reveal import render_reveal
from renderers.ken_burns.ken_burns import render_illustration, reset_alternate_counter


def load_config(narra_root: Path):
    dna = json.loads((narra_root / "config" / "dna.json").read_text(encoding="utf-8"))
    motion = json.loads((narra_root / "config" / "motion.json").read_text(encoding="utf-8"))
    return dna, motion


def build(judul: str, narra_root: Path, only: str = None, wpm_override: dict = None, fmt: str = "long"):
    """
    judul = nama folder di konten/
    only  = None (semua) | 'illustration' | 'reveal' | 'data'  (filter tipe)
    fmt   = 'long' (16:9, default) | 'short' (9:16)
    """
    konten = narra_root / "konten" / judul
    narasi_path = konten / "narasi.json"
    assert narasi_path.exists(), f"narasi.json tidak ada di {konten}"

    data = baca_narasi(narasi_path)
    dna, motion = load_config(narra_root)
    if wpm_override:
        motion["wpm"].update(wpm_override)

    reset_alternate_counter()  # counter medium alternate deterministik per-run

    out = konten / "output"
    (out / "illustration").mkdir(parents=True, exist_ok=True)
    (out / "reveal").mkdir(parents=True, exist_ok=True)

    skipped = []
    urut = list(urutan_global(data))

    for no_bab, no_shot, shot in urut:
        t = shot["type"]
        if only and t != only:
            continue

        if t == "illustration":
            img_dir = konten / "images" / f"bab{no_bab}"
            img = next(
                (img_dir / f"{no_shot}{ext}" for ext in (".jpg", ".jpeg")
                 if (img_dir / f"{no_shot}{ext}").exists()),
                None,
            )
            if img is None:
                skipped.append(f"bab{no_bab}/shot{no_shot} (cari: {no_shot}.jpg/.jpeg)")
                continue
            render_illustration(img, shot, no_bab, no_shot, dna, motion, out / "illustration" / f"bab{no_bab}", fmt=fmt)

        elif t == "reveal":
            render_reveal(shot, no_bab, no_shot, dna, motion, out / "reveal")

        elif t == "data":
            print(f"[data] bab{no_bab}/shot{no_shot}  (FASE MENDATANG, di-skip)")

    # shot-list selalu dibuat (sudah fungsional)
    sl = buat_shot_list(data, urut, motion, skipped)
    (out / "shot-list.txt").write_text(sl, encoding="utf-8")
    print(f"\n✓ shot-list.txt ditulis: {out/'shot-list.txt'}")
    if skipped:
        print(f"⚠ {len(skipped)} gambar tidak ditemukan (lihat shot-list).")
