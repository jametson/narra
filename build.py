#!/usr/bin/env python3
"""
Narra — build tool helper produksi Buka Berkas.

Pakai:
    python build.py --judul "Sumpah yang Diingkari"
    python build.py --judul "..." --only reveal      # render satu tipe saja
    python build.py --judul "..." --only illustration

Membaca: konten/{judul}/narasi.json
Output : konten/{judul}/output/{illustration,reveal}/... + shot-list.txt
"""
import argparse
from pathlib import Path

from core.dispatcher import build

NARRA_ROOT = Path(__file__).parent.resolve()


def main():
    ap = argparse.ArgumentParser(description="Narra — render aset Buka Berkas dari narasi.json")
    ap.add_argument("--judul", required=True, help="nama folder di konten/")
    ap.add_argument("--only", choices=["illustration", "reveal", "data"],
                    help="render satu tipe saja (default: semua)")
    ap.add_argument("--format", choices=["long", "short"], default="long",
                    help="format output: long=16:9 (default), short=9:16")
    ap.add_argument("--wpm-heavy", type=int, help="override wpm heavy")
    ap.add_argument("--wpm-medium", type=int, help="override wpm medium")
    ap.add_argument("--wpm-light", type=int, help="override wpm light")
    args = ap.parse_args()

    wpm_override = {}
    if args.wpm_heavy:  wpm_override["heavy"] = args.wpm_heavy
    if args.wpm_medium: wpm_override["medium"] = args.wpm_medium
    if args.wpm_light:  wpm_override["light"] = args.wpm_light

    build(args.judul, NARRA_ROOT, only=args.only,
          wpm_override=wpm_override or None, fmt=args.format)


if __name__ == "__main__":
    main()
