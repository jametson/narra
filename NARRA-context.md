# NARRA — Konteks Project (Buka Berkas)

> File ini = sumber kebenaran konteks Narra untuk chat di Project ini. Update tiap fase penting selesai. Padat & fokus ke keputusan + status + alasan, bukan transkrip.

---

## APA ITU NARRA

Tools helper produksi konten YouTube **Buka Berkas** (sejarah investigatif Indonesia, persona **"arsiparis dingin"** — forensik, berbasis bukti, tenang, BUKAN sensasional). Narra mengubah satu `narasi.json` jadi aset video siap tempel di CapCut.

**Tujuan:** pangkas waktu produksi visual → kreator fokus ke naskah (kekuatan inti). Sudah terbukti game-changer; short produksinya lebih banyak dari long.

**Prinsip kerja (PENTING, selalu pegang):**
- Simpel, gampang di-adjust, JANGAN over-engineer.
- JANGAN bangun fitur sebelum ada kebutuhan nyata.
- Verifikasi tiap tahap (render → lihat hasil → lanjut), jangan borong.
- DNA visual = identitas channel, jaga konsistensi mati-matian.
- Deterministik > acak. Tuning lewat config, bukan ubah kode.
- Kreator: data engineer, Mac M2 16GB, CapCut desktop v8.8.0, Full HD 30fps. Komunikasi santai bahasa Indonesia, suka pushback langsung + verifikasi nyata.

---

## ALUR BESAR

```
Naskah → Layer 4 (instruction AI, DI LUAR Narra) → narasi.json
  → kreator generate gambar AI (16:9 long / 9:16 short), taruh di images/bab{N}/{no}.jpg
  → Narra (build.py) baca narasi.json, render aset
  → output/ → susun & tempel di CapCut (background, voiceover, SFX manual di sini)
```

Narra **murni visual, TANPA audio**. Backsound/voiceover/narator stock = manual di CapCut.

---

## ARSITEKTUR 3 LAPIS (jangan diubah)

```
config/      ← KNOB tuning (sering disentuh). dna.json, motion.json
core/        ← mesin dasar (jarang disentuh). json_reader, dispatcher, duration, shot_list, icons.js
renderers/   ← per tipe (disentuh saat nambah/tweak). ken_burns, reveal/, data/
build.py     ← entry: python build.py --mode pipeline --judul "..." [--format long|short] [--only ...]
                (--judul tanpa --mode masih jalan = backward-compat. CLI --mode based, lihat CLI-CONTRACT.md)
konten/{judul}/  ← narasi.json + images/bab{N}/{no}.jpg + output/  (di-gitignore, media besar)
```

Output: `output/illustration/bab{N}/{no}.mp4`, `output/reveal/bab{N}/{no}_poin{X}.mov`, `output/shot-list.txt`.

Dibangun via **Vibe Code di VS Code** dengan Claude, dipandu `CLAUDE.md` (sumber kebenaran konteks di sisi coding). Untuk hal CLI/`--mode`, acuannya `CLI-CONTRACT.md` (kontrak CLI `--mode` based: pipeline/kenburns/reveal/anim, core vs per-mode args, kontrak config per-mode, single config gate). Branch terpisah untuk fitur besar (mis. short).

---

## STATUS KOMPONEN

### ✅ SELESAI & TERUJI
- **Core pipeline**: json_reader (baca+validasi+urutan global), duration (durasi dari text+wpm+weight), shot_list (panduan editing kebaca manusia), dispatcher (loop+skip+render), build.py. Semua fungsional.
- **Reveal (6 pola)**: sebab-akibat (rantai vertikal), perbandingan (2 sisi), proses (horizontal, align-top), struktur (pohon top-down), angka (angka besar terpusat), dramatic (penekanan gede-di-tengah → settle). Cara A (per-poin freeze → ditarik di CapCut). Transparan ProRes 4444 (.mov) saja. Icon Lucide lokal (offline). Terintegrasi ke dispatcher.
- **Ken Burns**: illustration → MP4. Gerakan mulus. Terintegrasi.
- **Format profile**: long (1920×1080) & short (1080×1920) via flag `--format`. Long & short dua-duanya jalan.
- **Anchor**: parameter zoom center (default)/left/right.
- **Ad-hoc inject**: jalur lepasan `--input`/`--image`/`--output` (override `--judul`). Render satu shot tanpa konteks bab penuh. `--input` & `--image` dua-duanya opsional (image-only → illustration default; input-only → reveal/shot non-gambar). Output flat `adhoc/{timestamp}/` (tanpa bab). Default weight `medium` HANYA di jalur ad-hoc. Empat skenario teruji (image-only, input reveal, input+image, + reguler tetap galak). Lihat keputusan terkunci.
- **CLI `--mode` based** (refactor 3 tahap, terverifikasi): `--mode pipeline/kenburns/reveal/anim`. Registry eksplisit, core args (`--mode`/`--format`/`--output`) vs per-mode args (`--judul`/`--only` pipeline; `--image` kenburns/anim), single config gate (config di luar kontrak direject). `--judul` tanpa `--mode` masih jalan (backward-compat). `anim` kontraknya terdaftar tapi renderer element BELUM ada. Detail penuh: `CLI-CONTRACT.md`.
- **Layer 4 v5** (long) & **Layer 4 Short** (instruction, di luar Narra).

