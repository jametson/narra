"""
renderers/ken_burns/ken_burns.py — Ken Burns effect untuk shot illustration.

Input : path gambar, shot dict, config dna/motion, fmt ('long'|'short')
Output: MP4 H.264 (yuv420p, crf 16), dimensi dari dna kanvas profil, 30fps, TANPA audio
  long  → 1920×1080 (16:9)
  short → 1080×1920 (9:16)

Pendekatan: scale 4× supersampling + fixed crop + lanczos downscale.
  1. scale gambar ke SS×base_w×z wide per-frame (bilinear, cepat)
  2. crop TETAP SS×W × SS×H — posisi dihitung dari n via z_expr (bukan iw/ih)
     PENTING: iw/ih di crop filter tidak dievaluasi per frame → pakai n-based expr
  3. scale turun ke W×H via lanczos

Easing: long = smoothstep p = t²(3−2t) penuh (0→1); short = windowed smoothstep (t_start→t_end dari kurva penuh, remap ke 0–1) — pelan→kencang→masih-gerak-saat-cut.
Anchor: center (default) | left | right — dari field 'anchor' di shot JSON.
Zoom: profil 'zoom' (long) atau 'zoom_short' (short) dari motion.json.
"""

import json, subprocess
from pathlib import Path

_alt_counter = 0

SS = 8  # supersampling factor; 8 = loncatan 2px di ruang SS = 0.25px output (hampir tak terlihat)


def reset_alternate_counter():
    global _alt_counter
    _alt_counter = 0


