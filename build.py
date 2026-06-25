#!/usr/bin/env python3
"""
Narra — build tool helper produksi Buka Berkas.

Batch build (seluruh proyek):
    python build.py --judul "Sumpah yang Diingkari"
    python build.py --judul "..." --only reveal      # render satu tipe saja
    python build.py --judul "..." --format short     # format 9:16

Ad-hoc inject (satu shot tanpa konteks bab penuh):
    python build.py --image gambar.jpg               # illustration, weight medium default
    python build.py --input shot.json                # reveal (atau illustration + weight dari JSON)
    python build.py --input shot.json --image gambar.jpg   # illustration dengan JSON eksplisit
    python build.py --input shot.json --output /path/hasil  # override folder output

Membaca (batch): konten/{judul}/narasi.json
Output  (batch): konten/{judul}/output/{illustration,reveal}/... + shot-list.txt
Output (ad-hoc): adhoc/{timestamp}/ (default, flat — tanpa subfolder bab) atau --output
"""
import argparse
import json
from pathlib import Path

from core.dispatcher import build, build_adhoc

NARRA_ROOT = Path(__file__).parent.resolve()


def main():
    ap = argparse.ArgumentParser(description="Narra — render aset Buka Berkas dari narasi.json")

    ap.add_argument("--judul",  help="nama folder di konten/ (batch build)")
    ap.add_argument("--input",  help="path json shot tunggal, objek telanjang (ad-hoc inject)")
    ap.add_argument("--image",  help="path gambar (ad-hoc illustration)")
    ap.add_argument("--output", help="folder output (ad-hoc, default: adhoc/{timestamp})")
    ap.add_argument("--only",   choices=["illustration", "reveal", "data"],
                    help="render satu tipe saja (hanya untuk --judul)")
    ap.add_argument("--format", choices=["long", "short"], default="long",
                    help="format output: long=16:9 (default), short=9:16")
    ap.add_argument("--wpm-heavy",  type=int, help="override wpm heavy")
    ap.add_argument("--wpm-medium", type=int, help="override wpm medium")
    ap.add_argument("--wpm-light",  type=int, help="override wpm light")
    args = ap.parse_args()

    wpm_override = {}
    if args.wpm_heavy:  wpm_override["heavy"]  = args.wpm_heavy
    if args.wpm_medium: wpm_override["medium"] = args.wpm_medium
    if args.wpm_light:  wpm_override["light"]  = args.wpm_light

    is_adhoc = bool(args.input or args.image)

    if args.judul and is_adhoc:
        ap.error("--judul tidak bisa dipakai bersama --input / --image")

    elif args.judul:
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
            # --image only: implicit illustration tanpa JSON, weight di-default ke medium di build_adhoc
            shot = {"type": "illustration", "text": ""}
        build_adhoc(
            shot, NARRA_ROOT,
            image_path=args.image,
            out_dir=args.output,
            fmt=args.format,
            wpm_override=wpm_override or None,
        )

    else:
        ap.error("butuh minimal --input atau --image (ad-hoc), atau --judul (batch build)")


if __name__ == "__main__":
    main()
