"""
renderers/ken_burns/ken_burns.py — Ken Burns effect untuk shot illustration.

Input : path gambar 2K JPG 16:9, shot dict, config dna/motion
Output: MP4 H.264 (yuv420p, crf 16), 1920×1080, 30fps, TANPA audio

Pendekatan: scale 4× supersampling + fixed crop + lanczos downscale.

Kenapa bukan zoompan:
  zoompan mengkuantisasi posisi crop ke pixel integer di ruang INPUT → jitter untuk
  gerakan lambat (heavy zoom 0.08 over 10s = 0.3 px/frame → loncat setiap 3 frame).

Kenapa bukan scale+crop 1×:
  Dimensi output harus genap (yuv420p). Dengan langkah 2-px di skala 1×, zoom berubah
  tiap ~4 frame untuk heavy weight → terasa "tangga" (staircase).

Solusi — 4× supersampling:
  1. scale gambar ke SS×base_w wide (SS=4) — lebar berubah tiap frame (step 2-px di
     skala 4× = 0.5-px di output → tidak terlihat)
  2. crop TETAP SS×1920 × SS×1080 dari tengah — posisi berubah tiap frame halus
  3. scale turun ke 1920×1080 via lanczos — anti-aliasing + kualitas

Easing: smoothstep ease-in-out: p = t²(3−2t)
  Mulai pelan, tengah kencang, akhir pelan — seperti CapCut.
"""

import json, subprocess
from pathlib import Path

_alt_counter = 0

SS = 4  # supersampling factor; naikkan kalau masih terlihat tangga, turunkan bila terlalu lambat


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


def render_illustration(image_path, shot, bab_no, shot_no, dna, motion_cfg, out_dir):
    """
    Render satu shot illustration → MP4 Ken Burns.

    image_path : Path ke file gambar (2K, 16:9 atau mendekati)
    shot       : dict dari narasi.json (type='illustration')
    bab_no     : str nomor bab
    shot_no    : str/int nomor shot (nama output: {shot_no}.mp4)
    dna        : config/dna.json
    motion_cfg : config/motion.json
    out_dir    : Path direktori output per bab (mis. output/illustration/bab1/)
    """
    global _alt_counter
    from core.duration import durasi_shot

    weight = shot.get("weight", "medium")
    text   = shot.get("text", "")

    # --- durasi ---
    dur        = durasi_shot(text, weight, motion_cfg)
    total_secs = dur["total"]
    fps        = dna.get("kanvas", {}).get("fps", 30)
    n_frames   = max(2, round(total_secs * fps))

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

    # --- zoom range dari config ---
    z_cfg = motion_cfg["ken_burns"]["zoom"][weight]   # mis. [1.00, 1.08]
    z_start, z_end = (z_cfg[0], z_cfg[1]) if direction == "zoom-in" else (z_cfg[1], z_cfg[0])

    # --- scale-to-fill: hitung base_w agar gambar fill 1920×1080 di z=1.00 ---
    img_w, img_h = _get_image_dims(image_path)
    base_scale   = max(1920 / img_w, 1080 / img_h)
    base_w       = img_w * base_scale   # >= 1920, bisa > 1920 untuk gambar non-16:9

    # --- ekspresi zoom dengan smoothstep ease-in-out ---
    # t = n / (n_frames-1) ∈ [0,1]
    # smoothstep(t) = t²(3 − 2t)  → 0 di t=0, 1 di t=1, derivatif 0 di kedua ujung
    n1       = max(1, n_frames - 1)
    t_expr   = f"n/{n1}"
    ease     = f"({t_expr})*({t_expr})*(3-2*({t_expr}))"
    z_expr   = f"({z_start:.6f})+({z_end:.6f}-{z_start:.6f})*({ease})"

    # --- pipeline 4× supersampling ---
    # 1) scale ke SS×base_w wide (berubah per-frame via z_expr)
    #    bilinear cukup untuk upscale — kualitas datang dari lanczos downscale
    # 2) crop TETAP SS×1920 × SS×1080 dari tengah
    # 3) scale turun ke 1920×1080 lanczos (anti-aliased)
    crop_w   = 1920 * SS   # 7680
    crop_h   = 1080 * SS   # 4320
    w1_expr  = f"ceil({base_w * SS:.2f}*({z_expr})/2)*2"

    vf = (
        f"scale=eval=frame:w='{w1_expr}':h=-2:flags=bilinear,"
        f"crop={crop_w}:{crop_h}:(iw-{crop_w})/2:(ih-{crop_h})/2,"
        f"scale=1920:1080:flags=lanczos"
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

    print(f"  [ken_burns:{direction}] bab{bab_no}/shot{shot_no} — {total_secs:.1f}s ({dur['kata']} kata, {weight})")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"    ✗ ffmpeg error:\n{result.stderr[-800:]}")
        result.check_returncode()
    print(f"    → {out_path.name}")

    return out_path
