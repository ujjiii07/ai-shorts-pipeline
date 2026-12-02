#!/usr/bin/env python3
"""GPU 2.5D Depth Parallax, Motion-Graphics, VFX & BT.709 H.264 renderer for MPT 3-channel automation."""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timedelta, timezone
from typing import Any

_MPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_MPT_DIR) not in sys.path:
    sys.path.insert(0, str(_MPT_DIR))

from image_gen_mpt import (
    GPU_VENV_PYTHON,
    check_webinar_and_gpu_preflight,
    find_existing_scene,
    generate_missing_scenes_sdxl,
)
from llm_review_mpt import verify_scene_review_artifact, verify_script_review_artifact
from validate_episode_mpt import PROJECT_ROOT, find_ffmpeg, load_channels, load_rules, validate_episode_data

W, H = 1080, 1920
FPS = 30
IST = timezone(timedelta(hours=5, minutes=30))


def _ensure_gpu_venv_python() -> None:
    try:
        import PIL  # noqa: F401
        import torch  # noqa: F401
        import transformers  # noqa: F401
        return
    except ImportError:
        if os.environ.get("MPT_RENDER_REEXEC") == "1":
            raise
        if not GPU_VENV_PYTHON.exists():
            raise RuntimeError(f"Required GPU virtualenv interpreter not found at {GPU_VENV_PYTHON}")
        env = os.environ.copy()
        env["MPT_RENDER_REEXEC"] = "1"
        res = subprocess.run([str(GPU_VENV_PYTHON), *sys.argv], env=env)
        raise SystemExit(res.returncode)