### ⛔ BELUM / PENDING
- **Mini-tool `element` / `--mode anim`** (PNG transparan → animasi geser, output alpha .mov) — kontrak config `anim` SUDAH terdaftar di CLI (lihat CLI-CONTRACT), tapi renderer `element` BELUM dibangun. Scope baru, branch sendiri. BERIKUTNYA.
- **`angka-rincian`** (pola baru, lite) — nyusul.
- **Reveal di short** — DITUNDA (belum ada case). Short = full image + Ken Burns saja untuk sekarang.
- **`data` motion** (bar/timeline/peta) — fase mendatang, belum didesain.
- **Pan kiri-kanan** — ditunda sampai ada bukti shot suasana butuh (anchor sudah cukup).
- **Level 2 penekanan** (kata-dalam-kalimat) — ditunda, Level 1 dulu.
- **`dramatic` sebagai tag/entrance mode** — DITUNDA. Sekarang jadi reveal pola sendiri (lihat keputusan terkunci). Opsi tag dipertimbangkan ke depan kalau terbukti perlu.

---

## KEPUTUSAN TERKUNCI + ALASAN

**Reveal — Cara A (freeze):** tiap poin muncul lalu FREEZE. Output per-poin file terpisah. Kreator susun & tarik di CapCut. Alasan: sinkronisasi sama voiceover diatur kreator (yang tahu timing), bukan tools.

**Reveal transparan — .mov ONLY (MP4 solid DIHAPUS):** output reveal cuma ProRes 4444 .mov (alpha). MP4 solid SUDAH DIHAPUS TOTAL — dulu sempat ada (muncul ga sengaja pas fixing, bukan keputusan desain) tapi ga pernah kepakai (kreator cuma pakai .mov ditumpuk di CapCut), dan render dua format nambah waktu pipeline percuma. Dihapus beneran, BUKAN toggle (artifact nyasar, ga perlu disimpen pintunya). Icon dari core/icons.js lokal (JANGAN load internet — rapuh). Catatan historis: dulu ada aturan "JANGAN ProRes untuk solid (file membengkak 75MB→550KB pakai MP4)" — aturan ini sekarang MOOT karena solid-nya udah ga ada sama sekali.

**Tag DNA semantik:** teks reveal bisa pakai `<accent>`, `<muted>`, `<br>` — di-render via innerHTML dengan **WHITELIST** (hanya 3 tag itu diproses; inline style/HTML lain TIDAK dieksekusi). Warna dari config DNA, bukan hardcode. Alasan: kreator bisa nandai teks TANPA bisa nyisipin warna bebas → konsistensi DNA terkunci secara teknis, bukan cuma imbauan.

**Keterbacaan reveal:** text-shadow (glow) di semua teks + drop-shadow icon, biar kebaca di atas background gelap/ramai (kreator pasang background manual di CapCut). Background tidak seragam (atas terang/bawah gelap) → shadow netral-gelap, bukan glow putih.

