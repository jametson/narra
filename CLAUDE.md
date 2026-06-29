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
build.py     ← entry point. `--mode` sebagai sumbu utama. Lihat `CLI-CONTRACT.md`.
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
- `renderers/reveal/engine.html` — render engine reveal. **Keenam pola SUDAH JADI & TERUJI**: `sebab-akibat`, `perbandingan`, `proses`, `struktur`, `angka`, `dramatic` (pola ke-6, penekanan gede-di-tengah → settle, maks 5 item). ProRes 4444 transparan + MP4 solid. Icon lokal. DNA tag via `applyDnaTags()` whitelist (lihat keputusan terkunci).
- `renderers/reveal/reveal.py` — `render_reveal()` dipanggil dispatcher. Playwright → screenshot per poin → ffmpeg ProRes. Output Cara A: `{no_shot}_poin{X}.mov` (ProRes 4444 alpha). Zoom baked ke .mov (lihat keputusan terkunci).
- `renderers/ken_burns/ken_burns.py` — `render_illustration()` dipanggil dispatcher. Easing smoothstep (long) / ease-out (short), **8× supersampling**, scale w & h eksplisit (lihat keputusan terkunci). Output MP4 solid `{no_shot}.mp4`. Format long (1920×1080) & short (1080×1920) via `--format`.

- **build.py + dispatcher** — ad-hoc inject (`--image`/`--input`/`--output`). Render satu shot tanpa konteks bab, output flat `adhoc/{timestamp}/`. `--input` & `--image` dua-duanya opsional (image-only → illustration default; input-only → sesuai JSON). Default weight `medium` lokal ke jalur ad-hoc. Teruji 4 skenario.
- **CLI `--mode` based** — `pipeline | kenburns | reveal | anim`. `MODE_REGISTRY` eksplisit di `build.py` (bukan auto-discovery). Single config gate `validate_config()` untuk semua mode lepasan. Kontrak field per-mode (kenburns `{weight?,motion?,anchor?,text?}`, reveal per-pattern, anim `{anim?,direction?}`). Field `type` DITOLAK di config mode lepasan. Backward-compat `_run_legacy()` selama transisi (`--judul`/`--input`/`--image` tanpa `--mode` masih jalan). Lihat `CLI-CONTRACT.md`.

**Full pipeline `python build.py --mode pipeline --judul "..."` sudah jalan end-to-end**: semua illustration (Ken Burns) + semua reveal (6 pola) + shot-list.txt dirender sekaligus.

### ⛔ BELUM / FASE MENDATANG (jangan kerjakan sekarang)
- `renderers/data/` — bar, timeline, peta. Belum didesain detail.
- **Pan kiri-kanan** untuk Ken Burns — ditunda sampai ada kebutuhan nyata.
- **`dramatic` sebagai tag/entrance mode lintas-pola** — DITUNDA. Sekarang dramatic = reveal pola ke-6 tersendiri (bukan opsi entrance di pola lain).
- **Mini-tool `element` / `--mode anim`** — PNG transparan → animasi geser (kanan→kiri), output ProRes 4444 alpha .mov. Kontrak CLI sudah terdaftar (`{anim?,direction?}`), renderer `renderers/element/` belum diimplementasi. **BERIKUTNYA.**
- **`angka-rincian`** (pola reveal baru, lite) — anchor value+label gede di atas + rincian[] fade biasa di bawah. Nyusul setelah element.
- **Reveal di short** — ditunda, belum ada case. Short = illustration Ken Burns saja untuk sekarang.
- **Level 2 penekanan** (kata-dalam-kalimat untuk `dramatic`) — ditunda. Level 1 dulu.

## Keputusan terkunci (JANGAN diubah tanpa diminta)

**Reveal — Cara A (freeze):** tiap poin muncul lalu FREEZE (diam). Output per-poin file terpisah. User susun berurutan di CapCut & tarik ujung klip sesuai narasi. Jangan bikin animasi yang loop/hilang — harus muncul lalu diam (freeze bisa ditarik selama apa pun).

**Reveal transparan:** default ProRes 4444 `.mov` (alpha, pix_fmt `yuva444p10le`). Mode solid: MP4 H.264 (`yuv420p`, crf 16) — JANGAN ProRes untuk solid (file membengkak; sudah terbukti 75MB→550KB saat pindah ke MP4). Icon dari `core/icons.js` lokal, JANGAN load Lucide dari internet (sudah terbukti rapuh).

