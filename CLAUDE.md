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
- `core/dispatcher.py` — loop, skip+laporan, shot-list, panggil render_illustration & render_reveal. Final. Tested.
- `core/icons.js` — 1535 icon Lucide lokal (offline). Final.
- `build.py` — entry point. Final.
- `renderers/reveal/engine.html` — render engine reveal. **Kelima pola SUDAH JADI & TERUJI**: `sebab-akibat`, `perbandingan`, `proses`, `struktur`, `angka`. ProRes 4444 transparan + MP4 solid. Icon lokal. DNA tag via `applyDnaTags()` whitelist (lihat keputusan terkunci).
- `renderers/reveal/reveal.py` — `render_reveal()` dipanggil dispatcher. Playwright → screenshot per poin → ffmpeg ProRes. Output Cara A: `{no_shot}_poin{X}.mov`.
- `renderers/ken_burns/ken_burns.py` — `render_illustration()` dipanggil dispatcher. Smoothstep ease-in-out, 4× supersampling anti-jitter (lihat keputusan terkunci). Output MP4 solid `{no_shot}.mp4`.

**Full pipeline `python build.py --judul "..."` sudah jalan end-to-end**: semua illustration (Ken Burns) + semua reveal (5 pola) + shot-list.txt dirender sekaligus.

### ⛔ BELUM / FASE MENDATANG (jangan kerjakan sekarang)
- `renderers/data/` — bar, timeline, peta. Belum didesain detail.
- **Pan kiri-kanan** untuk Ken Burns — ditunda sampai ada kebutuhan nyata. Semua shot saat ini zoom anchor tengah.

## Keputusan terkunci (JANGAN diubah tanpa diminta)

**Reveal — Cara A (freeze):** tiap poin muncul lalu FREEZE (diam). Output per-poin file terpisah. User susun berurutan di CapCut & tarik ujung klip sesuai narasi. Jangan bikin animasi yang loop/hilang — harus muncul lalu diam (freeze bisa ditarik selama apa pun).

**Reveal transparan:** default ProRes 4444 `.mov` (alpha, pix_fmt `yuva444p10le`). Mode solid: MP4 H.264 (`yuv420p`, crf 16) — JANGAN ProRes untuk solid (file membengkak; sudah terbukti 75MB→550KB saat pindah ke MP4). Icon dari `core/icons.js` lokal, JANGAN load Lucide dari internet (sudah terbukti rapuh).

**Ken Burns:**
- **Anchor**: default `center`. Field `anchor` di shot JSON (`center`|`left`|`right`) menentukan titik zoom. Tools TIDAK membaca komposisi dari string `visual` — itu murni untuk generate gambar, bukan field tersendiri.
- **motion**: prioritas `shot.motion` (eksplisit di JSON) MENANG di atas default. Kalau kosong → derive dari weight via config: heavy→zoom-in, medium→alternate, light→zoom-out. `alternate` = selang-seling deterministik (medium ke-1 in, ke-2 out, ...) — BUKAN acak. Semua default di config/motion.json.
- **Easing per format**: long = smoothstep ease-in-out `p = t²(3−2t)` (mulai pelan, tengah kencang, akhir pelan). Short = ease-out kubik `p = 1−(1−t)³` (mulai cepat, melambat — pacing short butuh gerak langsung). JANGAN tukar kedua formula ini.
- **Anti-jitter via 4× supersampling**: pipeline `scale=eval=frame:w='4×base_w×z':h=-2:bilinear → crop SS×W×SS×H (tetap) → scale W×H:lanczos`. Posisi crop (x,y) dihitung dari `n` via `z_expr` yang sama — JANGAN pakai `iw`/`ih` di ekspresi crop (tidak dievaluasi per frame → anchor condong kiri). JANGAN pakai `max(a,b)` atau `pow(a,b)` di ekspresi crop/scale — koma di dalam fungsi diinterpretasi ffmpeg sebagai pemisah filter.
- **Zoom & durasi**: kedalaman zoom dari `motion.json` (`zoom` untuk long, `zoom_short` untuk short). Jeda cerna short jauh lebih pendek (`jeda_cerna_detik_short`).
- output MP4 solid full screen, TANPA transparansi.

**Reveal — `applyDnaTags()` whitelist:** teks dari narasi.json di-HTML-escape dulu (`&`, `<`, `>`) lalu tag semantik dibalik selektif via regex: `<accent>` → `<span class="dna-accent">`, `<accent-dark>` → `<span class="dna-accent-dark">`, `<vignette>` → `<span class="dna-vignette">`, `<br>` → `<br>`. Semua nilai teks (termasuk `value` pada pola angka) **WAJIB** dilewatkan `String()` sebelum diproses — angka numerik seperti `40` atau `775` akan crash tanpa ini karena tipe `number` tidak punya `.replace()`.

**Reveal — base64 URL encoding:** payload dikirim via URL parameter `?data=...`. Base64 mentah mengandung karakter `+` yang oleh `URLSearchParams.get()` di browser diubah jadi spasi → `JSON.parse()` gagal → render kosong. **Wajib** URL-encode base64 sebelum masuk URL: `_urlquote(base64.b64encode(json.dumps(payload).encode()).decode(), safe="")`. Sudah terbukti bug ini susah dideteksi (hanya muncul untuk nilai tertentu seperti "40", tidak muncul untuk "4").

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

Menghasilkan: semua aset illustration (Ken Burns MP4) + reveal (ProRes .mov per poin) + shot-list.txt. Gambar hilang dilaporkan di akhir tanpa menghentikan render.

## Setup environment (Mac M2)

```bash
brew install ffmpeg
pip3 install playwright --break-system-packages
python3 -m playwright install chromium
```

## Urutan kerja untuk Vibe Code — status

- ✅ 1. Integrasikan reveal (`reveal.py`) ke dispatcher. Pola sebab-akibat & perbandingan teruji.
- ✅ 2. Tambah 3 pola reveal baru (proses, struktur, angka) di engine.html. Teruji.
- ✅ 3. Ken Burns: smoothstep ease-in-out + 4× supersampling. Teruji, gerak mulus.
- ✅ 4. Sambungkan semua ke dispatcher. Full pipeline `python build.py` teruji end-to-end.

**Pipeline inti selesai.** Yang tersisa: `renderers/data/` (fase mendatang, belum didesain).

**Prinsip kerja yang berlaku:** render → cek hasil visual → baru lanjut. Jangan bikin semua sekaligus tanpa verifikasi. Pemilik suka pushback langsung & verifikasi nyata, bukan asumsi.

## Prinsip gaya kerja (penting)

- Jujur soal trade-off & keterbatasan. Jangan klaim sesuatu jalan tanpa tes.
- Jangan over-engineer. Kalau ragu, pilih yang lebih simpel.
- DNA konsistensi itu identitas channel — jaga sepia/manila, font condensed, aksen merah hemat di semua output.
- Deterministik > acak. Tidak ada keputusan visual yang diacak.
- Tone "arsiparis dingin": minimalis, jangan kayak infografik startup.
