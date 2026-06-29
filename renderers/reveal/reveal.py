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
SS_REVEAL = 8  # supersampling anti-jitter, sama seperti ken_burns

POLA_DIDUKUNG = {"sebab-akibat", "perbandingan", "proses", "struktur", "angka", "dramatic"}


def _zoom_vf(z_start, z_end, N_total):
    """
    Filter ffmpeg: linear zoom z_start → z_end sepanjang N_total frame.
    Anti-jitter: SS_REVEAL× supersampling + scale w DAN h eksplisit (jangan h=-2).
    Center anchor. Easing LINEAR — sengaja, biar sambungan antar-potongan kontinu.
    """
    n1 = max(1, N_total - 1)
    t_expr = f"n/{n1}"
    z_expr = f"{z_start:.6f}+({z_end:.6f}-{z_start:.6f})*({t_expr})"
    SS = SS_REVEAL
    crop_w = W * SS
    crop_h = H * SS
    w1 = f"ceil({W  * SS:.1f}*({z_expr})/2)*2"
    h1 = f"ceil({H * SS:.1f}*({z_expr})/2)*2"
    x  = f"(ceil({W  * SS:.1f}*({z_expr})/2)*2-{crop_w})/2"
    y  = f"(ceil({H * SS:.1f}*({z_expr})/2)*2-{crop_h})/2"
    return (
        f"scale=eval=frame:w='{w1}':h='{h1}':flags=bilinear,"
        f"crop={crop_w}:{crop_h}:{x}:{y},"
        f"scale={W}:{H}:flags=lanczos"
    )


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

    elif pattern == "dramatic":
        raw_words = shot.get("words", [])
        if len(raw_words) > 5:
            print(f"  [reveal:dramatic] ⚠ {len(raw_words)} words, hanya 4 pertama diambil")
            raw_words = raw_words[:5]
        words = [
            {"text": str(w.get("text", "")), "accent": bool(w.get("accent", False))}
            for w in raw_words
        ]
        return {"pattern": pattern, "words": words}

    return None


# ---------- Render via Playwright (copy dari _reveal_render_TESTED.py) ----------

async def _shot_screenshot(page, path, omit=True):
    await page.screenshot(path=str(path), omit_background=omit)


def _encode_clip(frames_dir, anim_frames, hold_frames, freeze_png, out_path, fps, z_start=1.0, z_end=1.0):
    concat = frames_dir / "list.txt"
    dur = 1.0 / fps
    with open(concat, "w") as f:
        for i in range(anim_frames):
            f.write(f"file '{(frames_dir / f'f{i:04d}.png').as_posix()}'\nduration {dur}\n")
        for _ in range(hold_frames):
            f.write(f"file '{freeze_png.as_posix()}'\nduration {dur}\n")
        f.write(f"file '{freeze_png.as_posix()}'\n")

    N_total = anim_frames + hold_frames + 1
    need_zoom = abs(z_start - 1.0) > 1e-9 or abs(z_end - 1.0) > 1e-9

    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
        "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
        "-r", str(fps),
    ]
    if need_zoom:
        cmd += ["-vf", _zoom_vf(z_start, z_end, N_total)]
    cmd.append(str(out_path))
    subprocess.run(cmd, check=True, capture_output=True)


async def _render_states(payload, out_subdir, no_shot, fps, anim_detik, hold_detik, zoom_ranges=None):
    """
    zoom_ranges: list of (z_start, z_end) per potongan (0-indexed).
                 None atau list kosong = tidak ada zoom.
    Output: ProRes 4444 .mov (alpha) saja.
    """
    from playwright.async_api import async_playwright

    payload_b64 = _urlquote(base64.b64encode(json.dumps(payload).encode()).decode(), safe="")
    bg = "0"
    pat = payload.get("pattern")
    if pat == "struktur":
        n_points = 1 + len(payload.get("children", []))
    elif pat == "angka":
        n_points = 1
    else:
        n_points = len(payload.get("items", []))

    anim_frames = max(1, int(anim_detik * fps))
    hold_frames = max(1, int(hold_detik * fps))
    omit_bg = True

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

            z_s, z_e = zoom_ranges[point_idx - 1] if zoom_ranges else (1.0, 1.0)
            out_path = out_subdir / f"{no_shot}_poin{point_idx}.mov"
            _encode_clip(frames_dir, anim_frames, hold_frames, freeze_png, out_path, fps, z_start=z_s, z_end=z_e)
            print(f"    → {out_path.name}")

        await browser.close()
        shutil.rmtree(tmp, ignore_errors=True)