**Reveal zoom — total-fix, bagi rata, baked (LANDED & TERUJI):** reveal sekarang punya zoom-in halus baked ke output (.mov), biar pas disusun di CapCut sesudah illustration ber-Ken Burns ga kerasa "mati"/downgrade. Model: **total-fix** — tiap reveal zoom dari 100% ke `100%+reveal_zoom_total` SEPANJANG SELURUH reveal, total dibagi RATA ke jumlah potongan. Contoh total 6%: reveal 2 potongan → 100→103→106; reveal 4 potongan → tiap +1.5%. **Nyambung antar-potongan:** potongan N mulai persis di endpoint N-1 (ga reset ke 100%) → pas ditempel berurutan di CapCut gerakannya kontinu, ga loncat. Jumlah potongan diturunkan dari pola (sebab-akibat/dramatic=jumlah points; proses=steps; perbandingan=2; struktur=1+children; angka=1). **Zoom-in dari center** (JANGAN anchor left/right — komposisi reveal terpusat). **Easing LINEAR** (BUKAN smoothstep) — sengaja beda dari Ken Burns illustration: potongan nyambung, linear bikin sambungan mulus tanpa "mulai-berhenti" tiap potong; smoothstep malah patah-patah di sambungan. Knob: `reveal_zoom_total: 0.06` di config (satu angka, gampang tune). **Model ini TIDAK butuh durasi** — cuma butuh jumlah potongan (beda dari per-detik yang sempat dipertimbangkan). Guard kasus `angka` (1 potongan): zoom tetap 100→106% dalam satu potongan, jangan bagi nol. Improvement masa depan (diantri, BELUM dikerjain): zoom **per-detik** (laju konsisten lintas potongan panjang-pendek) — butuh durasi per-potongan, ditunda sampai kebukti perlu.

**Parallax & grounding & grain — TETAP DI CAPCUT, BUKAN NARRA (keputusan sadar):** buat bikin reveal "nyatu"/"hidup" di atas background, ada beberapa teknik — parallax (reveal gerak beda-laju dari background → kesan kedalaman "di dalam ruangan"), shadow grounding berarah, grain/warmth overlay. **Parallax & grain SENGAJA ditaruh di CapCut, bukan baked di Narra.** Alasan: parallax butuh tau gerakan BACKGROUND, dan background ada di CapCut (di luar Narra) — Narra ga punya konteksnya. Maksa masukin parallax ke Narra = ngelawan alasan output reveal transparan dari awal. Implementasi parallax = kasih layer reveal di CapCut keyframe gerak lebih lambat dari Ken Burns background (mis. reveal 100→102% vs background 100→105%). Reveal zoom baked (di atas) BEDA dari parallax: zoom baked = bikin reveal hidup sendirian + sambungan antar-potongan mulus (Narra tau urutan potongan → sah di Narra); parallax = relasi reveal-vs-background (CapCut). CATATAN keterbatasan CapCut: drop-shadow ga bisa ke clip video, cuma ke teks mentah — jadi kalau shadow grounding terbukti perlu, itu HARUS baked di Narra (kandidat sah masa depan, properti elemen murni, ga butuh tau background). Sekarang shadow grounding DITUNDA (reveal zoom + parallax CapCut udah cukup ningkatin "hidup"/"nyatu").

**Border bulatan icon — fill pakai inset shadow, BUKAN background:** bulatan icon (`.node .ic`, `border-radius:50%` + `border`) yang punya `background` fill bikin border jagged/pecah — fill ngegambar tepi clip kedua yang gak nyatu sama anti-aliasing border. Paling kentara di state accent (merah, kontras tinggi di atas dinding terang). Fix: ganti `background:rgba(...)` jadi `box-shadow: inset 0 0 0 999px rgba(...)` — inset shadow ngikut border-radius jadi tepi nyatu, gak ada clip kotak kedua. Kena 2 rule di engine.html: `.node .ic` (base) & `.node.accent .ic` (active). JANGAN balik ke `background` untuk bulatan ber-border. (Aturan ini cuma buat lingkaran ber-border; chip kotak `.vs` radius:3px aman pakai background biasa.)

**Ken Burns — anti-jitter:** pakai 8× supersampling (SS=8) + scale eksplisit w DAN h (JANGAN h=-2 auto → bikin bounce vertikal karena quantize tak sinkron). Ini menghilangkan jitter & bounce. JANGAN turunkan SS atau balik ke h=-2.