**Ken Burns:**
- **Anchor**: default `center`. Field `anchor` di shot JSON (`center`|`left`|`right`) menentukan titik zoom. Tools TIDAK membaca komposisi dari string `visual` — itu murni untuk generate gambar, bukan field tersendiri.
- **motion**: prioritas `shot.motion` (eksplisit di JSON) MENANG di atas default. Kalau kosong → derive dari weight via config: heavy→zoom-in, medium→alternate, light→zoom-out. `alternate` = selang-seling deterministik (medium ke-1 in, ke-2 out, ...) — BUKAN acak. Semua default di config/motion.json.
- **Easing per format**: long = smoothstep ease-in-out `p = t²(3−2t)` (mulai pelan, tengah kencang, akhir pelan). Short = ease-out kubik `p = 1−(1−t)³` (mulai cepat, melambat — pacing short butuh gerak langsung). JANGAN tukar kedua formula ini.
- **Anti-jitter via 8× supersampling**: pipeline `scale=eval=frame:w='ceil(base_w×SS×z/2)×2':h='ceil(base_h×SS×z/2)×2':bilinear → crop SS×W × SS×H → scale W×H:lanczos`. w DAN h **WAJIB eksplisit** — JANGAN `h=-2` (height diderive dari w yang sudah dibulatkan → quantize tak sinkron → bounce vertikal per frame). Posisi crop (x,y) dihitung dari `n` via `z_expr` yang sama — JANGAN pakai `iw`/`ih` di ekspresi crop (tidak dievaluasi per frame → anchor condong kiri). JANGAN pakai `max(a,b)` atau `pow(a,b)` di ekspresi crop/scale — koma dalam fungsi diinterpretasi ffmpeg sebagai pemisah filter.
- **Zoom & durasi**: kedalaman zoom dari `motion.json` (`zoom` untuk long, `zoom_short` untuk short). Jeda cerna short jauh lebih pendek (`jeda_cerna_detik_short`).
- output MP4 solid full screen, TANPA transparansi.

**Reveal — `applyDnaTags()` whitelist:** teks dari narasi.json di-HTML-escape dulu (`&`, `<`, `>`) lalu tag semantik dibalik selektif via regex: `<accent>` → `<span class="dna-accent">`, `<accent-dark>` → `<span class="dna-accent-dark">`, `<vignette>` → `<span class="dna-vignette">`, `<br>` → `<br>`. Semua nilai teks (termasuk `value` pada pola angka) **WAJIB** dilewatkan `String()` sebelum diproses — angka numerik seperti `40` atau `775` akan crash tanpa ini karena tipe `number` tidak punya `.replace()`.

**Reveal — base64 URL encoding:** payload dikirim via URL parameter `?data=...`. Base64 mentah mengandung karakter `+` yang oleh `URLSearchParams.get()` di browser diubah jadi spasi → `JSON.parse()` gagal → render kosong. **Wajib** URL-encode base64 sebelum masuk URL: `_urlquote(base64.b64encode(json.dumps(payload).encode()).decode(), safe="")`. Sudah terbukti bug ini susah dideteksi (hanya muncul untuk nilai tertentu seperti "40", tidak muncul untuk "4").

**Durasi (illustration):** dihitung TOOLS dari `text` (jumlah kata) ÷ wpm[weight] + jeda_cerna[weight] + buffer. BUKAN dari AI. wpm **terkalibrasi dari suara asli**: heavy 105, medium 125, light 150 (di `config/motion.json`). Reveal TIDAK pakai durasi (freeze, diatur di CapCut).

**Penomoran:** `narasi.json` nested `bab → shots → {no}`. Nomor shot nyakup SEMUA tipe (illustration/reveal/data) → urutan global tak putus. Nomor boleh "lompat" di folder output per-tipe (disengaja). Gambar dinamai per nomor: `images/bab{N}/{no}.jpg`.

**Gambar tidak ada → skip + laporan** di akhir (sudah jalan di dispatcher + shot-list).

**Output 2 macam:** aset video + `shot-list.txt` (panduan editing kebaca manusia). Sudah jalan.