async def _render_dramatic_states(payload, out_subdir, no_shot, fps, dramatic_cfg, zoom_ranges=None):
    """
    Render pola dramatic — 3 fase per kata:
      1. POP  : kecil+transparan → besar+opak di tengah (ease-out)
      2. TAHAN: beku besar di tengah (hold)
      3. SETTLE: besar → slot kecil (ease-out); dilewati kata terakhir
      Final freeze: settled state (non-last) atau big-center (last) — bisa ditarik CapCut.
    Warna: accent → merah hanya saat di tengah; begitu settle → snap ke ink.
    """
    from playwright.async_api import async_playwright

    words       = payload.get("words", [])
    slots       = payload.get("slots", [])
    pudar       = payload.get("pudar", 0.7)
    font_px     = payload.get("font_tengah_px", 130)
    ink_color   = payload.get("ink_color", "#E8DCC0")
    accent_color = payload.get("accent_color", "#C62828")
    n           = len(words)

    pop_scale_awal = dramatic_cfg.get("pop_scale_awal", 0.15)
    pop_frames     = max(1, round(dramatic_cfg.get("pop_detik", 0.3) * fps))
    tahan_frames   = max(1, round(dramatic_cfg.get("tahan_detik", 1.0) * fps))
    settle_frames  = max(1, round(dramatic_cfg.get("settle_detik", 0.4) * fps))
    hold_frames    = max(1, round(dramatic_cfg.get("hold_detik", 2.0) * fps))

    # text-shadow strings (passed to JS)
    shadow_big    = "0 1px 1px rgba(0,0,0,.9),0 3px 12px rgba(0,0,0,.8),0 0 14px rgba(0,0,0,.6)"
    shadow_settle = "0 2px 6px rgba(0,0,0,.65),0 0 4px rgba(0,0,0,.4)"

    payload_b64 = _urlquote(base64.b64encode(json.dumps(payload).encode()).decode(), safe="")
    bg = "0"
    omit_bg = True
    dur = 1.0 / fps

    # JS helper strings (reused across evaluate calls)
    JS_SET_EL = """([wi, props]) => {
        const el = document.querySelectorAll('.dword')[wi - 1];
        if (!el) return;
        if (props.left  !== undefined) el.style.left      = props.left  + '%';
        if (props.top   !== undefined) el.style.top       = props.top   + '%';
        if (props.tf    !== undefined) el.style.transform = props.tf;
        if (props.op    !== undefined) el.style.opacity   = props.op;
        const dt = el.querySelector('.dt');
        if (!dt) return;
        if (props.color  !== undefined) dt.style.color      = props.color;
        if (props.shadow !== undefined) dt.style.textShadow = props.shadow;
        if (props.fp     !== undefined) dt.style.fontSize   = props.fp + 'px';
    }"""

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--force-color-profile=srgb"])
        page = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        await page.emulate_media(color_scheme="light")
        tmp = Path(tempfile.mkdtemp(prefix="bbdramatic_"))

        for word_idx in range(1, n + 1):
            w         = words[word_idx - 1]
            slot      = slots[word_idx - 1]
            is_last   = (word_idx == n)
            tgt_x     = slot.get("x", 50)
            tgt_y     = slot.get("y", 50)
            tgt_scale = slot.get("scale", 1.0)
            cur_color = accent_color if w.get("accent") else ink_color

            pdir = tmp / f"p{word_idx}"
            pdir.mkdir(parents=True, exist_ok=True)

            url = f"file://{ENGINE}?data={payload_b64}&step={word_idx}&bg={bg}"
            await page.goto(url)
            await page.wait_for_function("window.__READY__===true")

            # Set font-size pada current word (settled sudah diset engine)
            await page.evaluate(JS_SET_EL, [word_idx, {"fp": font_px}])

            # --- FASE 1: POP (kecil+transparan → besar+opak) ---
            for f in range(pop_frames):
                t    = (f + 1) / pop_frames
                ease = 1 - pow(1 - t, 3)
                cs   = pop_scale_awal + (1.0 - pop_scale_awal) * ease
                co   = ease
                await page.evaluate(JS_SET_EL, [word_idx, {
                    "tf": f"translate(-50%,-50%) scale({cs})",
                    "op": co, "color": cur_color, "shadow": shadow_big
                }])
                await _shot_screenshot(page, pdir / f"pop_{f:04d}.png", omit_bg)

            # Beku tahan: big-center, full opacity, warna current
            await page.evaluate(JS_SET_EL, [word_idx, {
                "tf": "translate(-50%,-50%) scale(1)",
                "op": 1.0, "color": cur_color, "shadow": shadow_big
            }])
            tahan_png = pdir / "tahan.png"
            await _shot_screenshot(page, tahan_png, omit_bg)

            # --- FASE 3: SETTLE (besar → slot) — dilewati kata terakhir ---
            settle_pngs = []
            if not is_last:
                # Snap warna ke ink sebelum mulai settle
                await page.evaluate(JS_SET_EL, [word_idx, {
                    "color": ink_color, "shadow": shadow_settle
                }])
                for f in range(settle_frames):
                    t    = (f + 1) / settle_frames
                    ease = 1 - pow(1 - t, 3)
                    cx   = 50 + (tgt_x - 50) * ease
                    cy   = 50 + (tgt_y - 50) * ease
                    cs   = 1.0 + (tgt_scale - 1.0) * ease
                    co   = 1.0 + (pudar - 1.0) * ease
                    await page.evaluate(JS_SET_EL, [word_idx, {
                        "left": cx, "top": cy,
                        "tf": f"translate(-50%,-50%) scale({cs})", "op": co
                    }])
                    sp = pdir / f"settle_{f:04d}.png"
                    await _shot_screenshot(page, sp, omit_bg)
                    settle_pngs.append(sp)

            # Freeze final: settled (non-last) atau big-center (last)
            if is_last:
                freeze_png = tahan_png   # kata terakhir tetap besar di tengah
            else:
                await page.evaluate(JS_SET_EL, [word_idx, {
                    "left": tgt_x, "top": tgt_y,
                    "tf": f"translate(-50%,-50%) scale({tgt_scale})",
                    "op": pudar, "color": ink_color, "shadow": shadow_settle
                }])
                freeze_png = pdir / "freeze.png"
                await _shot_screenshot(page, freeze_png, omit_bg)

            # --- TULIS CONCAT ---
            concat_path = pdir / "list.txt"
            with open(concat_path, "w") as cf:
                for f in range(pop_frames):
                    cf.write(f"file '{(pdir / f'pop_{f:04d}.png').as_posix()}'\nduration {dur}\n")
                for _ in range(tahan_frames):
                    cf.write(f"file '{tahan_png.as_posix()}'\nduration {dur}\n")
                for sp in settle_pngs:
                    cf.write(f"file '{sp.as_posix()}'\nduration {dur}\n")
                for _ in range(hold_frames):
                    cf.write(f"file '{freeze_png.as_posix()}'\nduration {dur}\n")
                cf.write(f"file '{freeze_png.as_posix()}'\n")

            # --- ENCODE ---
            n_settle_frames = 0 if is_last else settle_frames
            N_total = pop_frames + tahan_frames + n_settle_frames + hold_frames + 1
            z_s, z_e = zoom_ranges[word_idx - 1] if zoom_ranges else (1.0, 1.0)
            need_zoom = abs(z_s - 1.0) > 1e-9 or abs(z_e - 1.0) > 1e-9

            out_path = out_subdir / f"{no_shot}_poin{word_idx}.mov"
            cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_path),
                   "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                   "-r", str(fps)]
            if need_zoom:
                cmd += ["-vf", _zoom_vf(z_s, z_e, N_total)]
            cmd.append(str(out_path))
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode != 0:
                raise subprocess.CalledProcessError(result.returncode, cmd, result.stderr)
            print(f"    → {out_path.name}")

        await browser.close()
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- Entry point dipanggil dispatcher ----------

