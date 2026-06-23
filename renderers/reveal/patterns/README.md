# Pola Reveal

Tiap pola = cara menyusun + menganimasikan elemen di `engine.html`. Logika render ada di `engine.html` (JS), dikontrol script Python via query param. Pola dipilih dari field `pattern` di narasi.json.

## Status

| Pola | Atribut JSON | Status | Catatan |
|---|---|---|---|
| `sebab-akibat` | `points[]` | ✅ JADI & TESTED | rantai vertikal, panah ↓, di engine.html |
| `perbandingan` | `left{}` `right{}` | ✅ JADI & TESTED | dua sisi, divider, "vs" |
| `proses` | `steps[]` | ⛔ BELUM | rantai HORIZONTAL, panah →, kiri ke kanan |
| `struktur` | `root{}` `children[]` | ⛔ BELUM | pohon top-down, 1 puncak + cabang, maks ~5-6 node |
| `angka` | `value` `label` | ⛔ BELUM | angka besar terpusat, fade-in tegas (bukan count-up) |

## Cara kerja (sudah terbukti di sebab-akibat & perbandingan)

`engine.html` menerima query param:
- `?data=<base64 json shot>` — isi shot (points/steps/dll)
- `?step=<n>` — berapa elemen ditampilkan (untuk Cara A: state freeze per poin)
- `?bg=<0|1>` — 0 transparan, 1 solid (background sepia)

Script Python:
1. Untuk tiap poin (1..N), render state `step=poin` dengan animasi masuk lalu freeze
2. Screenshot tiap frame (omit_background sesuai mode)
3. Encode: transparan → ProRes 4444 (.mov), solid → MP4 (H.264)
4. Output per-poin: `{shot}_poin{X}.mov`

## Menambah pola baru (mis. proses)

1. Tambah fungsi `build<Pola>(items, upto)` di `engine.html` (lihat `buildChain`, `buildCompare` yang sudah ada sebagai contoh)
2. Tambah CSS layout pola itu (ikuti DNA dari config/dna.json)
3. Routing di engine.html: `if(payload.pattern==='proses') buildProses(...)`
4. Pastikan animasi = elemen muncul bertahap lalu freeze (konsisten Cara A)

Semua DNA (warna/font) HARUS dari config/dna.json — jangan hardcode warna baru.
