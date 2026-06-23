# Narra

Tools helper produksi Buka Berkas. Ubah `narasi.json` → aset video siap CapCut.

**Mulai dari `CLAUDE.md`** untuk konteks lengkap & status.

## Quick start
```bash
# setup (sekali) — Mac M2
brew install ffmpeg
pip3 install playwright --break-system-packages
python3 -m playwright install chromium

# jalanin
python build.py --judul "Contoh - Sumpah yang Diingkari"
```

## Struktur
- `config/` — knob tuning (dna.json, motion.json). Sering disentuh.
- `core/` — mesin dasar. Jarang disentuh.
- `renderers/` — per tipe aset (ken_burns, reveal, data).
- `konten/{judul}/` — proyek video: narasi.json + images/ + output/.
- `SPEC-narasi-json.md` — format input.

## Status singkat
- ✅ Reveal sebab-akibat & perbandingan (teruji), core pipeline, shot-list, durasi
- ⛔ Reveal proses/struktur/angka, Ken Burns (lihat CLAUDE.md)
