"""
renderers/reveal/reveal.py
Wrapper render_reveal() untuk dipanggil dispatcher.

Input : shot dict dari narasi.json + config dna/motion
Output: output/reveal/bab{N}/{no_shot}_poin{X}.mov  (ProRes 4444, transparan, Cara A)

Logika render (Playwright + ffmpeg) copy persis dari _reveal_render_TESTED.py —
hanya input dan path output yang disesuaikan.
"""

import asyncio, base64, json, shutil, subprocess, tempfile
from pathlib import Path
from urllib.parse import quote as _urlquote

ENGINE = Path(__file__).parent / "engine.html"
ICONS_SRC = Path(__file__).parent.parent.parent / "core" / "icons.js"
ICONS_DST = Path(__file__).parent / "icons.js"

W, H = 1920, 1080

POLA_DIDUKUNG = {"sebab-akibat", "perbandingan", "proses", "struktur", "angka"}


def _pastikan_icons():
    if not ICONS_DST.exists():
        ICONS_DST.symlink_to(ICONS_SRC)


def _shot_ke_payload(shot):
    """Konversi shot JSON (narasi.json) → format payload {pattern, items[]} untuk engine.html."""
    pattern = shot["pattern"]
    if pattern == "sebab-akibat":
        items = [
            {"text": p.get("text", ""), "icon": p.get("icon", "circle"), "accent": bool(p.get("accent", False))}
            for p in shot.get("points", [])
        ]
        return {"pattern": pattern, "items": items}

    elif pattern == "perbandingan":
        L = shot.get("left", {})
        R = shot.get("right", {})
        items = [
            {"label": L.get("label", ""), "text": L.get("text", ""), "icon": L.get("icon", "circle"), "accent": bool(L.get("accent", False))},
            {"label": R.get("label", ""), "text": R.get("text", ""), "icon": R.get("icon", "circle"), "accent": bool(R.get("accent", False))},
        ]
        return {"pattern": pattern, "items": items}

    elif pattern == "proses":
        items = [
            {"text": s.get("text", ""), "icon": s.get("icon", "circle"), "accent": bool(s.get("accent", False))}
            for s in shot.get("steps", [])
        ]
        return {"pattern": pattern, "items": items}

    elif pattern == "struktur":
        r = shot.get("root", {})
        root = {"text": r.get("text", ""), "icon": r.get("icon", "circle"), "accent": bool(r.get("accent", False))}
        children = [
            {"text": c.get("text", ""), "icon": c.get("icon", "circle"), "accent": bool(c.get("accent", False))}
            for c in shot.get("children", [])
        ]
        return {"pattern": pattern, "root": root, "children": children}

    elif pattern == "angka":
        return {
            "pattern": pattern,
            "value": shot.get("value", ""),
            "label": shot.get("label", ""),
            "accent": bool(shot.get("accent", False)),
        }

    return None


# ---------- Render via Playwright (copy dari _reveal_render_TESTED.py) ----------

async def _shot_screenshot(page, path, omit=True):
    await page.screenshot(path=str(path), omit_background=omit)


def _encode_clip(frames_dir, anim_frames, hold_frames, freeze_png, out_path, fps, solid=False):
    concat = frames_dir / "list.txt"
    dur = 1.0 / fps
    with open(concat, "w") as f:
        for i in range(anim_frames):
            f.write(f"file '{(frames_dir / f'f{i:04d}.png').as_posix()}'\nduration {dur}\n")
        for _ in range(hold_frames):
            f.write(f"file '{freeze_png.as_posix()}'\nduration {dur}\n")
        f.write(f"file '{freeze_png.as_posix()}'\n")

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


async def _render_states(payload, out_subdir, no_shot, fps, anim_detik, hold_detik, solid=False):
    from playwright.async_api import async_playwright

    payload_b64 = _urlquote(base64.b64encode(json.dumps(payload).encode()).decode(), safe="")
    bg = "1" if solid else "0"
    pat = payload.get("pattern")
    if pat == "struktur":
        n_points = 1 + len(payload.get("children", []))
    elif pat == "angka":
        n_points = 1
    else:
        n_points = len(payload.get("items", []))

    anim_frames = max(1, int(anim_detik * fps))
    hold_frames = max(1, int(hold_detik * fps))
    omit_bg = not solid

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--force-color-profile=srgb"])
        page = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        await page.emulate_media(color_scheme="light")

        tmp = Path(tempfile.mkdtemp(prefix="bbreveal_"))

        for point_idx in range(1, n_points + 1):
            frames_dir = tmp / f"p{point_idx}"
            frames_dir.mkdir(parents=True, exist_ok=True)

            url = f"file://{ENGINE}?data={payload_b64}&step={point_idx}&bg={bg}"
            await page.goto(url)
            await page.wait_for_function("window.__READY__===true")

            for f in range(anim_frames):
                t = (f + 1) / anim_frames
                ease = 1 - pow(1 - t, 3)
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
                    }""",
                    [point_idx, ease]
                )
                await _shot_screenshot(page, frames_dir / f"f{f:04d}.png", omit_bg)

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
            await _shot_screenshot(page, freeze_png, omit_bg)

            out_path = out_subdir / f"{no_shot}_poin{point_idx}.mov"
            _encode_clip(frames_dir, anim_frames, hold_frames, freeze_png, out_path, fps, solid)
            print(f"    → {out_path.name}")

        await browser.close()
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- Entry point dipanggil dispatcher ----------

def render_reveal(shot, no_bab, no_shot, dna, motion, out_dir):
    """
    shot    : dict shot dari narasi.json (type='reveal')
    no_bab  : str nomor bab
    no_shot : str nomor shot (untuk naming output)
    dna     : config/dna.json
    motion  : config/motion.json
    out_dir : Path root output reveal (dispatcher kasih out/'reveal')
    """
    pattern = shot.get("pattern", "")

    if pattern not in POLA_DIDUKUNG:
        print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — pola belum diimplementasi, skip")
        return

    payload = _shot_ke_payload(shot)
    if not payload:
        print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — tidak ada item, skip")
        return

    if pattern == "struktur":
        n = 1 + len(payload.get("children", []))
    elif pattern == "angka":
        n = 1
    else:
        n = len(payload.get("items", []))
    if n == 0:
        print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — tidak ada item, skip")
        return

    _pastikan_icons()

    out_subdir = Path(out_dir) / f"bab{no_bab}"
    out_subdir.mkdir(parents=True, exist_ok=True)

    fps = dna.get("kanvas", {}).get("fps", 30)
    anim_detik = motion.get("reveal", {}).get("anim_masuk_detik", 0.55)
    hold_detik = motion.get("reveal", {}).get("hold_detik", 2.0)

    print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — {n} poin, render...")
    asyncio.run(_render_states(payload, out_subdir, no_shot, fps, anim_detik, hold_detik))