def _get_image_dims(path):
    """Query lebar & tinggi gambar via ffprobe."""
    cmd = [
        "ffprobe", "-v", "quiet",
        "-show_streams", "-select_streams", "v",
        "-of", "json", str(path),
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    return s["width"], s["height"]


def render_illustration(image_path, shot, bab_no, shot_no, dna, motion_cfg, out_dir, fmt="long"):
    """
    Render satu shot illustration → MP4 Ken Burns.

    image_path : Path ke file gambar (sesuai AR format: 16:9 untuk long, 9:16 untuk short)
    shot       : dict dari narasi.json (type='illustration')
    bab_no     : str nomor bab
    shot_no    : str/int nomor shot (nama output: {shot_no}.mp4)
    dna        : config/dna.json
    motion_cfg : config/motion.json
    out_dir    : Path direktori output per bab (mis. output/illustration/bab1/)
    fmt        : 'long' (16:9, default) | 'short' (9:16)
    """
    global _alt_counter
    from core.duration import durasi_shot

    # --- dimensi output dari profil format ---
    profil = dna["kanvas"]["profil"][fmt]
    W, H   = profil["lebar"], profil["tinggi"]

    weight = shot.get("weight", "medium")
    text   = shot.get("text", "")
    anchor = shot.get("anchor", "center")   # center | left | right

    # --- durasi (jeda cerna berbeda untuk short) ---
    jeda_key    = "jeda_cerna_detik_short" if fmt == "short" else "jeda_cerna_detik"
    motion_eff  = {**motion_cfg, "jeda_cerna_detik": motion_cfg.get(jeda_key, motion_cfg["jeda_cerna_detik"])}
    dur         = durasi_shot(text, weight, motion_eff)
    total_secs  = dur["total"]
    fps         = dna.get("kanvas", {}).get("fps", 30)
    n_frames    = max(2, round(total_secs * fps))

    # --- arah motion ---
    shot_motion = shot.get("motion") or ""
    if shot_motion in ("zoom-in", "zoom-out"):
        direction = shot_motion
    else:
        default = motion_cfg["ken_burns"]["motion_default"].get(weight, "zoom-in")
        if default == "alternate":
            direction = "zoom-in" if _alt_counter % 2 == 0 else "zoom-out"
            _alt_counter += 1
        else:
            direction = default

    # --- zoom range: zoom_short untuk short, zoom untuk long ---
    zoom_key = "zoom_short" if fmt == "short" else "zoom"
    z_cfg    = motion_cfg["ken_burns"][zoom_key][weight]
    z_start, z_end = (z_cfg[0], z_cfg[1]) if direction == "zoom-in" else (z_cfg[1], z_cfg[0])

    # --- scale-to-fill: hitung base_w/base_h agar gambar fill W×H di z=1.00 ---
    img_w, img_h = _get_image_dims(image_path)
    base_scale   = max(W / img_w, H / img_h)
    base_w       = img_w * base_scale   # >= W
    base_h       = img_h * base_scale   # >= H

    # --- easing ---
    # Long : smoothstep penuh p = t²(3−2t), t: 0→1
    # Short: windowed smoothstep — render window [t_start, t_end] dari kurva penuh, remap ke 0–1
    #   efek: fase paling-pelan di awal terpotong (mulai lebih bergerak dari long),
    #          fase melambat-sampai-diam di akhir terpotong (masih ada momentum saat cut).
    #   semua konstanta dihitung di Python → ekspresi ffmpeg bebas koma-dalam-fungsi.
    n1     = max(1, n_frames - 1)
    t_expr = f"n/{n1}"
    if fmt == "short":
        t_s  = motion_cfg["ken_burns"].get("easing_short_t_start", 0.12)
        t_e  = motion_cfg["ken_burns"].get("easing_short_t_end",   0.85)
        ss   = lambda x: x * x * (3 - 2 * x)
        ss_s = ss(t_s)
        ss_e = ss(t_e)
        span = t_e - t_s
        denom = ss_e - ss_s
        # t_eff = t_start + t*(t_end-t_start)  ←  semua literal, tidak ada pow/max
        te   = f"({t_s:.6f}+({t_expr})*{span:.6f})"
        raw  = f"({te})*({te})*(3-2*({te}))"
        ease = f"(({raw})-{ss_s:.6f})/{denom:.6f}"
    else:
        ease = f"({t_expr})*({t_expr})*(3-2*({t_expr}))"  # smoothstep penuh

    z_expr = f"({z_start:.6f})+({z_end:.6f}-{z_start:.6f})*({ease})"

    # --- pipeline 4× supersampling ---
    # 1) scale ke SS×base_w×z wide per-frame (bilinear, cepat)
    # 2) crop TETAP SS×W × SS×H
    #    KRITIS: x/y dihitung dari z_expr (bukan iw/ih — iw tidak dievaluasi per frame di crop)
    # 3) scale turun ke W×H lanczos
    crop_w  = W * SS
    crop_h  = H * SS
    # w dan h KEDUANYA eksplisit dengan ceil-to-even yang sama persis.
    # JANGAN pakai h=-2 (auto dari w): h=-2 quantize dari w yang sudah dibulatkan
    # → h loncat tidak sinkron → y_expr mismatch → bounce vertikal per frame.
    w1_expr = f"ceil({base_w * SS:.2f}*({z_expr})/2)*2"
    h1_expr = f"ceil({base_h * SS:.2f}*({z_expr})/2)*2"

    # x: geser horizontal sesuai anchor — pakai formula kuantisasi yang sama dengan w1_expr
    # JANGAN pakai max()/min() — koma di dalam expr diinterpretasi ffmpeg sbg pemisah filter
    # base_w >= W by design (scale-to-fill), jadi range_x >= 0 selalu
    range_x = f"(ceil({base_w * SS:.2f}*({z_expr})/2)*2-{crop_w})"
    if anchor == "left":
        x_expr = "0"
    elif anchor == "right":
        x_expr = range_x
    else:  # center
        x_expr = f"{range_x}/2"

    # y: selalu center — pakai formula kuantisasi yang sama dengan h1_expr
    # Ini yang membuat y sinkron dengan tinggi aktual frame → tidak ada bounce vertikal
    y_expr = f"(ceil({base_h * SS:.2f}*({z_expr})/2)*2-{crop_h})/2"

    vf = (
        f"scale=eval=frame:w='{w1_expr}':h='{h1_expr}':flags=bilinear,"
        f"crop={crop_w}:{crop_h}:{x_expr}:{y_expr},"
        f"scale={W}:{H}:flags=lanczos"
    )

    # --- output ---
    out_dir  = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{shot_no}.mp4"

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", str(fps), "-i", str(image_path),
        "-vf", vf,
        "-vframes", str(n_frames),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
        "-preset", "medium",
        str(out_path),
    ]

    anchor_tag = f",anchor:{anchor}" if anchor != "center" else ""
    print(f"  [ken_burns:{direction}{anchor_tag}] bab{bab_no}/shot{shot_no} — {total_secs:.1f}s ({dur['kata']} kata, {weight}, {fmt})")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"    ✗ ffmpeg error:\n{result.stderr[-800:]}")
        result.check_returncode()
    print(f"    → {out_path.name}")

    return out_path
