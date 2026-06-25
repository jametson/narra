# Narra

Tools helper produksi Buka Berkas. Ubah `narasi.json` → aset video siap CapCut.

**Mulai dari `CLAUDE.md`** untuk konteks lengkap & status.

## Quick start
```bash
# setup (sekali) — Mac M2
brew install ffmpeg
pip3 install playwright --break-system-packages
python3 -m playwright install chromium

# batch build
python build.py --judul "test"
python build.py --judul "test" --format short   # output 9:16

# ad-hoc inject (satu shot, tanpa konteks bab)
python build.py --image gambar.jpg              # illustration, weight medium default
python build.py --input shot.json               # reveal atau illustration dari JSON
```

## Struktur
- `config/` — knob tuning (dna.json, motion.json). Sering disentuh.
- `core/` — mesin dasar. Jarang disentuh.
- `renderers/` — per tipe aset (ken_burns, reveal, data).
- `konten/{judul}/` — proyek video: narasi.json + images/ + output/.
- `SPEC-narasi-json.md` — format input.

## Status singkat
- ✅ Pipeline inti selesai: Ken Burns (illustration → MP4, long & short) + Reveal 6 pola (sebab-akibat, perbandingan, proses, struktur, angka, dramatic) + shot-list
- ✅ Ad-hoc inject (`--image` / `--input`) — render satu shot flat ke `adhoc/{timestamp}/`, tanpa konteks bab
- ⛔ `renderers/data/` (bar/timeline/peta) — fase mendatang, belum didesain
