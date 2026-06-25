# NARRA — CLI Contract (Cetak Biru)

> ⚠️ **STATUS: CETAK BIRU / TARGET STATE — BELUM DIIMPLEMENTASI.**
> Dokumen ini rancangan struktur CLI ke depan, BUKAN potret kode sekarang.
> CLI sekarang masih flag-based (`--judul` default; `--input`/`--image`/`--output` buat ad-hoc).
> Ad-hoc existing **akan dimigrasi** ke model `--mode` ini saat refactor. Sampai itu terjadi, jalur lama tetap berlaku.
> Tujuan dokumen: jadi acuan tetap biar nambah fitur ke depan = colok mode baru, bukan mikir ulang params tiap kali.

---

## KENAPA ADA KONTRAK INI

Masalah yang dipecahin: CLI tumbuh organik (`--judul` dari awal, `--input`/`--image` ditempel pas ad-hoc, `--anim` mau nyusul). Tiap fitur baru naruh flag sendiri → lama-lama belantara flag yang setengahnya ga relevan tergantung konteks. Tiap mau nambah fitur, mikirin params dari nol.

Solusi: **`--mode` sebagai sumbu utama.** Mode nentuin jalur eksekusi + renderer + tipe output + set flag yang relevan. Nambah kemampuan baru = daftarin mode baru + kontrak config-nya. Nol sentuhan ke mode lain. Plug and play.

---

## DUA LEVEL "JENIS" — JANGAN KETUKER

Ini sumber kebingungan paling gampang, dikunci di sini:

- **`--mode` (level CLI):** jalur eksekusi — `pipeline` / `kenburns` / `reveal` / `anim`. Soal *Narra dijalanin dengan cara apa*.
- **`type` (level konten, di dalam narasi.json):** jenis tiap shot — `illustration` / `reveal` / `dramatic` / (nanti `data`). Soal *tiap shot di dalam pipeline itu jenisnya apa*.

**`--mode pipeline` baca narasi.json utuh (nested bab→shots, campur `type`), loop, dispatch per `type` di dalam.** `type` TETAP di json. Narasi TIDAK dipisah jadi file-file per jenis — review naskah tetap utuh.

Mode non-pipeline (kenburns/reveal/anim) = single shot lepasan; mode di flag yang nentuin renderer, ga perlu `type` lagi.

---

## ANATOMI ARGS

### Core args (selalu relevan, lintas mode)
- `--mode` — WAJIB. Pilih jalur: `pipeline` | `kenburns` | `reveal` | `anim`. (Daftar tumbuh seiring waktu.)
- `--format` — `long` | `short`. Default `long`. Nentuin dimensi/anchor/easing.
- `--output` — folder tujuan. Opsional. Default per-mode (lihat masing-masing).
- `--config` — path JSON parameter. Wajib/opsional tergantung mode (lihat per-mode).

### Per-mode args (cuma muncul di mode yang declare butuh)
- `--judul` — cuma `pipeline`. Nentuin `konten/{judul}/`.
- `--only` — cuma `pipeline`. Filter eksekusi batch.
- `--image` — cuma `kenburns` & `anim`. Path gambar input.

**Prinsip:** tiap mode declare kebutuhan flag-nya sendiri. Flag yang ga relevan ke sebuah mode → kalau dikasih, error jelas ("--only ga berlaku di mode anim"), JANGAN diem-diem diabaikan.

---

## MODE = (renderer + tipe output + flag set)

Mode bukan cuma "set flag beda". Tiap mode mengikat: jalur logika, renderer mana, dan tipe output apa. Ini bikin asumsi ga bocor antar-mode.

| mode | renderer | input | output | config |
|---|---|---|---|---|
| `pipeline` | dispatcher (loop semua type) | narasi.json (nested) via `--judul` | `konten/{judul}/output/...` per-tipe per-bab | narasi.json itu sendiri (WAJIB, nested) |
| `kenburns` | ken_burns | `--image` (opaque) | solid MP4, flat `adhoc/{timestamp}/` | opsional (motion/anchor/weight); default kalau kosong |
| `reveal` | reveal/{pattern} | `--config` (shot tunggal) | alpha .mov + solid MP4, flat | WAJIB (butuh pattern + steps/points/dll) |
| `anim` | element/{anim} | `--image` (alpha PNG) | alpha .mov, flat | opsional (direction/dll); default kalau kosong |

