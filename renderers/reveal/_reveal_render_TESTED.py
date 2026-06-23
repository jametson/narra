#!/usr/bin/env python3
"""
Buka Berkas — Reveal Export Tool
Render klip reveal transparan (.mov ProRes 4444) per-poin, Cara A (freeze).

Pakai:
    python render.py shot.txt
    python render.py shot.txt --solid     # background sepia ikut (bukan transparan)
    python render.py shot.txt --fps 30

Output: folder out/<nama-shot>/poin1.mov, poin2.mov, ...
Tiap file: animasi poin muncul lalu FREEZE (bisa ditarik panjang di CapCut).
"""

import asyncio, base64, json, sys, os, shutil, argparse, subprocess, tempfile
from pathlib import Path

ENGINE = Path(__file__).parent / "engine.html"
W, H = 1920, 1080

# ---------- Parser file shot ----------
def parse_shot(text):
    """
    Format file shot (.txt):
        pattern: sebab-akibat        (atau: perbandingan)
        ---
        1 | Tanam paksa diberlakukan | file-text
        2 | Hasil panen disetor | wheat
        3 | Kelaparan menyebar | skull | accent

    Untuk perbandingan, tiap baris: label | teks | icon | [accent]
    """
    pattern = "sebab-akibat"
    items = []
    body = text
    if "---" in text:
        head, body = text.split("---", 1)
        for line in head.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                if k.strip().lower() == "pattern":
                    pattern = v.strip()
    for line in body.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        accent = "accent" in [p.lower() for p in parts]
        parts = [p for p in parts if p.lower() != "accent"]
        if pattern == "perbandingan":
            items.append({"label": parts[0] if len(parts) > 0 else "",
                          "text": parts[1] if len(parts) > 1 else "",
                          "icon": parts[2] if len(parts) > 2 else "circle",
                          "accent": accent})
        else:
            # sebab-akibat: nomor | teks | icon  (nomor opsional, diabaikan utk render)
            if len(parts) >= 2 and parts[0].isdigit():
                parts = parts[1:]  # buang nomor
            items.append({"text": parts[0] if len(parts) > 0 else "",
                          "icon": parts[1] if len(parts) > 1 else "circle",
                          "accent": accent})
    return {"pattern": pattern, "items": items}


# ---------- Render via Playwright ----------
async def render_states(shot, out_dir, fps, solid, hold_seconds):
    from playwright.async_api import async_playwright

    payload_b64 = base64.b64encode(json.dumps(shot).encode()).decode()
    bg = "1" if solid else "0"
    n_points = len(shot["items"])

    # animasi masuk: durasi & easing (frame interpolation dilakukan via opacity step)
    anim_frames = max(1, int(0.55 * fps))   # ~0.55 dtk animasi masuk
    hold_frames = max(1, int(hold_seconds * fps))
    omit_bg = not solid   # solid: background ikut ke-capture; transparan: dibuang

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--force-color-profile=srgb"])
        page = await browser.new_page(viewport={"width": W, "height": H},
                                      device_scale_factor=1)
        # background transparan untuk screenshot
        await page.emulate_media(color_scheme="light")

        tmp = Path(tempfile.mkdtemp(prefix="bbreveal_"))

        for point_idx in range(1, n_points + 1):
            # tiap "poin file" = state yang menampilkan 1..point_idx,
            # dengan poin terakhir (point_idx) beranimasi masuk lalu freeze.
            frames_dir = tmp / f"p{point_idx}"
            frames_dir.mkdir(parents=True, exist_ok=True)

            url = f"file://{ENGINE}?data={payload_b64}&step={point_idx}&bg={bg}"
            await page.goto(url)
            await page.wait_for_function("window.__READY__===true")

            # Frame animasi masuk: poin terakhir fade+slide dari 0..1
            for f in range(anim_frames):
                t = (f + 1) / anim_frames
                ease = 1 - pow(1 - t, 3)  # easeOutCubic
                await page.evaluate(
                    """([idx, prog]) => {
                        const nodes = document.querySelectorAll('.node, .side');
                        const target = (document.querySelectorAll('.node').length
                            ? document.querySelectorAll('.node')[idx-1]
                            : document.querySelectorAll('.side')[idx-1]);
                        if(target){
                            target.style.opacity = prog;
                            target.style.transform = `translateY(${(1-prog)*22}px)`;
                        }
                        // arrow / divider sebelum poin terakhir tampil penuh
                    }""",
                    [point_idx, ease]
                )
                await shot_screenshot(page, frames_dir / f"f{f:04d}.png", omit_bg)

            # Frame freeze
            await page.evaluate(
                """(idx) => {
                    const target = (document.querySelectorAll('.node').length
                        ? document.querySelectorAll('.node')[idx-1]
                        : document.querySelectorAll('.side')[idx-1]);
                    if(target){ target.style.opacity=1; target.style.transform='translateY(0)'; }
                }""",
                point_idx
            )
            freeze_png = frames_dir / "freeze.png"
            await shot_screenshot(page, freeze_png, omit_bg)

            # encode: anim frames + freeze diperpanjang
            encode_clip(frames_dir, anim_frames, hold_frames, freeze_png,
                        out_dir / f"poin{point_idx}.mov", fps, solid)

        await browser.close()
        shutil.rmtree(tmp, ignore_errors=True)