**Ken Burns — easing:** LONG pakai smoothstep ease-in-out (p=t²(3−2t)) — mulai pelan, tengah cepat, akhir pelan (rasa dokumenter, cocok durasi panjang). SHORT pakai **smoothstep ber-window** (BUKAN lagi ease-out — keputusan lama direvisi): kurva smoothstep yang sama tapi dipotong di window `t: t_start→t_end` lalu di-remap balik ke 0–1. `t_eff = t_start + t*(t_end−t_start)`; `raw = smoothstep(t_eff)`; `p = (raw − smoothstep(t_start)) / (smoothstep(t_end) − smoothstep(t_start))`. Default `t_start: 0.12`, `t_end: 0.85` di config/motion.json profil short (JANGAN hardcode). Efek: pelan→cepet→melambat-tapi-MASIH-GERAK (ada momentum sisa pas cut, GAK berhenti). `t_start>0` motong fase paling-pelan awal (jadi "lambat+1", awal lebih gesit dari long); `t_end<1` motong fase melambat-sampai-diam (jadi gak ada kesan "gambar diam" pas disusun jadi satu video). Alasan revisi: ease-out lama bikin "cepet→cepet→stop" yang gak enak disusun. Tuning: ujung masih berasa stop → turunin t_end (0.80/0.78); awal masih selambat long → naikin t_start (0.15).

**Ken Burns — anchor:** zoom SELALU dari/ke titik anchor. Default center. Parameter `anchor` (center/left/right) untuk arahkan ke objek. Sempat ada BUG anchor bocor ke kiri (di long & short) → sudah diperbaiki jadi center beneran.

**Ken Burns — zoom depth:** short lebih dalam & agresif dari long (gerak lebih terasa di durasi pendek). Jeda cerna short dipangkas (heavy kelambatan untuk short). Semua di config, gampang tune.

**Durasi (illustration):** dihitung TOOLS dari jumlah kata ÷ wpm[weight] + jeda_cerna + buffer. BUKAN dari AI. **wpm terkalibrasi dari 5 sampel suara asli** (sebaran 96-163, rata ~125): heavy 105, medium 125, light 150. Reveal TIDAK pakai durasi (freeze, diatur di CapCut).

**`String(value)`:** value di pola angka HARUS di-String() sebelum diproses (replace/innerHTML). Pernah bikin bug shot blank saat value angka (40, 775) tapi value teks ("Pidana Mati") jalan. JANGAN lupa ini.

**Motion default (illustration):** prioritas shot.motion (eksplisit) MENANG. Kalau kosong → derive dari weight: heavy→zoom-in, medium→alternate (selang-seling deterministik, reproducible), light→zoom-out. Semua di config.

**Penomoran:** narasi.json nested bab→shots→{no}. Nomor nyakup SEMUA tipe → urutan global tak putus. Boleh "lompat" di folder output per-tipe (disengaja).

**Narator stock:** DI LUAR scope Narra. Kreator pasang manual di CapCut. JANGAN bikin fitur narator.

**`dramatic` — reveal pola sendiri (BUKAN tag/entrance mode):** awalnya didesain sebagai `entrance: dramatic` (mode lintas-pola lewat tag), tapi keputusan akhir = dibikin **reveal pola ke-6 tersendiri** bernama `dramatic`. Alasan: isolasi total, ga ganggu 5 pola existing. Opsi jadiin tag DITUNDA sampai terbukti perlu. Spec yang landed & teruji (Level 1, per-elemen): teks muncul GEDE di tengah → settle ke posisi akhir (efek "palu"); teks ONLY yang animasi gede-then-settle (icon/panah/elemen lain = fade biasa); poin yang sudah settle DIREDUPKAN saat poin baru muncul di tengah, balik normal setelah yang baru settle; **maks 5 item** (diedit dari spec awal 4) → lebih dari itu fallback ke entrance biasa + warning. Cocok naskah staccato Buka Berkas (kalimat pendek banyak titik). Level 2 (penekanan per-KATA) tetap ditunda.

**Ad-hoc inject — jalur lepasan (override pola `--judul`):** untuk render bagian tertentu tanpa nyiapin konteks bab penuh (use-case: pas editing ada yang kurang, generate satu bagian). Pertahankan jalur `--judul` lama sebagai default; tambah override OPSIONAL: `--input` (path json lepasan), `--image` (path gambar, bebasin pola — ga ikut `konten/{judul}/images/...`), `--output` (folder tujuan). Default output ad-hoc disimpan di python config (ga perlu input output tiap kali). **Path image lewat FLAG, BUKAN di dalam JSON config.** Alasan: pisahkan "config animasi" (di JSON, reusable lintas runner) dari "lokasi file" (di flag, ganti tiap render). Naro path di JSON = ngedit JSON tiap render = nambah gesekan. Belum dibangun, ini spec terkunci.

