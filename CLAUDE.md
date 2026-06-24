# CLAUDE.md — Narra

Baca file ini lebih dulu sebelum mengerjakan apa pun. Berisi seluruh konteks & keputusan yang sudah dikunci. **Jangan mengubah keputusan yang sudah final di sini tanpa diminta.** Banyak hal sudah diputuskan lewat diskusi panjang; tugasmu **melanjutkan**, bukan mendesain ulang.

## Apa itu Narra

Tools helper produksi untuk channel YouTube **Buka Berkas** (sejarah investigatif Indonesia, persona "arsiparis dingin" — forensik, berbasis bukti, bukan sensasional). Narra mengubah satu file `narasi.json` menjadi aset video siap tempel di CapCut. **Ini tools helper internal, bukan produk.** Prioritas: **simpel, gampang di-adjust, jangan over-engineer.** Jangan tambah database, API, plugin system rumit, atau abstraksi untuk fitur yang belum ada.

Pemilik: data engineer berpengalaman, Mac M2 16GB, CapCut desktop v8.8.0, output Full HD 30fps. Komunikasi santai bahasa Indonesia.

## Alur besar

```
Naskah → Layer 4 (AI, di luar Narra) → narasi.json
  → user generate gambar 2K JPG 16:9, taruh di images/bab{N}/{no}.jpg
  → Narra (build.py) baca narasi.json, render aset
  → output/ → tempel & susun di CapCut
```

Narra **murni visual, TANPA audio**. Backsound/voiceover/SFX ditangani user di CapCut.

## Arsitektur 3 lapis (JANGAN diubah)

```
config/      ← KNOB tuning (sering disentuh user). dna.json, motion.json
core/        ← mesin dasar (jarang disentuh). reader, dispatcher, duration, shot_list, encoder, icons
renderers/   ← per tipe (disentuh saat nambah/tweak pola). ken_burns, reveal/, data/
build.py     ← entry point
konten/      ← proyek video (di .gitignore, JANGAN di-commit — file media besar)
```

Prinsip: yang sering diubah (config) terpisah dari yang jarang (core). Semua DNA styling & angka tuning **HARUS** dari `config/`, jangan hardcode di renderer.

## Status komponen — apa yang sudah jadi vs belum

### ✅ SUDAH JADI & TERUJI (jangan tulis ulang, pakai sebagai fondasi)
- `core/duration.py` — hitung durasi dari text+weight+wpm. Final. Tested.
- `core/json_reader.py` — baca & validasi narasi.json, urutan global. Final. Tested.
- `core/shot_list.py` — generate shot-list.txt. Final. Tested.
- `core/dispatcher.py` — kerangka + alur fungsional (loop, skip, shot-list). Bagian render manggil renderer (TODO).
- `core/icons.js` — 1535 icon Lucide lokal (offline). Final.
- `build.py` — entry point. Final.
- `renderers/reveal/engine.html` — render engine reveal. **Pola `sebab-akibat` & `perbandingan` SUDAH JADI & TERUJI** (transparan ProRes 4444 + solid MP4, icon lokal, DNA benar). Output frame kebukti transparan & icon kerender.
- `renderers/reveal/_reveal_render_TESTED.py` — script render reveal yang **sudah terbukti jalan** (Playwright → screenshot → ffmpeg). Ini referensi/working code; integrasikan ke struktur Narra (jadikan `reveal.py` yang dipanggil dispatcher).

### ⛔ BELUM — ini tugas Vibe Code
1. **Integrasi reveal ke dispatcher**: bungkus `_reveal_render_TESTED.py` jadi `renderers/reveal/reveal.py` dengan fungsi `render_reveal(shot, no_bab, no_shot, dna, motion, out_dir)` yang dipanggil dispatcher. Input sekarang dari shot JSON (bukan .txt lama). Output per-poin Cara A: `{no_shot}_poin{X}.mov` (transparan default) atau `.mp4` (solid).
2. **3 pola reveal baru** di `engine.html` + routing: `proses` (rantai HORIZONTAL, panah →), `struktur` (pohon top-down, root+children, maks ~5-6 node), `angka` (angka besar terpusat, fade-in tegas). Lihat `renderers/reveal/patterns/README.md` untuk detail tiap pola. Ikuti pola fungsi `buildChain`/`buildCompare` yang sudah ada.
3. **Ken Burns** (`renderers/ken_burns/ken_burns.py`) — lihat docstring di file itu untuk spesifikasi lengkap. Pertimbangkan ffmpeg `zoompan` filter (lebih cepat di M2 daripada render frame manual).
4. **Sambungkan renderer ke dispatcher** (ganti baris TODO `print(...)` jadi panggilan renderer asli).

### 🔮 FASE MENDATANG (jangan kerjakan sekarang)
- `renderers/data/` — bar, timeline, peta. Belum didesain detail.

## Keputusan terkunci (JANGAN diubah tanpa diminta)

**Reveal — Cara A (freeze):** tiap poin muncul lalu FREEZE (diam). Output per-poin file terpisah. User susun berurutan di CapCut & tarik ujung klip sesuai narasi. Jangan bikin animasi yang loop/hilang — harus muncul lalu diam (freeze bisa ditarik selama apa pun).