async def shot_screenshot(page, path, omit=True):
    await page.screenshot(path=str(path), omit_background=omit)


def encode_clip(frames_dir, anim_frames, hold_frames, freeze_png, out_path, fps, solid=False):
    """Gabung frame animasi + freeze (diperpanjang) jadi ProRes 4444.
    Transparan: pix_fmt dengan alpha (yuva). Solid: tanpa alpha (yuv)."""
    concat = frames_dir / "list.txt"
    dur = 1.0 / fps
    with open(concat, "w") as f:
        for i in range(anim_frames):
            f.write(f"file '{(frames_dir / f'f{i:04d}.png').as_posix()}'\nduration {dur}\n")
        for _ in range(hold_frames):
            f.write(f"file '{freeze_png.as_posix()}'\nduration {dur}\n")
        f.write(f"file '{freeze_png.as_posix()}'\n")

    # solid: MP4 H.264 — kecil & CapCut-friendly (tak butuh alpha)
    # transparan: ProRes 4444 yuva — alpha channel jalan
    if solid:
        out_path = out_path.with_suffix(".mp4")
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
            "-preset", "medium", "-r", str(fps), str(out_path)
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
            "-r", str(fps), str(out_path)
        ]
    subprocess.run(cmd, check=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser(description="Buka Berkas Reveal Export")
    ap.add_argument("shot", help="file .txt berisi isi reveal")
    ap.add_argument("--solid", action="store_true", help="ikutkan background sepia (default: transparan)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--hold", type=float, default=2.0, help="detik freeze tiap poin (default 2)")
    args = ap.parse_args()

    shot_path = Path(args.shot)
    if not shot_path.exists():
        print(f"❌ File tidak ditemukan: {shot_path}")
        sys.exit(1)

    shot = parse_shot(shot_path.read_text(encoding="utf-8"))
    if not shot["items"]:
        print("❌ Tidak ada poin terbaca. Cek format file.")
        sys.exit(1)

    out_dir = Path("out") / shot_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"▶ Pola      : {shot['pattern']}")
    print(f"▶ Jumlah    : {len(shot['items'])} poin")
    print(f"▶ Mode      : {'SOLID (sepia)' if args.solid else 'TRANSPARAN'}")
    print(f"▶ Output    : {out_dir}/poin1.mov ...\n")

    asyncio.run(render_states(shot, out_dir, args.fps, args.solid, args.hold))

    print(f"\n✅ Selesai. {len(shot['items'])} file di: {out_dir}/")
    print("   Drag berurutan ke CapCut, tarik ujung tiap klip sesuai narasi.")


if __name__ == "__main__":
    main()
