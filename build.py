#!/usr/bin/env python3
"""
Narra — build tool helper produksi Buka Berkas.

Gunakan --mode sebagai sumbu utama:
    python build.py --mode pipeline --judul "Sumpah yang Diingkari"
    python build.py --mode pipeline --judul "..." --only reveal
    python build.py --mode pipeline --judul "..." --format short

    python build.py --mode kenburns --image gambar.jpg
    python build.py --mode kenburns --image gambar.jpg --config shot.json
    python build.py --mode reveal   --config shot.json

Backward-compat (--mode implisit, selama transisi):
    python build.py --judul "..."          # → pipeline
    python build.py --image gambar.jpg     # → kenburns (legacy)
    python build.py --input shot.json      # → reveal/kenburns (legacy)

Lihat CLI-CONTRACT.md untuk cetak biru lengkap.
"""
import argparse
import json
from pathlib import Path

from core.dispatcher import build, build_adhoc

NARRA_ROOT = Path(__file__).parent.resolve()

# Registry mode eksplisit — nambah mode = daftarin di sini + tentuin logikanya.
# BUKAN auto-discovery. Lihat CLI-CONTRACT.md untuk kontrak tiap mode.
MODE_REGISTRY = {
    "pipeline": "Batch build dari narasi.json utuh via --judul",
    "kenburns": "Render satu illustration Ken Burns via --image",
    "reveal":   "Render satu reveal shot via --config",
    "anim":     "Animasi elemen PNG via --image (belum tersedia)",
}


# ------------------------------------------------------------------ #
# Config contracts + single gate (sesuai CLI-CONTRACT.md)             #
# ------------------------------------------------------------------ #

# Reveal patterns yang valid — harus sync dengan POLA_DIDUKUNG di reveal.py.
_REVEAL_PATTERNS = {"sebab-akibat", "perbandingan", "proses", "struktur", "angka", "dramatic"}

# Field yang diizinkan per pattern reveal.
# 'text' disertakan di semua pattern: ada di format narasi.json existing dan tidak merusak renderer.
_REVEAL_FIELD_CONTRACTS = {
    "sebab-akibat": {"pattern", "points", "text"},
    "perbandingan": {"pattern", "left", "right", "text"},
    "proses":       {"pattern", "steps", "text"},
    "struktur":     {"pattern", "root", "children", "text"},
    "angka":        {"pattern", "value", "label", "accent", "text"},
    "dramatic":     {"pattern", "words", "text"},
}

# Kontrak config mode lepasan (non-pipeline).
# required: field WAJIB ada.  allowed: semua field yang boleh ada (field di luar = reject).
# pipeline tidak lewat gate ini — narasi.json nested, kontrak berbeda.
# anim: kontrak terdaftar sekarang meski renderer belum ada, biar pas diimplementasi langsung kepakai.
_CONFIG_CONTRACTS = {
    "kenburns": {"required": set(),  "allowed": {"weight", "motion", "anchor", "text"}},
    "anim":     {"required": set(),  "allowed": {"anim", "direction"}},
    # reveal ditangani terpisah di gate karena allowed-nya per-pattern
}