**Narator stock:** di luar scope Narra. User pasang manual di CapCut. JANGAN buat fitur narator.

**Reveal — pola `dramatic` (pola ke-6):** kata/frasa muncul GEDE di tengah lalu settle ke posisi akhir (efek "palu"). Mekanisme Cara A: tiap word = file .mov terpisah (freeze setelah settle). Maks 5 words — lebih dari itu ambil 5 pertama + warning. Words settled diredupkan (opacity `pudar_settle`) saat word baru muncul di tengah, balik penuh setelah semua settled. Color focus: word di tengah = aksen (jika `accent:true`), else ink; word settled = selalu ink. Layout slot per jumlah words dikonfigurasi di `config/motion.json` `dramatic.layout`. Font tengah dari `font_tengah_px` di config. 3-fase animasi per word: **pop** (kecil→besar, ease-out) → **tahan** (freeze besar di tengah) → **settle** (besar→slot, snap ke ink). TANPA rotasi. Ini pola ke-6 tersendiri (bukan tag/entrance mode di pola lain).

**Reveal — zoom baked (kontinu linear):** reveal punya zoom-in halus yang di-bake langsung ke output, biar tidak "mati" saat disusun sesudah illustration Ken Burns di CapCut. Model **total-fix, bagi rata**: seluruh reveal zoom dari 100% ke 100%+`reveal_zoom_total` (knob di `config/motion.json`); total dibagi rata ke jumlah potongan; tiap potongan **mulai tepat di endpoint potongan sebelumnya** (kontinu, tidak reset ke 100%). Jumlah potongan per pola: sebab-akibat/dramatic = jumlah items, proses = jumlah steps, perbandingan = 2, struktur = 1+children, angka = 1. Easing **LINEAR** — sengaja beda dari Ken Burns yang smoothstep; linear bikin gerakan kontinu mulus tanpa "mulai-berhenti" di tiap sambungan klip. Anti-jitter: 8× supersampling + scale w DAN h eksplisit (sama aturannya dengan Ken Burns — JANGAN h=-2). Toggle `reveal_zoom_enabled` dan knob `reveal_zoom_total` di `config/motion.json`.

**Ad-hoc inject — SUDAH DIIMPLEMENTASI & TERUJI:** jalur lepasan render satu shot tanpa konteks `--judul`. **`--input` & `--image` dua-duanya opsional**: `--image` tanpa `--input` → assume `type: illustration`, Ken Burns default; `--input` ada (dengan/tanpa `--image`) → jalan sesuai isi JSON; dua-duanya kosong → error jelas. `--format` berlaku (default long). `--only` TIDAK ada di jalur ini — ad-hoc = satu output. **Output flat** `adhoc/{timestamp}/` (tanpa subfolder `bab{N}` — ad-hoc tidak punya konsep bab). **Default weight `medium` LOKAL ke jalur ad-hoc** — jalur `--judul` reguler tetap wajib weight eksplisit (error keras kalau kosong; di pipeline shot banyak lintas bab, weight keselip harus ketauan). Jalur `--judul` lama tidak diubah. JSON = objek telanjang (`type`/`pattern` + field), non-nested.

**CLI `--mode` based — kontrak per-mode + single gate:** `--mode pipeline|kenburns|reveal|anim` sebagai sumbu eksekusi — mode dari flag, BUKAN dari field `type` di dalam config. `MODE_REGISTRY` eksplisit di `build.py` (bukan auto-discovery dari renderer). `validate_config()` = single gate semua config mode lepasan; nambah aturan lintas-mode = sentuh satu fungsi. Field `type` DITOLAK keras di config mode lepasan (error jelas). Kontrak per-mode: kenburns `{weight?,motion?,anchor?,text?}`, anim `{anim?,direction?}`, reveal kontrak per-pattern (lihat `_REVEAL_FIELD_CONTRACTS`). Pipeline tidak lewat gate ini (narasi.json nested, kontrak berbeda). Versioning SKIP untuk sekarang; titik colok sudah ada di `validate_config()` — "config tanpa `version` = v1". Backward-compat `_run_legacy()` masih jalan selama transisi — hapus setelah semua jalur migrasi.

