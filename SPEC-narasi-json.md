# Spec: `narasi.json` — Format Input Narra

Satu file per video. Output Layer 4. Dibaca semua renderer (tiap renderer filter `type`-nya sendiri).

## Struktur Akar

```json
{
  "video": "<judul>",
  "wpm": 140,                 // kecepatan baca utk hitung durasi (boleh di-override via CLI)
  "bab": {
    "<no_bab>": {
      "nama": "<nama babak>",
      "shots": {
        "<no_shot>": { ... }  // no_shot = nomor urut DALAM bab, nyakup SEMUA tipe
      }
    }
  }
}
```

**Aturan penomoran:** `no_shot` berurutan dalam tiap bab dan **nyakup semua tipe** (illustration, reveal, data). Nomor boleh "lompat" di folder output per-tipe (mis. folder illustration ada 1,2 lalu 4 — karena 3 itu reveal). Lompatan ini disengaja, menjaga urutan global.

---

## Field Umum (semua shot)

| field | wajib | isi |
|---|---|---|
| `type` | ya | `illustration` \| `reveal` \| `data` |
| `text` | ya | narasi yang dibacakan saat shot ini. Sumber hitung durasi (illustration) + guide editing. Disalin persis dari naskah. |

---

## TYPE: `illustration` (→ Ken Burns)

```json
{
  "type": "illustration",
  "weight": "heavy",          // heavy | medium | light — nentuin durasi & motion default
  "motion": "zoom-in",        // OPSIONAL: zoom-in | zoom-out. Kalau kosong → default dari weight
  "anchor": "center",         // OPSIONAL: center (default) | left | right — titik zoom
  "visual": "<Shot Size>, <Camera Angle>, <deskripsi adegan harfiah>, <lokasi> <tahun>-an",
  "text": "<narasi>"
}
```

- `weight` → durasi (via text+wpm+jeda cerna) & motion default (heavy=zoom-in, medium=alternate, light=zoom-out)
- `motion` opsional → kalau Layer 4 yakin dari nuansa narasi, isi; kalau tidak, tools derive dari weight
- `anchor` opsional → titik zoom. Default `center` (anchor tengah, aman untuk semua shot). `left` = zoom dari/ke kiri (subjek di kiri frame); `right` = zoom dari/ke kanan. Diisi kalau subjek utama jelas condong ke salah satu sisi.
- `visual` → diawali **Shot Size** lalu **Camera Angle** (dipisah koma), baru deskripsi adegan harfiah, diakhiri tag `<lokasi> <tahun>-an`. Default komposisi: `Medium Shot, Eye-Level Shot`. Dua istilah kamera ini sah (bukan "kata terlarang"). Tools TIDAK membaca komposisi — itu murni untuk generate gambar.
- Gambar dicari di `images/bab{N}/{no_shot}.jpg`. Kalau tidak ada → skip + laporan

---

## TYPE: `reveal` (→ Progressive Reveal)

Field `pattern` nentuin sub-struktur. Tiap pola punya atribut beda.

### pattern: `sebab-akibat` (rantai vertikal)
```json
{
  "type": "reveal",
  "pattern": "sebab-akibat",
  "points": [
    { "text": "<poin>", "icon": "<lucide>", "accent": false }
  ],
  "text": "<narasi>"
}
```

### pattern: `proses` (rantai horizontal, langkah)
```json
{
  "type": "reveal",
  "pattern": "proses",
  "steps": [
    { "text": "<langkah>", "icon": "<lucide>", "accent": false }
  ],
  "text": "<narasi>"
}
```
> `points` vs `steps` sengaja beda nama agar pola tak tertukar. Sebab-akibat = `points` (rantai logika vertikal). Proses = `steps` (langkah horizontal).

### pattern: `perbandingan` (dua sisi)
```json
{
  "type": "reveal",
  "pattern": "perbandingan",
  "left":  { "label": "<label kiri>", "text": "<isi>", "icon": "<lucide>" },
  "right": { "label": "<label kanan>", "text": "<isi>", "icon": "<lucide>", "accent": true },
  "text": "<narasi>"
}
```

### pattern: `struktur` (bagan pohon, top-down)
```json
{
  "type": "reveal",
  "pattern": "struktur",
  "root": { "text": "<puncak>", "icon": "<lucide>" },
  "children": [
    { "text": "<bawahan>", "icon": "<lucide>", "accent": false }
  ],
  "text": "<narasi>"
}
```
> Maks ~5-6 node total agar tidak sumpek (jaga tone arsip). Struktur kompleks → sederhanakan / pecah jadi 2 shot.

### pattern: `angka` (angka besar terpusat)
```json
{
  "type": "reveal",
  "pattern": "angka",
  "value": "70.000",          // string, biar format (titik ribuan) terjaga
  "label": "<konteks angka>",
  "accent": true,             // angka jadi merah jika berat (korban/kerugian)
  "text": "<narasi>"
}
```
> Default build-up: fade-in tegas (bukan count-up). Variasi count-up bisa ditambah nanti.

---

### pattern: `dramatic` (penekanan kata besar → susun tumpukan)
```json
{
  "type": "reveal",
  "pattern": "dramatic",
  "words": [
    { "text": "40 Gangguan Jiwa Berat", "accent": true },
    { "text": "Skizofrenia" },
    { "text": "Depresi Kronis" },
    { "text": "GILA", "accent": true }
  ],
  "text": "<narasi>"
}
```
- `words[]`: frasa yang ditekankan, urutan = urutan kemunculan. Maks **4 words** (>4 → ambil 4 pertama + warning).
- `accent` opsional per-word: `true` = teks merah DNA.
- Mekanisme Cara A: tiap word muncul besar di tengah → ease-out ke slot posisinya → FREEZE. Word terakhir tetap besar di tengah (klimaks).
- Words yang sudah settle: tetap terlihat, ukuran kecil, opacity `pudar_settle` (default 0.7) — membentuk "tumpukan" latar.
- Layout posisi slot dikonfigurasi di `config/motion.json` key `dramatic.layout.{n_words}`. Sesuaikan di sana untuk tuning komposisi.
- TANPA rotasi. Tegak, tegas.

---

## TYPE: `data` (→ Data Motion) — BELUM diimplementasi

Direncanakan: `bar`, `timeline`, `peta`. Shape menyusul saat fase data motion. Untuk sekarang, renderer data men-skip + warning.

---

## Atribut `accent`

Boolean opsional di poin/sisi/node/angka. `true` = elemen itu dapat aksen merah `#C62828` (DNA). Pakai hemat — biasanya 1 elemen kunci per shot.

## Icon

Nama Lucide (string). Di-resolve dari library lokal. Lihat daftar relevan di README tools. Kalau nama salah → fallback `circle`.

---

## Output yang Dihasilkan Tools

Dari `narasi.json` ini, `build.py` menghasilkan:
- `output/illustration/bab{N}/{no}.mp4` — Ken Burns per shot illustration
- `output/reveal/bab{N}/{no}_poin{X}.mov` — reveal per poin (Cara A, freeze)
- `output/shot-list.txt` — panduan editing kebaca manusia (urutan global, teks, tipe, durasi estimasi)