def ease_in_out_sine(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def _motion_trajectory(motion_preset: str, p: float) -> tuple[float, float, float, float]:
    e = ease_in_out_sine(p)
    mapping = {
        "push_in": (-24 + 48 * e, 14 - 28 * e, 1.00 + 0.09 * e, -0.004 + 0.008 * e),
        "pull_out": (30 - 60 * e, -12 + 24 * e, 1.09 - 0.08 * e, 0.006 - 0.012 * e),
        "orbit_left": (36 - 72 * e, 18 - 32 * e, 1.03 + 0.05 * e, 0.008 - 0.016 * e),
        "orbit_right": (-36 + 72 * e, -14 + 28 * e, 1.03 + 0.05 * e, -0.008 + 0.016 * e),
        "pedestal_up": (-16 + 32 * e, 30 - 60 * e, 1.02 + 0.06 * e, 0.004 - 0.008 * e),
        "creep_forward": (20 - 40 * e, 20 - 38 * e, 1.00 + 0.095 * e, 0.005 - 0.010 * e),
        "slider_track": (-42 + 84 * e, -6 + 12 * e, 1.02 + 0.05 * e, -0.005 + 0.010 * e),
        "zen_orbit": (
            26 * math.sin(2.0 * math.pi * p * 0.75),
            16 * math.cos(math.pi * p),
            1.02 + 0.06 * e,
            0.005 * math.sin(2.0 * math.pi * p),
        ),
    }
    return mapping.get(motion_preset, mapping["push_in"])


def _boom_shake_offset(t_s: float, boom_times: list[float]) -> tuple[float, float]:
    sx, sy = 0.0, 0.0
    for bt in boom_times:
        dt0 = t_s - bt
        if 0.0 <= dt0 <= 0.65:
            decay = math.exp(-8.5 * dt0)
            sx += 11.5 * decay * math.sin(46.0 * dt0)
            sy += 8.5 * decay * math.cos(36.0 * dt0)
    return sx, sy


def _probe_duration_sec(ffmpeg_exe: str, mp4_path: pathlib.Path) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", str(mp4_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600.0 + int(m.group(2)) * 60.0 + float(m.group(3))


def render_episode_video(
    ep_path: pathlib.Path,
    timeline_path: pathlib.Path,
    scenes_dir: pathlib.Path,
    out_dir: pathlib.Path,
    work_dir: pathlib.Path,
    date_str: str,
    slot: str,
    allow_sdxl_fallback: bool = False,
) -> dict[str, Any]:
    import numpy as np
    import torch
    import torch.nn.functional as F
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation

    from widgets_mpt import WidgetOverlayEngine, ascii_safe, load_widget_fonts, pil_to_cuda_rgba

    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    timeline = json.loads(timeline_path.read_text(encoding="utf-8-sig"))
    channels = load_channels()
    ch = channels[ep["channelId"]]
    mode = str(ep["visualMode"])
    is_ai_visual = mode in ("option-a", "option-ad")
    beats = timeline["beats"]
    ep_beats = ep["beats"]
    fonts_dir = PROJECT_ROOT / "MoneyPrinterTurbo" / "resource" / "fonts"
    font_bold = str(fonts_dir / "BeVietnamPro-Bold.ttf")

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is required for render_mpt.py; CPU fallback is disabled.")
    device = torch.device("cuda")

    def pil_to_rgb_t(img: Image.Image) -> torch.Tensor:
        arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
        return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(device)

    scene_paths: list[pathlib.Path | None] = []
    for idx in range(len(ep_beats)):
        sp = find_existing_scene(scenes_dir, idx)
        if is_ai_visual and sp is None:
            if allow_sdxl_fallback:
                generate_missing_scenes_sdxl(ep, scenes_dir)
                sp = find_existing_scene(scenes_dir, idx)
            else:
                raise RuntimeError(
                    f"Missing scene_{idx+1:02d}.(jpg|png) in {scenes_dir} for visualMode={mode}. Generate scenes via Gemini first or pass --sdxl-fallback."
                )
        scene_paths.append(sp)

    # Load optional PIL scenes for dossier_card widget or cover image
    scenes_pil = [
        ImageOps.fit(Image.open(p).convert("RGB"), (W, H), Image.Resampling.LANCZOS) if p else None
        for p in scene_paths
    ]

    # Build 10-layer 2.5D Pull-Push parallax strata when visualMode uses AI scene imagery
    strata_list: list[Any] = []
    if is_ai_visual:
        depth_dir = work_dir / "depths"
        depth_dir.mkdir(parents=True, exist_ok=True)
        need_depth = [
            i
            for i, p in enumerate(scene_paths)
            if p is not None and (
                not (depth_dir / f"depth_{i+1:02d}.npy").exists()
                or p.stat().st_mtime > (depth_dir / f"depth_{i+1:02d}.npy").stat().st_mtime
            )
        ]
        if need_depth:
            print(f"Estimating monocular depth on {device} via Depth-Anything-V2-Small...", flush=True)
            proc = AutoImageProcessor.from_pretrained("depth-anything/Depth-Anything-V2-Small-hf")
            mod = AutoModelForDepthEstimation.from_pretrained("depth-anything/Depth-Anything-V2-Small-hf").to(device).eval()
            for idx in need_depth:
                assert scenes_pil[idx] is not None
                inputs = proc(images=scenes_pil[idx], return_tensors="pt").to(device)
                with torch.inference_mode():
                    pred = mod(**inputs).predicted_depth
                    pred = F.interpolate(pred.unsqueeze(1), size=(H, W), mode="bicubic", align_corners=False).squeeze()
                d_np = pred.detach().cpu().numpy().astype(np.float32)
                lo, hi = float(np.percentile(d_np, 2.0)), float(np.percentile(d_np, 98.5))
                d_norm = np.clip((d_np - lo) / max(1e-5, hi - lo), 0.0, 1.0)
                np.save(str(depth_dir / f"depth_{idx+1:02d}.npy"), d_norm)
            del mod, proc
            torch.cuda.empty_cache()

        def pull_push_inpaint(rgb_t: torch.Tensor, mask: torch.Tensor, levels: int = 7) -> torch.Tensor:
            premul = rgb_t * mask
            pyr_c, pyr_w = [premul], [mask]
            c, w = premul, mask
            for _ in range(levels):
                c = F.avg_pool2d(c, kernel_size=2, stride=2, ceil_mode=True)
                w = F.avg_pool2d(w, kernel_size=2, stride=2, ceil_mode=True)
                pyr_c.append(c)
                pyr_w.append(w)
            cur = pyr_c[-1] / pyr_w[-1].clamp_min(1e-6)
            for lvl in range(levels - 1, -1, -1):
                th, tw = pyr_c[lvl].shape[-2:]
                up = F.interpolate(cur, size=(th, tw), mode="bilinear", align_corners=False)
                fw, fc = pyr_w[lvl], pyr_c[lvl]
                valid = fc / fw.clamp_min(1e-6)
                keep = (fw * 3.5).clamp(0.0, 1.0)
                cur = keep * valid + (1.0 - keep) * up
            return cur.clamp(0.0, 1.0)

        for idx, pil_sc in enumerate(scenes_pil):
            assert pil_sc is not None
            arr = np.load(str(depth_dir / f"depth_{idx+1:02d}.npy")).astype(np.float32)
            d_t = torch.from_numpy(arr).unsqueeze(0).unsqueeze(0).to(device)
            d_t = F.avg_pool2d(F.pad(d_t, (4, 4, 4, 4), mode="replicate"), kernel_size=9, stride=1)
            rgb_t = pil_to_rgb_t(pil_sc)
            centers = np.linspace(0.0, 1.0, 10)
            step = 1.0 / 9.0
            strata = []
            dtype_w = torch.float16 if device.type == "cuda" else torch.float32
            for k, ck in enumerate(centers):
                if k == 0:
                    alpha = torch.ones_like(d_t)
                    valid = (d_t <= ck + 0.85 * step).float()
                    inp = pull_push_inpaint(rgb_t, valid, levels=7)
                else:
                    edge0 = ck - 0.65 * step
                    alpha = ((d_t - edge0) / (0.75 * step)).clamp(0.0, 1.0)
                    alpha = F.avg_pool2d(F.pad(alpha, (2, 2, 2, 2), mode="replicate"), kernel_size=5, stride=1)
                    valid_bg = (d_t <= ck + 0.70 * step).float()
                    valid = torch.maximum(valid_bg, (alpha > 0.12).float() * (d_t <= ck + 1.15 * step).float())
                    inp = pull_push_inpaint(rgb_t, valid, levels=6)
                strata.append((inp.to(dtype_w), alpha.to(dtype_w), float(ck)))
            strata_list.append(strata)
        torch.cuda.empty_cache()

    def warp_strata(strata: list[Any], tx_px: float, ty_px: float, zoom: float, rot_rad: float) -> torch.Tensor:
        dtype_w = torch.float16 if device.type == "cuda" else torch.float32
        out = torch.zeros((1, 3, H, W), dtype=dtype_w, device=device)
        cos_r, sin_r = math.cos(rot_rad), math.sin(rot_rad)
        aspect = W / H
        for s_rgb, s_a, zk in strata:
            ps = 0.20 + 1.05 * zk
            dx_n = (tx_px * ps) / (W * 0.5)
            dy_n = (ty_px * ps) / (H * 0.5)
            sc = 1.0 / max(1.02, 1.10 + (zoom - 1.0) * (0.28 + 0.92 * zk))
            theta = torch.tensor(
                [[[sc * cos_r, -sc * sin_r / aspect, -dx_n], [sc * sin_r * aspect, sc * cos_r, -dy_n]]],
                dtype=torch.float32,
                device=device,
            )
            grid = F.affine_grid(theta, size=(1, 3, H, W), align_corners=False).to(dtype_w)
            rgba = torch.cat([s_rgb, s_a], dim=1)
            w_t = F.grid_sample(rgba, grid, mode="bilinear", padding_mode="border", align_corners=False)
            out = out * (1.0 - w_t[:, 3:4]) + w_t[:, :3] * w_t[:, 3:4]
        return out.float().clamp(0.0, 1.0)

    # Procedural GPU Atmospheric VFX
    rng = np.random.default_rng(abs(hash(ep["episodeId"])) % (2**31))
    n_motes = 54
    p_x = torch.tensor(rng.uniform(0.03, 0.97, n_motes), dtype=torch.float32, device=device)
    p_y = torch.tensor(rng.uniform(0.05, 0.98, n_motes), dtype=torch.float32, device=device)
    sp_y = torch.tensor(rng.uniform(0.018, 0.062, n_motes), dtype=torch.float32, device=device)
    sw_ph = torch.tensor(rng.uniform(0, 6.28, n_motes), dtype=torch.float32, device=device)
    p_rad = torch.tensor(rng.uniform(4.0, 25.0, n_motes), dtype=torch.float32, device=device)
    p_al = torch.tensor(rng.uniform(0.06, 0.30, n_motes), dtype=torch.float32, device=device)
    q_ys = torch.linspace(0, 1, 480, device=device).view(1, 1, 480, 1)
    q_xs = torch.linspace(0, 1, 270, device=device).view(1, 1, 1, 270)
    y_full = torch.linspace(0, 1, H, device=device).view(1, 1, H, 1)
    bot_scrim = ((y_full - 0.62) / 0.34).clamp(0.0, 1.0) ** 1.35 * 0.72
    top_scrim = ((0.14 - y_full) / 0.14).clamp(0.0, 1.0) ** 1.6 * 0.28
    scrim = (1.0 - (bot_scrim + top_scrim)).clamp(0.22, 1.0).expand(1, 3, H, W)

    cool_cat = ep["channelId"] == "cold-case-history" or ep["category"] == "corporate-collapse"
    warm_tint = torch.tensor([1.0, 0.84, 0.52], device=device).view(1, 3, 1, 1)
    cool_tint = torch.tensor([0.62, 0.90, 0.98], device=device).view(1, 3, 1, 1)

    def apply_vfx(frame: torch.Tensor, t_s: float, beat_i: int) -> torch.Tensor:
        tint = cool_tint if (cool_cat or (beat_i in (3, 5))) else warm_tint
        px = (p_x + 0.015 * torch.sin(t_s * 0.8 + sw_ph)).view(-1, 1, 1, 1)
        py = torch.fmod(p_y - t_s * sp_y + 10.0, 1.0).view(-1, 1, 1, 1)
        rad = (p_rad / 1080.0).view(-1, 1, 1, 1)
        dx = (q_xs - px) * (W / H)
        dy = q_ys - py
        twinkle = 0.65 + 0.35 * torch.sin(t_s * 2.1 + sw_ph).view(-1, 1, 1, 1)
        spots = (torch.exp(-(dx * dx + dy * dy) / (rad * rad + 1e-7) * 1.45) * p_al.view(-1, 1, 1, 1) * twinkle).sum(dim=0, keepdim=True)
        beam_pos = 0.28 + 0.42 * (0.5 + 0.5 * math.sin(t_s * 0.35))
        ray = torch.exp(-(((0.68 * q_xs + 0.32 * q_ys) - beam_pos) / 0.18) ** 2) * (1.0 - q_ys).clamp(0.0, 1.0) ** 1.5 * 0.14
        glow = F.interpolate((spots + ray).clamp(0.0, 0.55) * tint, size=(H, W), mode="bilinear", align_corners=False)
        return (frame * scrim + glow).clamp(0.0, 1.0)

    # Pre-render Caption Plates (word-by-word gold spotlight + pop_spring)
    fonts = load_widget_fonts(PROJECT_ROOT)

    def beat_of_ms(ms: int) -> int:
        sec = ms / 1000.0
        for idx, b in enumerate(beats):
            if sec < b["endSec"] - 0.03:
                return idx
        return len(beats) - 1

    pages: list[dict[str, Any]] = []
    cur: list[dict[str, Any]] = []
    cur_bi = -1
    for w in timeline["words"]:
        bi = beat_of_ms(w["startMs"])
        cur_chars = sum(len(x["text"]) for x in cur) + len(cur)
        flush = False
        if cur and bi != cur_bi:
            flush = True
        elif len(cur) >= 3:
            flush = True
        elif cur and (cur_chars + len(w["text"]) > 15 or re.search(r"[.,:;?!]$", cur[-1]["text"])):
            flush = True
        if flush:
            pages.append({"words": cur, "startMs": cur[0]["startMs"], "endMs": cur[-1]["endMs"]})
            cur = []
        cur.append(w)
        cur_bi = bi
    if cur:
        pages.append({"words": cur, "startMs": cur[0]["startMs"], "endMs": cur[-1]["endMs"]})
    for i in range(len(pages) - 1):
        if pages[i + 1]["startMs"] - pages[i]["endMs"] < 260:
            pages[i]["endMs"] = pages[i + 1]["startMs"]

    pw, ph = 1020, 210
    for page in pages:
        wlist = page["words"]
        state_tensors = []
        toks = [w["text"].upper() for w in wlist]
        for active_idx in range(len(wlist)):
            img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            widths = []
            space_w = 22
            for j, tok in enumerate(toks):
                f_use = fonts["cap_hi"] if j == active_idx else fonts["cap"]
                bb = draw.textbbox((0, 0), tok, font=f_use, stroke_width=5)
                widths.append(bb[2] - bb[0])
            tot_w = sum(widths) + space_w * max(0, len(toks) - 1)
            sc_x = min(1.0, 930.0 / max(1, tot_w))
            if sc_x < 0.98:
                f_sm = ImageFont.truetype(font_bold, max(52, int(78 * sc_x)))
                widths = [draw.textbbox((0, 0), tok, font=f_sm, stroke_width=5)[2] - draw.textbbox((0, 0), tok, font=f_sm, stroke_width=5)[0] for tok in toks]
                f_n, f_h, sp = f_sm, f_sm, 18
                tot_w = sum(widths) + sp * max(0, len(toks) - 1)
            else:
                f_n, f_h, sp = fonts["cap"], fonts["cap_hi"], space_w

            cx, cy_cap = (pw - tot_w) // 2, ph // 2
            for j, (tok, tw) in enumerate(zip(toks, widths)):
                f_use = f_h if j == active_idx else f_n
                fill = (255, 222, 89, 255) if j == active_idx else (255, 255, 255, 255)
                y_off = -4 if j == active_idx else 0
                draw.text((cx + 3, cy_cap + y_off + 5), tok, font=f_use, fill=(0, 0, 0, 150), anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0, 180))
                draw.text((cx, cy_cap + y_off), tok, font=f_use, fill=fill, anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0, 255))
                cx += tw + sp
            state_tensors.append(pil_to_cuda_rgba(img, device))
        page["plates"] = state_tensors

    def composite_caption(frame: torch.Tensor, t_ms: int) -> torch.Tensor:
        active_page = next((pg for pg in pages if pg["startMs"] <= t_ms <= pg["endMs"]), None)
        if active_page is None:
            return frame
        wlist = active_page["words"]
        active_idx = len(wlist) - 1
        for j, w in enumerate(wlist):
            if t_ms <= w["endMs"] or j == len(wlist) - 1:
                active_idx = j
                break
        plate = active_page["plates"][active_idx]
        age_s = max(0.0, (t_ms - active_page["startMs"]) / 1000.0)
        if age_s < 0.16:
            pr = age_s / 0.16
            sc = max(0.84, min(1.08, 1.0 - math.exp(-7.0 * pr) * math.cos(2.3 * math.pi * pr) * 0.18))
        else:
            sc = 1.0
        if abs(sc - 1.0) > 0.003:
            th = torch.tensor([[[1.0 / sc, 0.0, 0.0], [0.0, 1.0 / sc, 0.0]]], dtype=torch.float32, device=device)
            gr = F.affine_grid(th, size=(1, 4, ph, pw), align_corners=False)
            plate = F.grid_sample(plate, gr, mode="bilinear", padding_mode="zeros", align_corners=False)
        y0 = int(H * 0.745) - ph // 2
        x0 = (W - pw) // 2
        roi = frame[:, :, y0 : y0 + ph, x0 : x0 + pw]
        a = plate[:, 3:4]
        out = frame.clone()
        out[:, :, y0 : y0 + ph, x0 : x0 + pw] = roi * (1.0 - a) + plate[:, :3] * a
        return out

    cat_label = str(ep.get("category", "")).replace("-", " ").upper()
    header_label = f"{ch['displayName']}  |  {cat_label}"
    gfx = None
    if mode in ("option-d", "option-ad"):
        gfx = WidgetOverlayEngine(
            device=device,
            fonts=fonts,
            header_label=header_label,
            beats=ep_beats,
            scenes_pil=scenes_pil,
            total_sec=float(timeline["durationSec"]),
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{ep['channelId']}-{ep['episodeId']}"
    out_mp4 = out_dir / f"{stem}.mp4"
    cover_png = out_dir / f"{stem}-cover.png"
    props_json = out_dir / f"{stem}.props.json"
    publish_json = out_dir / f"{stem}.publish.json"

    # Build clean 1080x1920 cover thumbnail
    if scenes_pil and scenes_pil[0] is not None:
        cov = scenes_pil[0].copy().convert("RGBA")
    else:
        cov = Image.new("RGBA", (W, H), (13, 17, 24, 255))
        cd = ImageDraw.Draw(cov)
        for x in range(0, W, 72):
            cd.line([(x, 0), (x, H)], fill=(24, 32, 46, 255), width=2)
        for y in range(0, H, 72):
            cd.line([(0, y), (W, y)], fill=(24, 32, 46, 255), width=2)
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    gd.rectangle((0, 0, W, 620), fill=(8, 12, 20, 170))
    gd.rectangle((0, H - 560, W, H), fill=(8, 12, 20, 195))
    cov = Image.alpha_composite(cov, grad)
    cd = ImageDraw.Draw(cov)
    cd.rounded_rectangle((90, 170, W - 90, 248), radius=36, fill=(16, 22, 34, 235), outline=(245, 196, 81, 210), width=4)
    cd.text((W // 2, 209), ascii_safe(ch["displayName"]).upper(), font=ImageFont.truetype(font_bold, 38), fill=(245, 196, 81, 255), anchor="mm")
    hl_lines = textwrap.wrap(ascii_safe(ep["seo"]["coverHeadline"]).upper(), width=16)[:3]
    f_cov = ImageFont.truetype(font_bold, 92)
    y_start = 340
    for idx_l, line in enumerate(hl_lines):
        fill_c = (255, 222, 89, 255) if idx_l == len(hl_lines) - 1 else (255, 255, 255, 255)
        cd.text((W // 2 + 4, y_start + idx_l * 108 + 5), line, font=f_cov, fill=(0, 0, 0, 190), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, 220))
        cd.text((W // 2, y_start + idx_l * 108), line, font=f_cov, fill=fill_c, anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, 255))
    cov.convert("RGB").save(str(cover_png), quality=95)

    boom_times = [float(s["timeSec"]) for s in timeline.get("sfxCues", []) if "boom" in str(s.get("file", "")).lower()]
    total_frames = int(timeline["totalFrames"])
    ffmpeg_exe = find_ffmpeg()

    cmd = [
        ffmpeg_exe,
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(timeline["masterAudioWav"]),
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    t0 = time.time()
    xfade_s = 0.26

    def find_beat(t_s: float) -> int:
        for i, b in enumerate(beats):
            if t_s < b["endSec"] or i == len(beats) - 1:
                return i
        return 0

    try:
        with torch.inference_mode():
            for f_idx in range(total_frames):
                t_s = f_idx / FPS
                t_ms = int(round(t_s * 1000))
                bi = find_beat(t_s)
                b = beats[bi]
                dt = max(0.0, t_s - b["startSec"])
                dur = max(0.2, b["durationSec"])
                p = min(1.0, dt / dur)

                if mode in ("option-a", "option-ad"):
                    sx, sy = _boom_shake_offset(t_s, boom_times)
                    tx, ty, zm, rot = _motion_trajectory(b["motionPreset"], p)
                    frame = warp_strata(strata_list[bi], tx + sx, ty + sy, zm, rot)
                    if bi < len(beats) - 1 and (b["endSec"] - t_s) < xfade_s:
                        mix = 1.0 - max(0.0, b["endSec"] - t_s) / xfade_s
                        nb = beats[bi + 1]
                        ndt = max(0.0, t_s - nb["startSec"])
                        np_p = max(0.0, ndt / max(0.2, nb["durationSec"]))
                        tx2, ty2, zm2, rot2 = _motion_trajectory(nb["motionPreset"], np_p)
                        frame2 = warp_strata(strata_list[bi + 1], tx2 + sx, ty2 + sy, zm2, rot2)
                        frame = frame * (1.0 - mix) + frame2 * mix
                    frame = apply_vfx(frame, t_s, bi)
                else:
                    assert gfx is not None
                    frame = gfx.render_background_option_d(dt)

                if mode == "option-d":
                    assert gfx is not None
                    frame = gfx.overlay(frame, bi, dt, dur, t_s, hud_mode=False)
                elif mode == "option-ad":
                    assert gfx is not None
                    frame = gfx.overlay(frame, bi, dt, dur, t_s, hud_mode=True)

                frame = composite_caption(frame, t_ms)
                rgb_u8 = (frame.squeeze(0).permute(1, 2, 0).clamp(0.0, 1.0) * 255.0).byte().cpu().numpy()
                proc.stdin.write(rgb_u8.tobytes())

                if (f_idx + 1) % 300 == 0:
                    print(f"  [{stem}/{mode}] rendered {f_idx+1}/{total_frames} frames ({time.time()-t0:.1f}s)", flush=True)

        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc} rendering {out_mp4}")
    finally:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
        del strata_list
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    probed_sec = _probe_duration_sec(ffmpeg_exe, out_mp4)
    rules = load_rules()
    hard_max = float(rules.get("duration", {}).get("hardMaxSec", 80.0))
    if probed_sec > hard_max:
        raise RuntimeError(f"Rendered MP4 duration {probed_sec:.2f}s exceeds hard max {hard_max:.0f}s!")

    props_data = {
        "episodeId": ep["episodeId"],
        "channelId": ep["channelId"],
        "category": ep["category"],
        "language": ep["language"],
        "visualMode": mode,
        "isAiVisual": is_ai_visual,
        "durationSec": round(probed_sec or float(timeline["durationSec"]), 3),
        "bgmTrack": timeline.get("bgmTrack"),
        "voiceUsed": timeline.get("voiceUsed"),
        "sfxCues": timeline.get("sfxCues", []),
        "timelineBeats": beats,
        "episodePath": str(ep_path.resolve()),
        "workDir": str(work_dir.resolve()),
    }
    props_json.write_text(json.dumps(props_data, indent=2, ensure_ascii=False), encoding="utf-8")

    seo = ep["seo"]
    publish_data = {
        "channelId": ep["channelId"],
        "track": ch["track"],
        "category": ep["category"],
        "language": ep["language"],
        "date": date_str,
        "slot": slot,
        "episodeId": ep["episodeId"],
        "episodePath": str(ep_path.resolve()),
        "workDir": str(work_dir.resolve()),
        "visualMode": mode,
        "isAiVisual": is_ai_visual,
        "durationSec": props_data["durationSec"],
        "mp4Path": str(out_mp4.resolve()),
        "coverPath": str(cover_png.resolve()),
        "propsPath": str(props_json.resolve()),
        "platforms": {
            "youtube": {
                "title": seo["youtube"]["title"],
                "description": seo["youtube"]["description"],
                "hashtags": seo["youtube"]["hashtags"],
                "categoryId": str(ch.get("youtubeCategoryId", "27")),
                "containsSyntheticMedia": bool(is_ai_visual),
            },
            "instagram": {
                "caption": seo["instagram"].get("caption") or seo["instagram"].get("description", ""),
                "hashtags": seo["instagram"]["hashtags"],
            },
            "facebook": {
                "title": seo["facebook"].get("title", seo["youtube"]["title"]),
                "description": seo["facebook"].get("description") or seo["facebook"].get("caption", ""),
                "hashtags": seo["facebook"]["hashtags"],
            },
        },
    }
    publish_json.write_text(json.dumps(publish_data, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"FINISHED {out_mp4.name} ({props_data['durationSec']:.2f}s, mode={mode}) in {time.time()-t0:.1f}s", flush=True)
    return {
        "mp4Path": str(out_mp4),
        "coverPath": str(cover_png),
        "propsPath": str(props_json),
        "publishPath": str(publish_json),
        "durationSec": props_data["durationSec"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 9:16 2.5D/Motion-Graphic video for MPT 3-channel automation")
    parser.add_argument("--episode", required=True, help="Path to episode JSON manifest")
    parser.add_argument("--audio-timeline", default="", help="Path to audio_timeline.json (defaults to <work-dir>/audio/audio_timeline.json)")
    parser.add_argument("--scenes-dir", default="", help="Path to directory holding scene_01..NN.jpg")
    parser.add_argument("--work-dir", default="", help="Episode scratch work dir for audio/scenes/depths")
    parser.add_argument("--out-dir", default="", help="Target output directory (defaults to out/mpt-daily/<date>/<slot>)")
    parser.add_argument("--date", default="", help="YYYY-MM-DD (defaults to IST today)")
    parser.add_argument("--slot", default="", choices=["", "morning", "evening"], help="Slot folder name")
    parser.add_argument("--sdxl-fallback", action="store_true", help="Generate any missing scene_XX.jpg via local SDXL fallback")
    parser.add_argument("--skip-review-gate", action="store_true", help="Bypass .script-review.json hash lock (for offline tests only)")
    parser.add_argument("--force-gpu", action="store_true", help="Ignore Webinar Bot preflight contention check")
    parser.add_argument("--dry-run", action="store_true", help="Validate episode, script review lock, and input assets without rendering")
    args = parser.parse_args()

    ep_path = pathlib.Path(args.episode).resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    rules = load_rules()
    val_errs = validate_episode_data(ep, rules)
    if val_errs:
        for e in val_errs:
            print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)

    if not args.skip_review_gate:
        ok, msg, _ = verify_script_review_artifact(ep_path, rules)
        if not ok:
            print(f"ERROR: Script review gate blocked render: {msg}", file=sys.stderr)
            raise SystemExit(2)

    now_ist = datetime.now(IST)
    date_str = args.date or now_ist.strftime("%Y-%m-%d")
    slot = args.slot or ("morning" if str(ep["episodeId"]).startswith("am-") or now_ist.hour < 13 else "evening")
    out_dir = pathlib.Path(args.out_dir) if args.out_dir else (PROJECT_ROOT / "out" / "mpt-daily" / date_str / slot)
    work_dir = pathlib.Path(args.work_dir) if args.work_dir else (out_dir / "work" / ep["episodeId"])
    timeline_path = pathlib.Path(args.audio_timeline) if args.audio_timeline else (work_dir / "audio" / "audio_timeline.json")
    scenes_dir = pathlib.Path(args.scenes_dir) if args.scenes_dir else (work_dir / "scenes")

    if args.dry_run:
        mode = str(ep["visualMode"])
        is_ai = mode in ("option-a", "option-ad")
        missing_scenes = (
            [f"scene_{i+1:02d}.jpg" for i in range(len(ep["beats"])) if find_existing_scene(scenes_dir, i) is None]
            if is_ai
            else []
        )
        print(
            json.dumps(
                {
                    "status": "dry_run_valid",
                    "episodeId": ep["episodeId"],
                    "channelId": ep["channelId"],
                    "visualMode": mode,
                    "audioTimelineExists": timeline_path.exists(),
                    "scenesDir": str(scenes_dir),
                    "missingScenes": missing_scenes,
                    "outDir": str(out_dir),
                },
                indent=2,
            )
        )
        return

    if not timeline_path.exists():
        print(f"ERROR: audio_timeline.json missing at {timeline_path}. Run audio_gen_mpt.py first.", file=sys.stderr)
        raise SystemExit(3)

    if ep["visualMode"] in ("option-a", "option-ad") and not args.force_gpu:
        pf = check_webinar_and_gpu_preflight(min_free_vram_mb=2400)
        if not pf["ok"]:
            print("ERROR: Render deferred by Webinar/GPU contention guard: " + "; ".join(pf["reasons"]), file=sys.stderr)
            raise SystemExit(4)

    if ep["visualMode"] in ("option-a", "option-ad") and not args.skip_review_gate:
        if args.sdxl_fallback and any(find_existing_scene(scenes_dir, i) is None for i in range(len(ep["beats"]))):
            generate_missing_scenes_sdxl(ep, scenes_dir, overwrite=False)
        ok_sc, msg_sc, _ = verify_scene_review_artifact(ep_path, scenes_dir, rules)
        if not ok_sc:
            print(f"ERROR: Pre-render scene review gate blocked render: {msg_sc}", file=sys.stderr)
            raise SystemExit(5)

    _ensure_gpu_venv_python()
    res = render_episode_video(
        ep_path=ep_path,
        timeline_path=timeline_path,
        scenes_dir=scenes_dir,
        out_dir=out_dir,
        work_dir=work_dir,
        date_str=date_str,
        slot=slot,
        allow_sdxl_fallback=args.sdxl_fallback,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