**Kenburns lepasan — `text` opsional tapi penting:** field `text` ada di kontrak kenburns (opsional, bukan wajib). Tanpa `text`, durasi jatuh ke `jeda_cerna + buffer` saja — tanpa durasi baca → zoom terlalu singkat. Warning otomatis dicatat ke stdout saat `text` kosong. `text` di kenburns lepasan TIDAK dirender (murni untuk kalkulasi durasi).

## Format narasi.json

Lihat `SPEC-narasi-json.md` (rujukan field tiap tipe) + `konten/test/narasi.json` (contoh valid, semua 6 pola + ilustrasi). **Jangan ubah format ini** — Layer 4 (di luar Narra) sudah dirancang menghasilkannya.

Ringkas shape:
- `illustration`: `weight`, `anchor?`, `motion?`, `visual` (diawali "Shot Size, Camera Angle, ..." lalu deskripsi harfiah + lokasi tahun; default "Medium Shot, Eye-Level Shot"), `text`
- `reveal/sebab-akibat`: `points[]` (text/icon/accent)
- `reveal/proses`: `steps[]`
- `reveal/perbandingan`: `left{}` `right{}` (label/text/icon)
- `reveal/struktur`: `root{}` `children[]`
- `reveal/angka`: `value` `label` `accent`
- `reveal/dramatic`: `words[]` (text/accent, maks 5 — >5 → ambil 5 pertama + warning)

## Cara jalanin (sudah berfungsi)

```bash
# pipeline (batch build dari narasi.json)
python build.py --mode pipeline --judul "test"
python build.py --mode pipeline --judul "..." --format short          # format 9:16 (default long)
python build.py --mode pipeline --judul "..." --only reveal           # satu tipe
python build.py --mode pipeline --judul "..." --wpm-heavy 100         # override wpm

# mode lepasan (satu shot)
python build.py --mode kenburns --image gambar.jpg                    # illustration, weight medium
python build.py --mode kenburns --image gambar.jpg --config shot.json # dengan parameter eksplisit
python build.py --mode reveal   --config shot.json                    # reveal dari config JSON

# backward-compat (masih jalan selama transisi — tanpa --mode)
python build.py --judul "test"
python build.py --image gambar.jpg
python build.py --input shot.json
```

Menghasilkan: semua aset illustration (Ken Burns MP4) + reveal (ProRes .mov alpha per poin, zoom baked) + shot-list.txt. Gambar hilang dilaporkan di akhir tanpa menghentikan render.

## Setup environment (Mac M2)

```bash
brew install ffmpeg
pip3 install playwright --break-system-packages
python3 -m playwright install chromium
```

## Urutan kerja untuk Vibe Code — status

- ✅ 1. Integrasikan reveal (`reveal.py`) ke dispatcher. Pola sebab-akibat & perbandingan teruji.
- ✅ 2. Tambah 3 pola reveal baru (proses, struktur, angka) di engine.html. Teruji.
- ✅ 3. Ken Burns: smoothstep ease-in-out + 8× supersampling. Teruji, gerak mulus.
- ✅ 4. Sambungkan semua ke dispatcher. Full pipeline `python build.py` teruji end-to-end.
- ✅ 5. Ad-hoc inject: `--image`/`--input` jalur lepasan, output flat, default weight medium. Teruji.
- ✅ 6. CLI `--mode` refactor (3 tahap): rangka+pipeline → migrasi ad-hoc → single gate+kontrak per-mode. Backward-compat `_run_legacy()` selama transisi.

**Pipeline inti + CLI selesai.** Berikutnya: mini-tool `element` (`--mode anim`) — PNG transparan → animasi. Lalu `renderers/data/` (fase mendatang).

**Prinsip kerja yang berlaku:** render → cek hasil visual → baru lanjut. Jangan bikin semua sekaligus tanpa verifikasi. Pemilik suka pushback langsung & verifikasi nyata, bukan asumsi.

## Prinsip gaya kerja (penting)

- Jujur soal trade-off & keterbatasan. Jangan klaim sesuatu jalan tanpa tes.
- Jangan over-engineer. Kalau ragu, pilih yang lebih simpel.
- DNA konsistensi itu identitas channel — jaga sepia/manila, font condensed, aksen merah hemat di semua output.
- Deterministik > acak. Tidak ada keputusan visual yang diacak.
- Tone "arsiparis dingin": minimalis, jangan kayak infografik startup.