Detail final ad-hoc (terkunci, SUDAH DIIMPLEMENTASI & TERUJI):
- **JSON = satu shot tunggal**, objek telanjang langsung (`type`/`pattern` + field-nya), BUKAN nested `bab→shots→{no}`. Isinya murni konfigurasi animasi (contoh: objek `reveal/proses` dengan `steps[]` + `text`).
- **`--input` & `--image` DUA-DUANYA opsional.** Aturan: `--image` tanpa `--input` → assume `type: illustration`, Ken Burns default (use-case: punya 1 gambar, mau Ken Burns standar, males nulis JSON → `python build.py --image x.png` tok). `--input` ada (dengan/tanpa image) → jalan sesuai isi JSON. Dua-duanya kosong → error jelas. (`--image` cuma relevan kalau shot butuh gambar; reveal skip.)
- **Default weight `medium` HANYA di jalur ad-hoc.** Weight ga punya default di codebase. Ad-hoc isi `medium` kalau kosong/image-only. **Jalur `--judul` reguler TETAP WAJIB weight (error keras kalau kosong).** Alasan: di pipeline shot banyak lintas bab, weight keselip harus ketauan sebagai error, bukan diem-diem jadi medium. Default lokal ke ad-hoc, JANGAN bocor ke reguler. Motion/anchor ad-hoc ngikut derive yang udah ada.
- **`--format` kepake** (long/short, default long). Anchor/easing/dimensi ikut format.
- **`--only` TIDAK ada di ad-hoc** — ad-hoc = eksekusi SATU output, bukan batch. (`--only` tetap milik jalur `--judul`.) Pemisahan rapi: ad-hoc = single shot, `--judul` = batch.
- **Output flat by timestamp**: `adhoc/{timestamp}/` (TANPA subfolder `bab{N}/` — ad-hoc ga punya konsep bab). Folder scratch default di python config. Override `--output` opsional.
- **Catatan implementasi:** json_reader ngarep struktur nested + loop. Ad-hoc ngasih objek telanjang → di build.py bungkus jadi struktur minimal yang dispatcher ngerti (1 shot), lewatin validasi/loop nested biar ga ketolak.

**CLI `--mode` based — kontrak per-mode + single gate (lihat CLI-CONTRACT.md):** `--mode` = level CLI (jalur eksekusi: pipeline/kenburns/reveal/anim). `type` = level KONTEN (per-shot di narasi.json: illustration/reveal/dramatic). DUA HAL BEDA, jangan ketuker. Pipeline tetap baca narasi.json utuh (nested, campur `type`) — narasi TIDAK dipisah per jenis, review naskah tetap utuh. Tiap mode punya kontrak config sendiri, lewat SATU config gate; config di luar kontrak direject. Registry mode eksplisit (bukan auto-discovery). Output = konsekuensi mode. Versioning di-skip, pintu disiapin di gate ("config tanpa version = v1" saat diretrofit). Default weight `medium` cuma di mode lepasan; pipeline tetap wajib weight. `--only` cuma pipeline.

**Kenburns lepasan WAJIB sumber durasi — `text` opsional di kontrak:** durasi illustration/kenburns diturunkan dari `text` (jumlah kata ÷ wpm). Kontrak kenburns awalnya cuma `{weight,motion,anchor}` → tanpa `text` durasi jatuh ke nilai mini → zoom kecepetan (BUG yang ketemu pas pakai). Fix: `text` masuk kontrak kenburns sebagai OPSIONAL, murni buat hitung durasi (align pipeline, ga dirender). `text` kosong → durasi default + warning, JANGAN durasi mini diam-diam. Pelajaran: tiap mode yang durasinya dari konten WAJIB punya akses ke sumber durasi itu di kontraknya.

---

## LAYER 4 (instruction AI di luar Narra) — output JSON

**v5 (long):** output JSON nested. Field `angle` DIBUANG → komposisi masuk ke string `visual`: format `[Shot Size], [Camera Angle], deskripsi harfiah, lokasi tahun`. Default `Medium Shot, Eye-Level Shot`; dramatis hanya bila ada alasan naratif. Shot Size 7 opsi (Macro→Extreme Close-Up, Panoramic→Extreme Wide). Camera Angle 6 opsi (POV & OTS dibuang). Tools TIDAK baca komposisi (zoom tengah) — komposisi murni untuk generate gambar.