def validate_config(mode, cfg, ap):
    """
    Single config gate — semua config mode lepasan lewat sini sebelum ke renderer.
    Nambah hal lintas-mode (field umum baru, versioning) = sentuh satu fungsi ini.

    Versioning: SKIP untuk sekarang.
    Titik colok: di sinilah versioning dicolok kalau Narra jadi produk umum.
    Aturan implisit yang dikunci sekarang untuk retrofit murah nanti:
      config tanpa field 'version' = v1 (versi awal, valid selamanya).
      Saat versioning diimplementasi: tambah cek + konversi 'version' di sini,
      semua mode otomatis kebagian tanpa sentuh masing-masing handler.

    Mengembalikan cfg yang sudah divalidasi (tidak dimodifikasi).
    Memanggil ap.error() langsung (exit dengan pesan jelas) kalau ada pelanggaran.
    """
    # --- 'type' selalu DITOLAK di semua config mode lepasan ---
    # Mode dari flag yang menentukan tipe eksekusi, bukan dari dalam config.
    if "type" in cfg:
        ap.error(
            f"field 'type' tidak boleh ada di config --mode {mode}. "
            f"Mode dari flag yang menentukan tipe eksekusi — hapus field 'type' dari --config."
        )

    # --- reveal: validasi per-pattern ---
    if mode == "reveal":
        pattern = cfg.get("pattern")
        if not pattern:
            ap.error("config --mode reveal wajib punya field 'pattern'.")
        if pattern not in _REVEAL_PATTERNS:
            ap.error(
                f"'pattern': '{pattern}' tidak dikenal. "
                f"Pattern yang valid: {', '.join(sorted(_REVEAL_PATTERNS))}."
            )
        allowed = _REVEAL_FIELD_CONTRACTS[pattern]
        unknown = set(cfg) - allowed
        if unknown:
            ap.error(
                f"field tidak dikenal di config reveal/'{pattern}': "
                f"{', '.join(sorted(unknown))}. "
                f"Field yang diizinkan: {', '.join(sorted(allowed))}."
            )
        return cfg

    # --- mode lain (kenburns, anim): required + allowed ---
    contract = _CONFIG_CONTRACTS.get(mode)
    if contract is None:
        return cfg  # mode tanpa kontrak config (pipeline)

    required = contract["required"]
    allowed  = contract["allowed"]

    missing = required - set(cfg)
    if missing:
        ap.error(
            f"config --mode {mode} kekurangan field wajib: {', '.join(sorted(missing))}."
        )

    unknown = set(cfg) - allowed - required
    if unknown:
        ap.error(
            f"field tidak dikenal di config --mode {mode}: "
            f"{', '.join(sorted(unknown))}. "
            f"Field yang diizinkan: {', '.join(sorted(allowed | required)) or '(tidak ada)'}."
        )

    return cfg


# ------------------------------------------------------------------ #
# Argparse + routing                                                   #
# ------------------------------------------------------------------ #