def render_reveal(shot, no_bab, no_shot, dna, motion, out_dir, flat=False):
    """
    shot    : dict shot dari narasi.json (type='reveal')
    no_bab  : str nomor bab
    no_shot : str nomor shot (untuk naming output)
    dna     : config/dna.json
    motion  : config/motion.json
    out_dir : Path root output reveal (dispatcher kasih out/'reveal')
    flat    : True = output langsung ke out_dir (tanpa subfolder bab{N}), untuk ad-hoc
    """
    pattern = shot.get("pattern", "")

    if pattern not in POLA_DIDUKUNG:
        print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — pola belum diimplementasi, skip")
        return

    payload = _shot_ke_payload(shot)
    if not payload:
        print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — tidak ada item, skip")
        return

    _pastikan_icons()
    out_subdir = Path(out_dir) if flat else Path(out_dir) / f"bab{no_bab}"
    out_subdir.mkdir(parents=True, exist_ok=True)
    fps = dna.get("kanvas", {}).get("fps", 30)

    # --- dramatic: jalur render khusus ---
    if pattern == "dramatic":
        words = payload.get("words", [])
        n = len(words)
        if n == 0:
            print(f"  [reveal:dramatic] bab{no_bab}/shot{no_shot} — tidak ada words, skip")
            return
        dramatic_cfg = motion.get("dramatic", {})
        layout_cfg   = dramatic_cfg.get("layout", {})
        slots        = layout_cfg.get(str(n), [])
        if len(slots) != n:
            print(f"  [reveal:dramatic] bab{no_bab}/shot{no_shot} — layout untuk {n} words tidak ada di config/motion.json, skip")
            return
        payload["slots"]          = slots
        payload["pudar"]          = dramatic_cfg.get("pudar_settle", 0.7)
        payload["font_tengah_px"] = dramatic_cfg.get("font_tengah_px", 130)
        payload["ink_color"]      = dna.get("warna", {}).get("ink", "#E8DCC0")
        payload["accent_color"]   = dna.get("warna", {}).get("aksen", "#C62828")

        reveal_cfg   = motion.get("reveal", {})
        zoom_enabled = reveal_cfg.get("reveal_zoom_enabled", False)
        zoom_total   = reveal_cfg.get("reveal_zoom_total", 0.06)
        if zoom_enabled and n > 0:
            per = zoom_total / n
            zoom_ranges_d = [(1.0 + i * per, 1.0 + (i + 1) * per) for i in range(n)]
        else:
            zoom_ranges_d = None

        print(f"  [reveal:dramatic] bab{no_bab}/shot{no_shot} — {n} words, render...")
        asyncio.run(_render_dramatic_states(payload, out_subdir, no_shot, fps, dramatic_cfg, zoom_ranges=zoom_ranges_d))
        return

    # --- pola lain: jalur render standar ---
    if pattern == "struktur":
        n = 1 + len(payload.get("children", []))
    elif pattern == "angka":
        n = 1
    else:
        n = len(payload.get("items", []))
    if n == 0:
        print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — tidak ada item, skip")
        return

    reveal_cfg  = motion.get("reveal", {})
    anim_detik  = reveal_cfg.get("anim_masuk_detik", 0.55)
    hold_detik  = reveal_cfg.get("hold_detik", 2.0)
    zoom_enabled = reveal_cfg.get("reveal_zoom_enabled", False)
    zoom_total   = reveal_cfg.get("reveal_zoom_total", 0.06)

    if zoom_enabled and n > 0:
        per = zoom_total / n
        zoom_ranges = [(1.0 + i * per, 1.0 + (i + 1) * per) for i in range(n)]
    else:
        zoom_ranges = None

    print(f"  [reveal:{pattern}] bab{no_bab}/shot{no_shot} — {n} poin, render...")
    asyncio.run(_render_states(payload, out_subdir, no_shot, fps, anim_detik, hold_detik, zoom_ranges=zoom_ranges))
