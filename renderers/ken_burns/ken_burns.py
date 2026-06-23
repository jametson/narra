"""
renderers/ken_burns/ken_burns.py — BELUM DIIMPLEMENTASI (untuk Vibe Code)

TUGAS: ubah gambar ilustrasi statik (2K, JPG, 16:9) jadi video MP4 ber-Ken Burns.

INPUT (dari dispatcher, per shot type=illustration):
  - path gambar: konten/{judul}/images/bab{N}/{no}.jpg
  - shot data: { weight, motion?, visual, text }
    (visual berisi "Shot Size, Camera Angle, deskripsi..." — tapi tools TIDAK perlu parse itu;
     komposisi cuma untuk generate gambar, zoom tools selalu tengah)
  - config: config/motion.json (ken_burns + wpm + jeda_cerna + buffer)

LOGIKA DURASI (dihitung di sini, BUKAN dari AI):
  durasi_baca = jumlah_kata(text) / (wpm[weight] / 60)
  durasi_shot = durasi_baca + jeda_cerna[weight] + buffer
  (jumlah kata dihitung script = akurat, jangan andalkan AI)

LOGIKA MOTION:
  - kalau shot.motion ada ("zoom-in"/"zoom-out") → pakai itu
  - kalau kosong → motion_default[weight] dari config
    - "alternate" (medium) = selang-seling in/out deterministik per kemunculan medium
  - kedalaman zoom dari config ken_burns.zoom[weight], mis [1.00, 1.08]
  - zoom SELALU anchor tengah (config anchor=center). Komposisi (shot size/camera angle) di visual diabaikan tools — cuma utk generate gambar
  - easing ease-out: gerak melambat di ujung → aman dipotong di CapCut

TEKNIS:
  - gambar 2K beri ruang zoom tanpa pecah (target output 1920x1080)
  - render frame per detik*fps, interpolasi scale dengan ease-out
  - encode MP4 H.264 (yuv420p, crf ~16), 30fps — full screen, TANPA transparansi
  - PERTIMBANGKAN: ffmpeg punya filter zoompan yang bisa lakukan ini tanpa render frame manual
    (lebih cepat di Mac M2). Eksplorasi `zoompan` filter sebagai opsi utama.

OUTPUT:
  konten/{judul}/output/illustration/bab{N}/{no}.mp4

KALAU GAMBAR TIDAK ADA:
  skip + catat ke daftar (dilaporkan di akhir oleh dispatcher)

CATATAN: scope murni visual, TANPA audio. Backsound/voiceover di CapCut.
"""

# TODO (Vibe Code): implementasi di sini.
def render_illustration(image_path, shot, bab_no, shot_no, dna, motion, out_dir):
    raise NotImplementedError("Ken Burns belum diimplementasi — lihat docstring untuk spesifikasi.")