**Layer 4 Short:** HANYA illustration (tidak ada reveal/data). Format 9:16. Weight medium & light SAJA (tidak heavy — kelambatan untuk short). Semua Shot Size boleh (termasuk Wide untuk skala/isolasi, mis. kamp Boven Digoel 10 hektar). `anchor` ditekankan (gerak short lebih kentara). Ritme padat. Naskah short punya angle sendiri (1 riset → 1 long + beberapa short, tiap short angle beda).

**Dua lajur WAJIB dipisah:** `text` (naskah, boleh metaforis) vs `visual` (harfiah, ada kata terlarang abstrak + kamus konsep→objek nyata anti-simbolik-cliche). Nama tokoh historis eksplisit + detail.

---

## SHAPE narasi.json (ringkas)

- `illustration`: weight, anchor?, motion?, visual, text
- `reveal/sebab-akibat`: points[] (text/icon/accent)
- `reveal/proses`: steps[]
- `reveal/perbandingan`: left{}/right{} (label/text/icon)
- `reveal/struktur`: root{}/children[]
- `reveal/angka`: value/label/accent (value selalu String!)
- `reveal/dramatic`: points[] (teks per-elemen, gede-then-settle, maks 5)
- `data`: fase mendatang

Lihat SPEC-narasi-json.md & contoh untuk detail field.

---

## YANG AKAN DATANG (urutan disarankan)

**Urutan kerja:** ad-hoc inject ✅ → CLI `--mode` refactor ✅ → reveal zoom (total-fix baked) ✅ → hapus MP4 reveal ✅ → sekarang giliran renderer `element` (`--mode anim`). Scope baru, branch sendiri. Jangan buka dua front barengan.

### 1. Mini-tool `element` (PNG transparan dianimasiin) — BERIKUTNYA
Renderer BARU (`renderers/element/` atau sejenis), BUKAN mode di Ken Burns. Alasan pisah: output beda kategori (alpha .mov vs Ken Burns solid MP4), konsep beda (Ken Burns = kamera gerak di atas gambar diam; element = objek gerak di atas kanvas kosong). Tahap awal: **geser TOK**, deterministik. Output ProRes 4444 alpha (.mov) buat ditempel di CapCut tinggal atur lokasi. Pemanggilan: `--mode anim --image path.png [--config anim.json] [--output ...]`; kontrak config `anim` udah terdaftar (`{anim?, direction?}`, direction default `rtl` = kanan→kiri). PNG dipasang apa adanya (ga auto-scale) — render gede biar bisa dikecilin di CapCut tanpa rugi kualitas (gedein = pecah, kecilin = aman). Masuk dari luar frame, boleh kepanjangan (potong di CapCut). Ikut `--format` long/short. Param detail (jarak/durasi/easing) DEFAULT TERSEMBUNYI di config python dulu — JANGAN ekspos jadi flag/knob sebelum kebukti perlu. Wadah `element/` nampung format animasi lain ke depan TANPA nyentuh Ken Burns. JANGAN bikin sistem animasi general dulu — satu gerakan, verifikasi, baru nambah.

### 2. `angka-rincian` (pola baru, lite) — nyusul
DIPISAH dari `angka` biasa (angka biasa sudah gede statis, tak butuh settle). Struktur: anchor (value+label gede di atas) + rincian[] (daftar muncul satu-satu di bawah, fade biasa/lite). Use-case: "40 mengalami gangguan jiwa berat → Skizofrenia. Depresi kronis. Gila." Shape usulan: pattern "angka-rincian", value, label, rincian[], accent.

---

## CARA KERJA SAMA CLAUDE DI CHAT INI

- Kalau lanjut fitur baru: jelaskan konteks, Claude kasih pertimbangan jujur (trade-off, risiko over-engineer), bukan langsung iya.
- Verifikasi tiap tahap. Satu langkah per kali.
- Untuk Vibe Code: Claude kasih prompt siap-paste untuk Claude di VS Code, dengan instruksi "baca CLAUDE.md dulu" + "berhenti, tunggu verifikasi".
- Update file ini tiap fase penting selesai biar konteks tetap hidup.