**Reveal transparan:** default ProRes 4444 `.mov` (alpha, pix_fmt `yuva444p10le`). Mode solid: MP4 H.264 (`yuv420p`, crf 16) — JANGAN ProRes untuk solid (file membengkak; sudah terbukti 75MB→550KB saat pindah ke MP4). Icon dari `core/icons.js` lokal, JANGAN load Lucide dari internet (sudah terbukti rapuh).

**Ken Burns:**
- zoom SELALU anchor tengah. Tools TIDAK membaca komposisi (Shot Size/Camera Angle ada di dalam string `visual`, murni untuk generate gambar + ilusi arah, bukan field tersendiri).
- motion: prioritas `shot.motion` (eksplisit di JSON) MENANG di atas default. Kalau `motion` kosong → derive dari weight via config: heavy→zoom-in, medium→alternate, light→zoom-out. `alternate` = selang-seling deterministik per kemunculan medium (medium ke-1 in, ke-2 out, ke-3 in, ...) — BUKAN acak, harus reproducible. Semua default ini ada di config/motion.json (ken_burns.motion_default), gampang diubah tanpa sentuh kode.
- kedalaman zoom & easing dari `config/motion.json`. ease-out di ujung (gerak melambat → aman dipotong di CapCut).
- output MP4 solid full screen, TANPA transparansi.

**Durasi (illustration):** dihitung TOOLS dari `text` (jumlah kata) ÷ wpm[weight] + jeda_cerna[weight] + buffer. BUKAN dari AI. wpm **terkalibrasi dari suara asli**: heavy 105, medium 125, light 150 (di `config/motion.json`). Reveal TIDAK pakai durasi (freeze, diatur di CapCut).

**Penomoran:** `narasi.json` nested `bab → shots → {no}`. Nomor shot nyakup SEMUA tipe (illustration/reveal/data) → urutan global tak putus. Nomor boleh "lompat" di folder output per-tipe (disengaja). Gambar dinamai per nomor: `images/bab{N}/{no}.jpg`.

**Gambar tidak ada → skip + laporan** di akhir (sudah jalan di dispatcher + shot-list).

**Output 2 macam:** aset video + `shot-list.txt` (panduan editing kebaca manusia). Sudah jalan.

**Narator stock:** di luar scope Narra. User pasang manual di CapCut. JANGAN buat fitur narator.

## Format narasi.json

Lihat `SPEC-narasi-json.md` (rujukan field tiap tipe) + `konten/Contoh - Sumpah yang Diingkari/narasi.json` (contoh valid, semua 5 pola + ilustrasi). **Jangan ubah format ini** — Layer 4 (di luar Narra) sudah dirancang menghasilkannya.

Ringkas shape:
- `illustration`: `weight`, `motion?`, `visual` (diawali "Shot Size, Camera Angle, ..." lalu deskripsi harfiah + lokasi tahun; default "Medium Shot, Eye-Level Shot"), `text`
- `reveal/sebab-akibat`: `points[]` (text/icon/accent)
- `reveal/proses`: `steps[]`
- `reveal/perbandingan`: `left{}` `right{}` (label/text/icon)
- `reveal/struktur`: `root{}` `children[]`
- `reveal/angka`: `value` `label` `accent`

## Cara jalanin (sudah berfungsi)

```bash
python build.py --judul "Contoh - Sumpah yang Diingkari"
python build.py --judul "..." --only reveal          # satu tipe
python build.py --judul "..." --wpm-heavy 100         # override wpm
```

Saat ini menghasilkan shot-list.txt + lapor gambar hilang; render aset menyusul setelah renderer diisi.

## Setup environment (Mac M2)

```bash
brew install ffmpeg
pip3 install playwright --break-system-packages
python3 -m playwright install chromium
```

## Urutan kerja yang disarankan untuk Vibe Code

1. Integrasikan reveal yang sudah teruji (`_reveal_render_TESTED.py` → `reveal.py`) ke dispatcher. Tes pola sebab-akibat & perbandingan via `build.py` end-to-end dulu (ini paling cepat menang karena kode sudah terbukti).
2. Tambah 3 pola reveal baru (proses, struktur, angka) di engine.html. Tes satu per satu.
3. Bikin Ken Burns. Eksplorasi ffmpeg `zoompan`. Tes dengan 1 gambar dummy dulu.
4. Sambungkan semua ke dispatcher, tes full pipeline dengan gambar nyata.

**Setiap tahap: render → cek hasil visual → baru lanjut.** Jangan bikin semua sekaligus tanpa verifikasi. Pemilik suka pushback langsung & verifikasi nyata, bukan asumsi.

## Prinsip gaya kerja (penting)

- Jujur soal trade-off & keterbatasan. Jangan klaim sesuatu jalan tanpa tes.
- Jangan over-engineer. Kalau ragu, pilih yang lebih simpel.
- DNA konsistensi itu identitas channel — jaga sepia/manila, font condensed, aksen merah hemat di semua output.
- Deterministik > acak. Tidak ada keputusan visual yang diacak.
- Tone "arsiparis dingin": minimalis, jangan kayak infografik startup.