def main():
    ap = argparse.ArgumentParser(
        description="Narra — render aset Buka Berkas dari narasi.json",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # --- core args (lintas mode) ---
    ap.add_argument("--mode",   choices=list(MODE_REGISTRY), default=None,
                    help="jalur eksekusi: " + " | ".join(MODE_REGISTRY))
    ap.add_argument("--format", choices=["long", "short"], default="long",
                    help="dimensi output: long=16:9 (default), short=9:16")
    ap.add_argument("--output", help="folder output (opsional, default per-mode)")
    ap.add_argument("--config", help="path JSON parameter shot (kenburns opsional, reveal wajib)")

    # --- per-mode: pipeline ---
    ap.add_argument("--judul",  help="nama folder di konten/ (--mode pipeline)")
    ap.add_argument("--only",   choices=["illustration", "reveal", "data"],
                    help="render satu tipe saja (--mode pipeline)")

    # --- per-mode: wpm tuning (pipeline) ---
    ap.add_argument("--wpm-heavy",  type=int, help="override wpm heavy")
    ap.add_argument("--wpm-medium", type=int, help="override wpm medium")
    ap.add_argument("--wpm-light",  type=int, help="override wpm light")

    # --- per-mode: kenburns / anim ---
    ap.add_argument("--image",  help="path gambar input (--mode kenburns / anim)")

    # --- legacy ad-hoc (backward-compat, sebelum --mode ada) ---
    ap.add_argument("--input",  help="[legacy] path json shot tunggal — pakai --mode reveal/kenburns")

    args = ap.parse_args()

    wpm_override = {}
    if args.wpm_heavy:  wpm_override["heavy"]  = args.wpm_heavy
    if args.wpm_medium: wpm_override["medium"] = args.wpm_medium
    if args.wpm_light:  wpm_override["light"]  = args.wpm_light

    # --- routing ---
    if args.mode == "pipeline":
        _run_pipeline(ap, args, wpm_override)
    elif args.mode == "kenburns":
        _run_kenburns(ap, args, wpm_override)
    elif args.mode == "reveal":
        _run_reveal(ap, args, wpm_override)
    elif args.mode == "anim":
        _run_anim(ap)
    else:
        # mode None → backward-compat: routing lama berlaku selama transisi
        _run_legacy(ap, args, wpm_override)


# ------------------------------------------------------------------ #
# Mode handlers                                                        #
# ------------------------------------------------------------------ #

def _run_pipeline(ap, args, wpm_override):
    """--mode pipeline: batch build dari narasi.json via --judul."""
    if not args.judul:
        ap.error("--mode pipeline membutuhkan --judul")
    if args.input or args.image:
        ap.error("--input / --image tidak berlaku di --mode pipeline")
    if args.config:
        ap.error("--config tidak berlaku di --mode pipeline")
    build(args.judul, NARRA_ROOT, only=args.only,
          wpm_override=wpm_override or None, fmt=args.format)


def _run_kenburns(ap, args, wpm_override):
    """--mode kenburns: render satu illustration Ken Burns dari --image."""
    if not args.image:
        ap.error("--mode kenburns membutuhkan --image")
    if args.only:
        ap.error("--only tidak berlaku di --mode kenburns")
    if args.judul:
        ap.error("--judul tidak berlaku di --mode kenburns")
    if args.input:
        ap.error("--input tidak berlaku di --mode kenburns (gunakan --config)")

    shot = {"type": "illustration", "text": ""}

    if args.config:
        cfg = _load_config_json(ap, args.config)
        validate_config("kenburns", cfg, ap)
        shot = {**shot, **cfg}

    build_adhoc(shot, NARRA_ROOT,
                image_path=args.image,
                out_dir=args.output,
                fmt=args.format,
                wpm_override=wpm_override or None)


def _run_reveal(ap, args, wpm_override):
    """--mode reveal: render satu reveal shot dari --config."""
    if not args.config:
        ap.error("--mode reveal membutuhkan --config")
    if args.only:
        ap.error("--only tidak berlaku di --mode reveal")
    if args.judul:
        ap.error("--judul tidak berlaku di --mode reveal")
    if args.input:
        ap.error("--input tidak berlaku di --mode reveal (gunakan --config)")
    if args.image:
        ap.error("--image tidak berlaku di --mode reveal (reveal tidak butuh gambar)")

    cfg = _load_config_json(ap, args.config)
    validate_config("reveal", cfg, ap)
    shot = {"type": "reveal", **cfg}

    build_adhoc(shot, NARRA_ROOT,
                image_path=None,
                out_dir=args.output,
                fmt=args.format,
                wpm_override=wpm_override or None)


def _run_anim(ap):
    """--mode anim: renderer element belum tersedia."""
    ap.error("--mode anim belum tersedia (renderer element belum diimplementasi)")


def _load_config_json(ap, path_str):
    """Baca dan parse JSON dari path string; error jelas kalau tidak ada."""
    p = Path(path_str)
    if not p.exists():
        ap.error(f"--config tidak ditemukan: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ #
# Legacy backward-compat (akan dihapus saat semua jalur migrasi)      #
# ------------------------------------------------------------------ #

def _run_legacy(ap, args, wpm_override):
    """
    Backward-compat: routing lama sebelum --mode diwajibkan.
    --judul → pipeline; --input/--image → ad-hoc; keduanya kosong → error.
    Config legacy TIDAK lewat validate_config — jalur ini bebas dari kontrak baru.
    Akan dihapus saat semua jalur sudah dimigrasi ke --mode.
    """
    is_adhoc = bool(args.input or args.image)

    if args.judul and is_adhoc:
        ap.error("--judul tidak bisa dipakai bersama --input / --image")

    elif args.judul:
        # --judul tanpa --mode → pipeline implisit
        build(args.judul, NARRA_ROOT, only=args.only,
              wpm_override=wpm_override or None, fmt=args.format)

    elif is_adhoc:
        if args.only:
            ap.error("--only tidak berlaku di jalur ad-hoc (ad-hoc selalu render satu shot)")
        if args.input:
            input_path = Path(args.input)
            if not input_path.exists():
                ap.error(f"--input tidak ditemukan: {input_path}")
            shot = json.loads(input_path.read_text(encoding="utf-8"))
        else:
            # --image only: implicit illustration, weight di-default ke medium di build_adhoc
            shot = {"type": "illustration", "text": ""}
        build_adhoc(
            shot, NARRA_ROOT,
            image_path=args.image,
            out_dir=args.output,
            fmt=args.format,
            wpm_override=wpm_override or None,
        )

    else:
        ap.error("butuh --mode (pipeline/kenburns/reveal/anim), --judul, atau --input/--image")


if __name__ == "__main__":
    main()