Catatan:
- **`kenburns` & `anim`**: `--image` sama nama, makna beda. kenburns = kamera gerak di atas gambar (opaque→MP4). anim = objek digeser di kanvas kosong (alpha→.mov). Mode yang misahin, jadi ga ketuker.
- **`reveal` non-pipeline**: render SATU reveal lepasan (ad-hoc), BUKAN ngubah cara pipeline baca reveal. Di pipeline, reveal tetap satu file bareng illustration.
- **Mode input-less**: kontrak TIDAK mengunci "tiap mode wajib --image/--config". Mode masa depan boleh murni-parameter tanpa file input. Tiap mode declare sendiri.

---

## KONTRAK CONFIG PER-MODE

**Prinsip inti: tiap mode punya kontrak config-nya sendiri. Config di luar kontrak → REJECT (error jelas), bukan diproses asal.**

- Config = **JSON flat, satu eksekusi, satu shot.** TIDAK nested, TIDAK inheritance, TIDAK include config lain.
- Config isinya **parameter doang**, TIDAK nyebut mode (mode murni dari flag). Konsekuensi: file config ga self-describing — itu trade-off yang diterima demi kesederhanaan.
- **Single config gate:** semua config lewat SATU lapisan validasi sebelum nyampe renderer. Bukan tiap mode parse + validasi sendiri-sendiri. Alasan: nambah hal lintas-mode nanti (versioning, field umum baru) = sentuh satu tempat, semua mode kebagian. Ini yang bikin "plug and play" beneran.

### Bentuk config tiap mode (target)
- **kenburns** (opsional): `{ weight?, motion?, anchor? }` — kosong → weight default, motion derive dari weight, anchor center.
- **reveal** (wajib): `{ type:"reveal", pattern, ...field sesuai pattern }` — mis. `proses` butuh `steps[]`+`text`; `angka` butuh `value`(String!)+`label`. Pattern di luar 6 yang ada → reject.
- **anim** (opsional): `{ anim?, direction? }` — `direction` default `rtl` (kanan→kiri). Kosong → semua default. Field di luar kontrak anim → reject.

### Versioning — SKIP sekarang, pintu disiapin
- Config TIDAK pakai field `version` untuk saat ini (kebutuhan personal, config lepasan jarang disimpan lama).
- **Aturan yang dikunci buat retrofit murah:** kalau versioning dipasang nanti, "config tanpa `version` = versi awal (v1)". File lama otomatis valid, ga ada yang pecah.
- Retrofit murah DIJAMIN oleh single config gate di atas — versioning tinggal colok di satu lapisan itu. Relevan kalau Narra jadi produk umum; buat sekarang skip.

---

## REGISTRY MODE — EKSPLISIT, BUKAN AJAIB

- Daftar mode didefinisikan EKSPLISIT di satu tempat (dict/registry sederhana). BUKAN auto-discovery dari isi folder `renderers/`.
- Alasan: eksplisit > magic. Daftar mode kebaca dalam 2 detik, ga ada "kok tiba-tiba ada mode ini".
- Nambah mode = daftarin di registry + tentuin (renderer, flag set, kontrak config). Itu doang.

---

## BATAS YANG SENGAJA TIDAK DILANGGAR (anti over-engineer)

Dicatat biar ga tergoda nambah pas implementasi:
- **TIDAK ada batch di mode non-pipeline.** anim/kenburns/reveal = single shot. Pipeline yang batch. Garis ini jangan dikaburin.
- **TIDAK ada config nested / inheritance.** Satu config = satu eksekusi flat.
- **TIDAK ada `--output-format` bebas.** Output = konsekuensi mode, bukan knob. (anim→alpha mov, kenburns→mp4, reveal→dua-duanya.)
- **TIDAK ada plugin auto-discovery.** Registry eksplisit.
- **TIDAK borong isi.** Bikin STRUKTUR yang nampung banyak mode (1 sumbu `--mode`), tapi isi mode-nya nambah satu-satu seiring kebutuhan nyata. Struktur jamak, isi bertahap.

---

## MIGRASI DARI STATE SEKARANG (catatan, bukan perintah)

Saat refactor dijalankan nanti (proyek terpisah, branch sendiri):
- `python build.py --judul "..."` → `--mode pipeline --judul "..."`
- Ad-hoc `--input X.json` → `--mode reveal --config X.json` (atau mode sesuai type)
- Ad-hoc `--image X.png` (image-only) → `--mode kenburns --image X.png`
- Verifikasi SEMUA jalur lama masih jalan SEBELUM nambah `--mode anim`.
- Migrasi = front sendiri, kepala dingin, jangan ditempel di depan fitur lain.

Sampai migrasi: jalur flag-based existing TETAP berlaku. Dokumen ini target, bukan kenyataan sekarang.
