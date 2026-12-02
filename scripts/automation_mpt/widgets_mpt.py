#!/usr/bin/env python3
"""10 Parameterized 2x-SSAA GPU Motion-Graphic Widget Renderers for Option D & Option A+D."""

from __future__ import annotations

import math
import pathlib
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1920

COLOR_MAP = {
    "green": (34, 197, 94, 255),
    "red": (239, 68, 68, 255),
    "gold": (245, 196, 81, 255),
    "blue": (56, 189, 248, 255),
    "white": (242, 244, 248, 255),
    "muted": (148, 163, 184, 255),
}


def ease_out_back(x: float, overshoot: float = 1.35) -> float:
    x = max(0.0, min(1.0, x))
    c3 = overshoot + 1.0
    t = x - 1.0
    return 1.0 + c3 * (t ** 3) + overshoot * (t ** 2)


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def resolve_color(name: str | None, default=(245, 196, 81, 255)) -> tuple[int, int, int, int]:
    if not name:
        return default
    return COLOR_MAP.get(str(name).lower().strip(), default)


def pil_to_cuda_rgba(img: Image.Image, device: torch.device) -> torch.Tensor:
    arr = np.asarray(img.convert("RGBA"), dtype=np.float32) / 255.0
    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(device)


def make_ssaa(w_final: int, h_final: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (w_final * 2, h_final * 2), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def finish_ssaa(img: Image.Image, w_final: int, h_final: int, device: torch.device) -> torch.Tensor:
    down = img.resize((w_final, h_final), Image.Resampling.LANCZOS)
    return pil_to_cuda_rgba(down, device)


def load_widget_fonts(project_root: pathlib.Path) -> dict[str, Any]:
    fonts_dir = project_root / "MoneyPrinterTurbo" / "resource" / "fonts"
    f_bold = str(fonts_dir / "BeVietnamPro-Bold.ttf")
    f_med = str(fonts_dir / "BeVietnamPro-Medium.ttf")
    f_serif = str(fonts_dir / "Charm-Bold.ttf")
    return {
        "cap": ImageFont.truetype(f_bold, 78),
        "cap_hi": ImageFont.truetype(f_bold, 82),
        "h1_2x": ImageFont.truetype(f_bold, 106),
        "h2_2x": ImageFont.truetype(f_bold, 66),
        "bold_2x": ImageFont.truetype(f_bold, 54),
        "body_2x": ImageFont.truetype(f_med, 48),
        "small_2x": ImageFont.truetype(f_bold, 38),
        "tiny_2x": ImageFont.truetype(f_med, 32),
        "quote_2x": ImageFont.truetype(f_serif, 68),
    }


def ascii_safe(text: str) -> str:
    return (
        str(text)
        .replace("•", "|")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .replace("—", "-")
        .replace("₹", "Rs.")
    )


class WidgetOverlayEngine:
    def __init__(
        self,
        device: torch.device,
        fonts: dict[str, Any],
        header_label: str,
        beats: list[dict[str, Any]],
        scenes_pil: list[Image.Image] | None,
        total_sec: float,
    ) -> None:
        self.device = device
        self.f = fonts
        self.total_sec = total_sec
        self.scenes_pil = scenes_pil or []
        self._build_grid_bg()
        clean_hdr = ascii_safe(header_label).upper()
        if len(clean_hdr) > 48:
            clean_hdr = clean_hdr[:48].rsplit(" ", 1)[0]
        self._build_top_pill(clean_hdr)
        self.compiled = [self._compile_widget(i, b.get("widget")) for i, b in enumerate(beats)]

    def _build_grid_bg(self) -> None:
        img = Image.new("RGB", (W, H), (13, 17, 24))
        draw = ImageDraw.Draw(img)
        step = 72
        for x in range(0, W, step):
            col = (26, 34, 48) if (x // step) % 4 == 0 else (18, 24, 34)
            draw.line([(x, 0), (x, H)], fill=col, width=2 if (x // step) % 4 == 0 else 1)
        for y in range(0, H, step):
            col = (26, 34, 48) if (y // step) % 4 == 0 else (18, 24, 34)
            draw.line([(0, y), (W, y)], fill=col, width=2 if (y // step) % 4 == 0 else 1)
        rng = np.random.default_rng(2026)
        arr = np.clip(np.asarray(img, dtype=np.float32) + rng.normal(0.0, 2.6, (H, W, 1)), 0, 255).astype(np.uint8)
        self.grid_rgb = torch.from_numpy(arr.astype(np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0).to(self.device)

    def _build_top_pill(self, label: str) -> None:
        pw, ph = 920, 92
        c, d = make_ssaa(pw, ph)
        d.rounded_rectangle((16, 12, pw * 2 - 16, ph * 2 - 12), radius=44, fill=(14, 19, 28, 225), outline=(245, 196, 81, 145), width=3)
        d.ellipse((58, 66, 90, 98), fill=(245, 196, 81, 255))
        d.text((120, 82), label, font=self.f["tiny_2x"], fill=(242, 239, 232, 240), anchor="lm")
        self.top_pill = finish_ssaa(c, pw, ph, self.device)

    def _compile_widget(self, beat_idx: int, spec: dict[str, Any] | None) -> dict[str, Any] | None:
        if not spec:
            return None
        kind = str(spec.get("kind", "")).strip()
        f = self.f
        dev = self.device

        if kind == "stat_bars":
            bw, bh = 920, 560
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(18, 24, 35, 235), outline=(255, 255, 255, 50), width=4)
            d.text((88, 95), ascii_safe(spec.get("title", "KEY METRICS"))[:42], font=f["small_2x"], fill=(160, 174, 192, 255), anchor="lm")
            d.line([(88, 150), (bw * 2 - 88, 150)], fill=(255, 255, 255, 35), width=3)
            rows = (spec.get("rows") or [])[:4]
            ys = [285, 455, 625, 795]
            for r, ry in zip(rows, ys):
                d.text((88, ry), ascii_safe(r.get("label", ""))[:22], font=f["small_2x"], fill=(235, 240, 248, 255), anchor="lm")
            if spec.get("footer"):
                d.text((88, 965), ascii_safe(spec["footer"])[:26], font=f["small_2x"], fill=(245, 196, 81, 255), anchor="lm")
            base = finish_ssaa(c, bw, bh, dev)

            c, d = make_ssaa(bw, bh)
            for r, ry in zip(rows, ys):
                ratio = max(0.08, min(1.0, float(r.get("ratio", 0.6))))
                col = resolve_color(r.get("color"), (34, 197, 94, 245))
                x1 = int(720 + 920 * ratio)
                d.rounded_rectangle((720, ry - 26, x1, ry + 28), radius=20, fill=col)
                if r.get("valueLabel"):
                    d.text((x1 + 20 if x1 < 1460 else x1 - 24, ry), ascii_safe(r["valueLabel"])[:10], font=f["small_2x"], fill=(255, 255, 255, 255), anchor="lm" if x1 < 1460 else "rm")
            if spec.get("footerBadge"):
                d.rounded_rectangle((1060, 910, 1720, 1020), radius=30, fill=(38, 16, 20, 240), outline=(239, 68, 68, 255), width=6)
                d.text((1390, 965), ascii_safe(spec["footerBadge"])[:18], font=f["bold_2x"], fill=(239, 68, 68, 255), anchor="mm")
            anim = finish_ssaa(c, bw, bh, dev)
            return {"kind": kind, "base": base, "anim": anim, "w": bw, "h": bh}

        if kind == "dossier_card":
            bw, bh = 920, 660
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(22, 26, 36, 232), outline=(245, 196, 81, 90), width=4)
            sc_idx = int(spec.get("sceneIndex", beat_idx))
            if self.scenes_pil and 0 <= sc_idx < len(self.scenes_pil) and self.scenes_pil[sc_idx] is not None:
                crop = ImageOps.fit(self.scenes_pil[sc_idx], (620, 960), Image.Resampling.LANCZOS)
                mask = Image.new("L", (620, 960), 0)
                ImageDraw.Draw(mask).rounded_rectangle((0, 0, 620, 960), radius=36, fill=255)
                c.paste(crop, (90, 180), mask)
            else:
                d.rounded_rectangle((90, 180, 710, 1140), radius=36, fill=(28, 36, 52, 240))
                d.ellipse((240, 420, 560, 740), fill=(245, 196, 81, 24), outline=(245, 196, 81, 140), width=5)
                subj = ascii_safe(spec.get("subjectName", "DOSSIER")).strip()
                init = "".join(w[0] for w in subj.split()[:2]).upper() or "ID"
                d.text((400, 580), init, font=f["h1_2x"], fill=(245, 196, 81, 255), anchor="mm")
                d.text((400, 860), "ARCHIVE RECORD", font=f["tiny_2x"], fill=(160, 174, 192, 230), anchor="mm")
            d.rounded_rectangle((90, 180, 710, 1140), radius=36, outline=(245, 196, 81, 160), width=6)
            d.text((800, 260), ascii_safe(spec.get("subjectName", "SUBJECT"))[:22], font=f["bold_2x"], fill=(255, 255, 255, 255), anchor="lm")
            d.text((800, 355), ascii_safe(spec.get("subtitle", ""))[:26], font=f["body_2x"], fill=(180, 190, 208, 255), anchor="lm")
            d.line([(800, 440), (1720, 440)], fill=(255, 255, 255, 45), width=3)
            d.text((800, 560), ascii_safe(spec.get("kicker", "KEY DETAIL"))[:22], font=f["small_2x"], fill=(200, 210, 224, 255), anchor="lm")
            d.text((800, 645), ascii_safe(spec.get("highlight", ""))[:24], font=f["bold_2x"], fill=(245, 196, 81, 255), anchor="lm")
            base = finish_ssaa(c, bw, bh, dev)

            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((790, 790, 1460, 930), radius=28, fill=(220, 38, 38, 38), outline=(239, 68, 68, 255), width=8)
            d.text((1125, 860), ascii_safe(spec.get("stamp", "CASE FILE"))[:18], font=f["bold_2x"], fill=(239, 68, 68, 255), anchor="mm")
            d.line([(1065, 938), (1065, 1020), (755, 1020)], fill=(245, 196, 81, 255), width=10, joint="curve")
            d.polygon([(725, 1020), (775, 990), (775, 1050)], fill=(245, 196, 81, 255))
            anim = finish_ssaa(c, bw, bh, dev)
            return {"kind": kind, "base": base, "anim": anim, "w": bw, "h": bh}

        if kind == "step_grid_2x2":
            bw, bh = 940, 620
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(18, 24, 35, 228), outline=(255, 255, 255, 45), width=4)
            d.text((bw, 105), ascii_safe(spec.get("title", "CHAIN REACTION"))[:30], font=f["bold_2x"], fill=(245, 196, 81, 255), anchor="mm")
            base = finish_ssaa(c, bw, bh, dev)

            coords = [(90, 210, 880, 650), (1000, 210, 1790, 650), (90, 720, 880, 1160), (1000, 720, 1790, 1160)]
            cw_1x, ch_1x = 408, 232
            pad_2x = 13
            dominoes = []
            for card, (x0, y0, x1, y1) in zip((spec.get("cards") or [])[:4], coords):
                cc, dd = make_ssaa(cw_1x, ch_1x)
                acc = resolve_color(card.get("color"), (239, 68, 68, 255))
                dd.rounded_rectangle((pad_2x, pad_2x, cw_1x * 2 - pad_2x, ch_1x * 2 - pad_2x), radius=36, fill=(28, 36, 52, 242), outline=acc, width=7)
                dd.text((cw_1x, ch_1x - 42), ascii_safe(card.get("title", ""))[:18], font=f["bold_2x"], fill=(255, 255, 255, 255), anchor="mm")
                dd.rounded_rectangle((cw_1x - 195, ch_1x + 28, cw_1x + 195, ch_1x + 108), radius=32, fill=acc)
                dd.text((cw_1x, ch_1x + 68), ascii_safe(card.get("badge", "STEP"))[:16], font=f["tiny_2x"], fill=(15, 20, 28, 255), anchor="mm")
                dx_1x = ((x0 + x1) * 0.5 - bw) * 0.5
                dy_1x = ((y0 + y1) * 0.5 - bh) * 0.5
                dominoes.append((finish_ssaa(cc, cw_1x, ch_1x, dev), dx_1x, dy_1x))
            return {"kind": kind, "base": base, "dominoes": dominoes, "w": bw, "h": bh}

        if kind == "quote_highlighter":
            bw, bh = 920, 520
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=46, fill=(245, 239, 224, 245), outline=(212, 175, 55, 220), width=6)
            d.text((100, 140), ascii_safe(spec.get("attribution", "PRIMARY RECORD"))[:32], font=f["small_2x"], fill=(140, 42, 42, 255), anchor="lm")
            lines = [ascii_safe(x)[:30] for x in (spec.get("lines") or [])[:4]]
            line_ys = [320, 460, 660, 825]
            for li, (ln, ly) in enumerate(zip(lines, line_ys)):
                is_last = li == len(lines) - 1
                d.text(
                    (100, ly),
                    ln,
                    font=f["h2_2x"] if is_last else f["quote_2x"],
                    fill=(175, 25, 25, 255) if is_last else (30, 34, 42, 255),
                    anchor="lm",
                )
            base = finish_ssaa(c, bw, bh, dev)
            c, d = make_ssaa(bw, bh)
            hi_y = line_ys[max(0, len(lines) - 1)]
            d.rounded_rectangle((88, hi_y - 60, 1640, hi_y + 65), radius=24, fill=(250, 204, 21, 130))
            hi = finish_ssaa(c, bw, bh, dev)
            return {"kind": kind, "base": base, "hi": hi, "w": bw, "h": bh}

        if kind == "running_receipt":
            bw, bh = 920, 620
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(17, 23, 34, 236), outline=(245, 196, 81, 120), width=4)
            d.text((88, 100), ascii_safe(spec.get("header", "COST BREAKDOWN"))[:32], font=f["small_2x"], fill=(245, 196, 81, 255), anchor="lm")
            d.line([(88, 165), (bw * 2 - 88, 165)], fill=(255, 255, 255, 45), width=3)
            base = finish_ssaa(c, bw, bh, dev)
            line_plates = []
            ys = [290, 440, 590, 740]
            tot_lbl = ascii_safe(spec.get("totalLabel", "TOTAL:"))[:16]
            for it, y in zip((spec.get("items") or [])[:4], ys):
                cc, dd = make_ssaa(bw, bh)
                dd.text((100, y), ascii_safe(it.get("label", ""))[:24], font=f["bold_2x"], fill=(235, 240, 248, 255), anchor="lm")
                dd.text((bw * 2 - 110, y), ascii_safe(it.get("price", ""))[:10], font=f["bold_2x"], fill=resolve_color(it.get("color"), (248, 113, 113, 255)), anchor="rm")
                dd.rounded_rectangle((88, 920, bw * 2 - 88, 1120), radius=34, fill=(32, 18, 24, 245), outline=(239, 68, 68, 220), width=5)
                dd.text((150, 1020), tot_lbl, font=f["bold_2x"], fill=(220, 225, 235, 255), anchor="lm")
                dd.text((bw * 2 - 150, 1020), ascii_safe(it.get("runningTotal", ""))[:12], font=f["h2_2x"], fill=(239, 68, 68, 255), anchor="rm")
                line_plates.append(finish_ssaa(cc, bw, bh, dev))
            return {"kind": kind, "base": base, "lines": line_plates, "w": bw, "h": bh}

        if kind == "multiplier_columns":
            bw, bh = 920, 620
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(16, 22, 32, 236), outline=(255, 255, 255, 55), width=4)
            d.text((bw, 100), ascii_safe(spec.get("title", "HIDDEN MULTIPLIER"))[:28], font=f["bold_2x"], fill=(255, 255, 255, 255), anchor="mm")
            d.line([(200, 980), (1640, 980)], fill=(255, 255, 255, 90), width=5)
            left, right = spec.get("left", {}), spec.get("right", {})
            l_col = resolve_color(left.get("color"), (56, 189, 248, 255))
            r_col = resolve_color(right.get("color"), (239, 68, 68, 255))
            d.text((540, 1070), ascii_safe(left.get("label", "BASELINE"))[:24], font=f["small_2x"], fill=(148, 163, 184, 255), anchor="mm")
            d.text((1300, 1070), ascii_safe(right.get("label", "ACTUAL"))[:24], font=f["small_2x"], fill=r_col, anchor="mm")
            base = finish_ssaa(c, bw, bh, dev)

            c, d = make_ssaa(bw, bh)
            l_ratio = max(0.15, min(1.0, float(left.get("ratio", 0.22))))
            r_ratio = max(0.25, min(1.0, float(right.get("ratio", 0.95))))
            ly_top = int(976 - 730 * l_ratio)
            ry_top = int(976 - 730 * r_ratio)
            d.rounded_rectangle((360, ly_top, 720, 976), radius=22, fill=l_col)
            d.text((540, max(180, ly_top - 65)), ascii_safe(left.get("valueLabel", ""))[:14], font=f["h2_2x"], fill=l_col, anchor="mm")
            d.rounded_rectangle((1120, ry_top, 1480, 976), radius=22, fill=r_col)
            d.text((1300, max(165, ry_top - 65)), ascii_safe(right.get("valueLabel", ""))[:14], font=f["h2_2x"], fill=r_col, anchor="mm")
            bars = finish_ssaa(c, bw, bh, dev)

            c, d = make_ssaa(bw, bh)
            if spec.get("stampText"):
                d.rounded_rectangle((620, 390, 1220, 560), radius=28, fill=(20, 10, 14, 225), outline=(245, 196, 81, 255), width=8)
                d.text((920, 475), ascii_safe(spec["stampText"])[:16], font=f["h2_2x"], fill=(245, 196, 81, 255), anchor="mm")
            stamp = finish_ssaa(c, bw, bh, dev)
            return {"kind": kind, "base": base, "bars": bars, "stamp": stamp, "w": bw, "h": bh}

        if kind == "radial_protocol":
            bw, bh = 920, 560
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(14, 26, 28, 236), outline=(34, 197, 94, 140), width=5)
            cx, cy, rad = 410, 560, 230
            d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(45, 70, 64, 220), width=36)
            d.text((cx, cy - 25), ascii_safe(spec.get("valueText", "30"))[:5], font=f["h1_2x"], fill=(255, 255, 255, 255), anchor="mm")
            d.text((cx, cy + 75), ascii_safe(spec.get("unitText", "DAYS"))[:8], font=f["small_2x"], fill=(74, 222, 128, 255), anchor="mm")
            d.text((760, 310), ascii_safe(spec.get("title", "THE RULE"))[:22], font=f["bold_2x"], fill=(74, 222, 128, 255), anchor="lm")
            ys = [465, 605, 745]
            for item, ry in zip((spec.get("rules") or [])[:3], ys):
                ic = str(item.get("icon", "check")).lower()
                if ic == "x":
                    d.line([(768, ry - 18), (808, ry + 18)], fill=(248, 113, 113, 255), width=8)
                    d.line([(808, ry - 18), (768, ry + 18)], fill=(248, 113, 113, 255), width=8)
                    col = (248, 113, 113, 255)
                elif ic == "warn":
                    d.polygon([(788, ry - 20), (812, ry + 18), (764, ry + 18)], fill=(245, 196, 81, 255))
                    col = (245, 196, 81, 255)
                else:
                    d.line([(766, ry), (784, ry + 18), (814, ry - 20)], fill=(74, 222, 128, 255), width=8, joint="curve")
                    col = (235, 248, 240, 255)
                d.text((840, ry), ascii_safe(item.get("text", ""))[:24], font=f["body_2x"], fill=col, anchor="lm")
            return {"kind": kind, "base": finish_ssaa(c, bw, bh, dev), "w": bw, "h": bh}

        if kind == "split_versus":
            bw, bh = 920, 560
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(18, 22, 34, 236), outline=(255, 255, 255, 50), width=4)
            d.text((bw, 95), ascii_safe(spec.get("title", "MYTH VS REALITY"))[:28], font=f["bold_2x"], fill=(245, 196, 81, 255), anchor="mm")
            d.line([(bw, 190), (bw, bh * 2 - 80)], fill=(255, 255, 255, 45), width=4)
            l_title = spec.get("leftTitle") or spec.get("leftHeader") or "APPEARANCE"
            r_title = spec.get("rightTitle") or spec.get("rightHeader") or "REALITY"
            l_pts = spec.get("leftPoints") or ([spec["leftSub"]] if spec.get("leftSub") else [])
            r_pts = spec.get("rightPoints") or ([spec["rightSub"]] if spec.get("rightSub") else [])
            d.text((480, 250), ascii_safe(l_title)[:18], font=f["bold_2x"], fill=(248, 113, 113, 255), anchor="mm")
            d.text((1360, 250), ascii_safe(r_title)[:18], font=f["bold_2x"], fill=(74, 222, 128, 255), anchor="mm")
            for idx, pt in enumerate(l_pts[:3]):
                d.text((480, 460 + idx * 165), ascii_safe(pt)[:22], font=f["body_2x"], fill=(225, 230, 240, 255), anchor="mm")
            for idx, pt in enumerate(r_pts[:3]):
                d.text((1360, 460 + idx * 165), ascii_safe(pt)[:22], font=f["body_2x"], fill=(235, 248, 240, 255), anchor="mm")
            return {"kind": kind, "base": finish_ssaa(c, bw, bh, dev), "w": bw, "h": bh}

        if kind == "timeline_ribbon":
            bw, bh = 920, 580
            c, d = make_ssaa(bw, bh)
            d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(16, 22, 34, 236), outline=(56, 189, 248, 120), width=4)
            d.text((88, 95), ascii_safe(spec.get("title", "SEQUENCE OF EVENTS"))[:30], font=f["small_2x"], fill=(56, 189, 248, 255), anchor="lm")
            d.line([(240, 240), (240, 990)], fill=(56, 189, 248, 100), width=8)
            base = finish_ssaa(c, bw, bh, dev)
            nodes = []
            ys = [280, 510, 740, 970]
            for ev, ny in zip((spec.get("events") or [])[:4], ys):
                cc, dd = make_ssaa(bw, bh)
                col = resolve_color(ev.get("color"), (245, 196, 81, 255))
                dd.ellipse((212, ny - 28, 268, ny + 28), fill=col, outline=(15, 20, 28, 255), width=6)
                dd.text((340, ny - 26), ascii_safe(ev.get("step", ""))[:18], font=f["small_2x"], fill=col, anchor="lm")
                dd.text((340, ny + 32), ascii_safe(ev.get("label", ""))[:32], font=f["bold_2x"], fill=(255, 255, 255, 255), anchor="lm")
                nodes.append(finish_ssaa(cc, bw, bh, dev))
            return {"kind": kind, "base": base, "nodes": nodes, "w": bw, "h": bh}

        # Default & question_cta
        bw, bh = 920, 520
        c, d = make_ssaa(bw, bh)
        d.rounded_rectangle((16, 16, bw * 2 - 16, bh * 2 - 16), radius=52, fill=(18, 20, 30, 238), outline=(245, 196, 81, 200), width=6)
        d.rounded_rectangle((bw - 380, 120, bw + 380, 230), radius=42, fill=(245, 196, 81, 255))
        d.text((bw, 175), ascii_safe(spec.get("pill", "ASK YOURSELF"))[:22], font=f["small_2x"], fill=(15, 18, 25, 255), anchor="mm")
        d.text((bw, 480), ascii_safe(spec.get("line1", ""))[:42], font=f["body_2x"], fill=(255, 255, 255, 255), anchor="mm")
        d.text((bw, 610), ascii_safe(spec.get("line2", ""))[:46], font=f["body_2x"], fill=(245, 196, 81, 255), anchor="mm")
        d.text((bw, 740), ascii_safe(spec.get("line3", ""))[:46], font=f["body_2x"], fill=(255, 255, 255, 255), anchor="mm")
        return {"kind": "question_cta", "base": finish_ssaa(c, bw, bh, dev), "w": bw, "h": bh}

    def _blit(self, canvas: torch.Tensor, sprite: torch.Tensor, cx: int, cy: int, scale: float = 1.0, alpha_mul: float = 1.0) -> torch.Tensor:
        if alpha_mul <= 0.01:
            return canvas
        sh, sw = sprite.shape[-2:]
        tw, th = max(4, int(round(sw * scale))), max(4, int(round(sh * scale)))
        sp = F.interpolate(sprite, size=(th, tw), mode="bilinear", align_corners=False) if (tw != sw or th != sh) else sprite
        x0, y0 = cx - tw // 2, cy - th // 2
        xs, ys = max(0, x0), max(0, y0)
        xe, ye = min(W, x0 + tw), min(H, y0 + th)
        if xe <= xs or ye <= ys:
            return canvas
        sub = sp[:, :, ys - y0 : ye - y0, xs - x0 : xe - x0]
        a = sub[:, 3:4] * alpha_mul
        out = canvas.clone()
        out[:, :, ys:ye, xs:xe] = out[:, :, ys:ye, xs:xe] * (1.0 - a) + sub[:, :3] * a
        return out

    def render_background_option_d(self, dt: float) -> torch.Tensor:
        pan_px = int((dt * 18) % 72)
        bg = torch.roll(self.grid_rgb, shifts=(pan_px // 2, -pan_px), dims=(2, 3))
        ys = torch.linspace(0, 1, H, device=self.device).view(1, 1, H, 1)
        xs = torch.linspace(0, 1, W, device=self.device).view(1, 1, 1, W)
        dist2 = ((xs - 0.5) ** 2) * 1.1 + ((ys - 0.36) ** 2) * 2.2
        glow = torch.tensor([0.14, 0.11, 0.04], device=self.device).view(1, 3, 1, 1)
        return (bg + torch.exp(-dist2 * 5.0) * glow).clamp(0.0, 1.0)

    def overlay(self, frame: torch.Tensor, beat_idx: int, dt: float, beat_dur: float, t_sec: float, hud_mode: bool) -> torch.Tensor:
        frame = self._blit(frame, self.top_pill, W // 2, 155, scale=1.0, alpha_mul=0.95)
        prog_w = int(840 * max(0.02, min(1.0, t_sec / max(1.0, self.total_sec))))
        frame = frame.clone()
        frame[:, 0, 204:209, 120 : 120 + prog_w] = 0.96
        frame[:, 1, 204:209, 120 : 120 + prog_w] = 0.77
        frame[:, 2, 204:209, 120 : 120 + prog_w] = 0.32

        sp = self.compiled[beat_idx] if beat_idx < len(self.compiled) else None
        if sp is None:
            return frame

        fade_in = ease_out_cubic(min(1.0, dt / 0.28))
        fade_out = 1.0 - max(0.0, (dt - (beat_dur - 0.22)) / 0.22)
        alpha = fade_in * max(0.0, min(1.0, fade_out))
        cy = 515 if hud_mode else 760
        sc = (0.76 if hud_mode else 1.02) * (0.90 + 0.10 * ease_out_back(min(1.0, dt / 0.35), overshoot=1.2))
        kind = sp["kind"]

        if kind == "stat_bars":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            anim = sp["anim"].clone()
            prog = ease_out_cubic(max(0.0, min(1.0, (dt - 0.3) / max(1.5, beat_dur * 0.55))))
            anim[:, :, :, int(anim.shape[-1] * (0.08 + 0.92 * prog)) :] = 0.0
            frame = self._blit(frame, anim, W // 2, cy, scale=sc, alpha_mul=alpha)
        elif kind == "dossier_card":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            if dt > 0.9:
                st_sc = sc * (1.26 - 0.26 * ease_out_back(min(1.0, (dt - 0.9) / 0.3)))
                frame = self._blit(frame, sp["anim"], W // 2, cy, scale=st_sc, alpha_mul=alpha)
        elif kind == "step_grid_2x2":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            cards = sp["dominoes"]
            step_t = max(0.7, (beat_dur - 1.0) / max(1, len(cards)))
            for idx_c, (card_t, dx, dy) in enumerate(cards):
                t_trig = 0.4 + idx_c * step_t
                if dt >= t_trig:
                    d_pop = 0.85 + 0.15 * ease_out_back(min(1.0, (dt - t_trig) / 0.24))
                    d_alpha = alpha * min(1.0, (dt - t_trig) / 0.14)
                    frame = self._blit(frame, card_t, W // 2 + int(round(dx * sc)), cy + int(round(dy * sc)), scale=sc * d_pop, alpha_mul=d_alpha)
        elif kind == "quote_highlighter":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            if dt > beat_dur * 0.48:
                hi = sp["hi"].clone()
                swp = ease_out_cubic(min(1.0, (dt - beat_dur * 0.48) / 1.1))
                hi[:, :, :, int(hi.shape[-1] * swp) :] = 0.0
                frame = self._blit(frame, hi, W // 2, cy, scale=sc, alpha_mul=alpha)
        elif kind == "running_receipt":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            lines = sp["lines"]
            step_t = max(0.7, (beat_dur - 0.8) / max(1, len(lines)))
            active = -1
            for li in range(len(lines)):
                if dt >= 0.4 + li * step_t:
                    active = li
            for li in range(active + 1):
                lp = sp["lines"][li].clone()
                if li < active:
                    lp[:, :, 440:, :] = 0.0
                la = alpha * min(1.0, (dt - (0.4 + li * step_t)) / 0.2)
                frame = self._blit(frame, lp, W // 2, cy, scale=sc, alpha_mul=la)
        elif kind == "multiplier_columns":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            bars = sp["bars"].clone()
            rise = ease_out_cubic(min(1.0, max(0.0, dt - 0.3) / max(1.2, beat_dur * 0.45)))
            base_y = int(bars.shape[-2] * (980 / 1240))
            bars[:, :, : max(0, int(base_y - base_y * rise)), :] = 0.0
            frame = self._blit(frame, bars, W // 2, cy, scale=sc, alpha_mul=alpha)
            if dt > beat_dur * 0.42:
                st_sc = sc * (1.35 - 0.35 * ease_out_back(min(1.0, (dt - beat_dur * 0.42) / 0.25)))
                frame = self._blit(frame, sp["stamp"], W // 2, cy, scale=st_sc, alpha_mul=alpha)
        elif kind == "radial_protocol":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            sw, sh = sp["w"], sp["h"]
            ring = torch.zeros((1, 4, sh, sw), dtype=torch.float32, device=self.device)
            ry = torch.arange(sh, device=self.device).view(1, 1, sh, 1) - 280.0
            rx = torch.arange(sw, device=self.device).view(1, 1, 1, sw) - 205.0
            r_dist = torch.sqrt(rx * rx + ry * ry)
            ang = (torch.atan2(rx, -ry) + 2 * math.pi) % (2 * math.pi)
            target_ang = 2 * math.pi * ease_out_cubic(min(1.0, dt / max(1.0, beat_dur - 1.0)))
            mask = ((r_dist >= 106.0) & (r_dist <= 124.0) & (ang <= target_ang)).float()
            ring[:, 0], ring[:, 1], ring[:, 2], ring[:, 3] = 0.20 * mask, 0.88 * mask, 0.45 * mask, 0.95 * mask
            frame = self._blit(frame, ring, W // 2, cy, scale=sc, alpha_mul=alpha)
        elif kind == "timeline_ribbon":
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)
            nodes = sp["nodes"]
            step_t = max(0.6, (beat_dur - 0.7) / max(1, len(nodes)))
            for ni, np_plate in enumerate(nodes):
                t0 = 0.3 + ni * step_t
                if dt >= t0:
                    frame = self._blit(frame, np_plate, W // 2, cy, scale=sc, alpha_mul=alpha * min(1.0, (dt - t0) / 0.22))
        elif kind == "question_cta":
            pulse = 1.0 + 0.016 * math.sin(dt * 4.5)
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc * pulse, alpha_mul=alpha)
        else:
            frame = self._blit(frame, sp["base"], W // 2, cy, scale=sc, alpha_mul=alpha)

        return frame
