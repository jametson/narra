# Narra

Tools helper produksi Buka Berkas. Ubah `narasi.json` → aset video siap CapCut.

**Mulai dari `CLAUDE.md`** untuk konteks lengkap & status.

## Quick start
```bash
# setup (sekali) — Mac M2
brew install ffmpeg
pip3 install playwright --break-system-packages
python3 -m playwright install chromium

# pipeline (batch build)
python build.py --mode pipeline --judul "test"
python build.py --mode pipeline --judul "test" --format short   # output 9:16

# mode lepasan (satu shot)
python build.py --mode kenburns --image gambar.jpg              # illustration, weight medium
python build.py --mode reveal   --config shot.json              # reveal dari config JSON

# backward-compat (masih jalan, tanpa --mode)
python build.py --judul "test"
python build.py --image gambar.jpg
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
- ✅ CLI `--mode` based (pipeline/kenburns/reveal/anim) — single config gate, kontrak field per-mode
- ⛔ Mini-tool `element` (`--mode anim`) — PNG transparan → animasi. BERIKUTNYA.
- ⛔ `renderers/data/` (bar/timeline/peta) — fase mendatang, belum didesain
