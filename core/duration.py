"""
core/duration.py — hitung durasi shot illustration.
Logika final (deterministik), sudah diimplementasi.
"""


def hitung_kata(text: str) -> int:
    """Jumlah kata = akurat (kerjaan script, bukan AI)."""
    return len([w for w in text.strip().split() if w])


def durasi_shot(text: str, weight: str, motion_cfg: dict) -> dict:
    """
    Kembalikan rincian durasi (detik) untuk satu shot illustration.
    motion_cfg = isi config/motion.json
    """
    wpm = motion_cfg["wpm"].get(weight, motion_cfg["wpm"]["medium"])
    jeda = motion_cfg["jeda_cerna_detik"].get(weight, 0.0)
    buffer = motion_cfg["buffer_detik"]["nilai"]

    kata = hitung_kata(text)
    baca = kata / (wpm / 60.0) if wpm else 0.0
    total = baca + jeda + buffer

    return {
        "kata": kata,
        "wpm": wpm,
        "durasi_baca": round(baca, 2),
        "jeda_cerna": jeda,
        "buffer": buffer,
        "total": round(total, 2),
    }


if __name__ == "__main__":
    # smoke test cepat
    cfg = {
        "wpm": {"heavy": 105, "medium": 125, "light": 150},
        "jeda_cerna_detik": {"heavy": 3.0, "medium": 1.0, "light": 0.0},
        "buffer_detik": {"nilai": 1.5},
    }
    for w in ("heavy", "medium", "light"):
        print(w, durasi_shot("Dia berdiri di sana untuk terakhir kalinya sebagai orang bebas", w, cfg))
