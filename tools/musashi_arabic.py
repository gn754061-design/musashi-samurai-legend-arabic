#!/usr/bin/env python3
"""
Production Arabic Shaping, BiDi RTL Ordering, Right-Alignment Padding,
Supersampled 16x16 4bpp Font Rasterizer (with PS2 512x448->4:3 aspect compensation
and exact CFntMan::fntClut alpha quantization), and Per-Glyph Metrics Generator
for Musashi: Samurai Legend (SLUS-20983).
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

# Exact sorted alpha ramp for CFntMan::fntClut (ELF VA 0x2d9300):
# index 0 = A=0 (transparent) ... index 3 = A=128 (100% opaque white on PS2 GS)
ALPHA_RAMP = [0, 4, 5, 6, 7, 1, 8, 9, 10, 11, 12, 2, 13, 14, 15, 3]

ARABIC_FORMS = {
    "\u0621": ("\uFE80", None, None, None),
    "\u0622": ("\uFE81", "\uFE82", None, None),
    "\u0623": ("\uFE83", "\uFE84", None, None),
    "\u0624": ("\uFE85", "\uFE86", None, None),
    "\u0625": ("\uFE87", "\uFE88", None, None),
    "\u0626": ("\uFE89", "\uFE8A", "\uFE8B", "\uFE8C"),
    "\u0627": ("\uFE8D", "\uFE8E", None, None),
    "\u0628": ("\uFE8F", "\uFE90", "\uFE91", "\uFE92"),
    "\u0629": ("\uFE93", "\uFE94", None, None),
    "\u062A": ("\uFE95", "\uFE96", "\uFE97", "\uFE98"),
    "\u062B": ("\uFE99", "\uFE9A", "\uFE9B", "\uFE9C"),
    "\u062C": ("\uFE9D", "\uFE9E", "\uFE9F", "\uFEA0"),
    "\u062D": ("\uFEA1", "\uFEA2", "\uFEA3", "\uFEA4"),
    "\u062E": ("\uFEA5", "\uFEA6", "\uFEA7", "\uFEA8"),
    "\u062F": ("\uFEA9", "\uFEAA", None, None),
    "\u0630": ("\uFEAB", "\uFEAC", None, None),
    "\u0631": ("\uFEAD", "\uFEAE", None, None),
    "\u0632": ("\uFEAF", "\uFEB0", None, None),
    "\u0633": ("\uFEB1", "\uFEB2", "\uFEB3", "\uFEB4"),
    "\u0634": ("\uFEB5", "\uFEB6", "\uFEB7", "\uFEB8"),
    "\u0635": ("\uFEB9", "\uFEBA", "\uFEBB", "\uFEBC"),
    "\u0636": ("\uFEBD", "\uFEBE", "\uFEBF", "\uFEC0"),
    "\u0637": ("\uFEC1", "\uFEC2", "\uFEC3", "\uFEC4"),
    "\u0638": ("\uFEC5", "\uFEC6", "\uFEC7", "\uFEC8"),
    "\u0639": ("\uFEC9", "\uFECA", "\uFECB", "\uFECC"),
    "\u063A": ("\uFECD", "\uFECE", "\uFECF", "\uFED0"),
    "\u0640": ("\u0640", "\u0640", "\u0640", "\u0640"),
    "\u0641": ("\uFED1", "\uFED2", "\uFED3", "\uFED4"),
    "\u0642": ("\uFED5", "\uFED6", "\uFED7", "\uFED8"),
    "\u0643": ("\uFED9", "\uFEDA", "\uFEDB", "\uFEDC"),
    "\u0644": ("\uFEDD", "\uFEDE", "\uFEDF", "\uFEE0"),
    "\u0645": ("\uFEE1", "\uFEE2", "\uFEE3", "\uFEE4"),
    "\u0646": ("\uFEE5", "\uFEE6", "\uFEE7", "\uFEE8"),
    "\u0647": ("\uFEE9", "\uFEEA", "\uFEEB", "\uFEEC"),
    "\u0648": ("\uFEED", "\uFEEE", None, None),
    "\u0649": ("\uFEEF", "\uFEF0", None, None),
    "\u064A": ("\uFEF1", "\uFEF2", "\uFEF3", "\uFEF4"),
}

LAM_ALEF_LIGATURES = {
    "\u0622": ("\uFEF5", "\uFEF6"),
    "\u0623": ("\uFEF7", "\uFEF8"),
    "\u0625": ("\uFEF9", "\uFEFA"),
    "\u0627": ("\uFEFB", "\uFEFC"),
}

EXTRA_ARABIC = [
    "\u060C", "\u061B", "\u061F",
    "\u0660", "\u0661", "\u0662", "\u0663", "\u0664",
    "\u0665", "\u0666", "\u0667", "\u0668", "\u0669",
]

MIRROR_BRACKETS = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{", "<": ">", ">": "<"}
TAG_RE = re.compile(r"(\[0x[0-9A-Fa-f]{4}\]|\[0x[0-9A-Fa-f]{2}\])")

# Default recommended open-source font candidate
DEFAULT_FONT_PATH = "/work/fonts/NotoSansArabic-Regular.ttf"
DEFAULT_FONT_WGHT = 500  # Medium weight for crisp 16x16 PS2 legibility


def build_slot_table() -> Tuple[Dict[str, Tuple[bytes, int, str]], List[dict]]:
    unique = []
    seen = set()

    def add(u, kind):
        if u and u not in seen:
            seen.add(u)
            unique.append((u, kind))

    for _, forms in ARABIC_FORMS.items():
        for kind, u in zip(("isolated", "final", "initial", "medial"), forms):
            add(u, kind)
    for _, (iso, fin) in LAM_ALEF_LIGATURES.items():
        add(iso, "isolated")
        add(fin, "final")
    for u in EXTRA_ARABIC:
        add(u, "symbol")

    assert len(unique) <= 188
    char_to_slot: Dict[str, Tuple[bytes, int, str]] = {}
    slot_list: List[dict] = []
    for idx, (u, kind) in enumerate(unique):
        b2 = (0x40 + idx) if idx < 0x3F else (0x41 + idx)
        assert b2 != 0x7F and 0x40 <= b2 <= 0xFC
        sjis = bytes([0x8A, b2])
        glyph_idx = 5 * 188 + idx
        char_to_slot[u] = (sjis, glyph_idx, kind)
        slot_list.append({
            "unicode": f"U+{ord(u):04X}",
            "char": u,
            "kind": kind,
            "sjis_hex": sjis.hex(),
            "glyph_index": glyph_idx,
        })
    return char_to_slot, slot_list


def _connects_left(ch: str) -> bool:
    forms = ARABIC_FORMS.get(ch)
    return forms is not None and forms[2] is not None


def _connects_right(ch: str) -> bool:
    forms = ARABIC_FORMS.get(ch)
    return forms is not None and forms[1] is not None


def shape_arabic(text: str) -> str:
    chars = [c for c in text if not (0x064B <= ord(c) <= 0x065F or ord(c) == 0x0670)]
    out = []
    i = 0
    n = len(chars)
    while i < n:
        c = chars[i]
        if c == "\u0644" and i + 1 < n and chars[i + 1] in LAM_ALEF_LIGATURES:
            prev_c = chars[i - 1] if i > 0 else ""
            iso, fin = LAM_ALEF_LIGATURES[chars[i + 1]]
            out.append(fin if _connects_left(prev_c) else iso)
            i += 2
            continue
        forms = ARABIC_FORMS.get(c)
        if forms is None:
            out.append(c)
            i += 1
            continue
        prev_c = chars[i - 1] if i > 0 else ""
        next_c = chars[i + 1] if i + 1 < n else ""
        join_prev = _connects_left(prev_c) and _connects_right(c)
        join_next = _connects_left(c) and _connects_right(next_c)
        iso, fin, ini, med = forms
        if join_prev and join_next and med:
            out.append(med)
        elif join_prev and fin:
            out.append(fin)
        elif join_next and ini:
            out.append(ini)
        else:
            out.append(iso)
        i += 1
    return "".join(out)


def _is_arabic(c: str) -> bool:
    o = ord(c)
    return (0x0600 <= o <= 0x06FF) or (0xFE70 <= o <= 0xFEFF)


def _is_ltr_start(c: str) -> bool:
    o = ord(c)
    return (0x30 <= o <= 0x39) or (0x41 <= o <= 0x5A) or (0x61 <= o <= 0x7A) or c in "+%_#"


def _is_ltr_inner(c: str) -> bool:
    return _is_ltr_start(c) or c in "-./:"


def _bidi_segment(segment: str) -> str:
    if not any(_is_arabic(c) for c in segment):
        return segment
    tokens = []
    i = 0
    n = len(segment)
    while i < n:
        if _is_ltr_start(segment[i]):
            j = i + 1
            while j < n:
                if _is_ltr_start(segment[j]):
                    j += 1
                elif segment[j] in "-./:" and j + 1 < n and _is_ltr_start(segment[j + 1]):
                    j += 1
                elif segment[j] == " " and j + 1 < n and _is_ltr_start(segment[j + 1]):
                    j += 1
                else:
                    break
            tokens.append(segment[i:j])
            i = j
        else:
            tokens.append(MIRROR_BRACKETS.get(segment[i], segment[i]))
            i += 1
    tokens.reverse()
    return "".join(tokens)


_ARABIC_PROPORTIONAL_WIDTHS: Optional[Dict[int, int]] = None
_ELF_ASCII_WTABLE: Optional[bytes] = None


def _get_v2_arabic_widths() -> Dict[int, int]:
    global _ARABIC_PROPORTIONAL_WIDTHS
    if _ARABIC_PROPORTIONAL_WIDTHS is None:
        p = Path("/work/milestones/typography_v2_approved/arabic_proportional_metrics_v2.json")
        if p.exists():
            import json
            data = json.loads(p.read_text(encoding="utf-8"))
            _ARABIC_PROPORTIONAL_WIDTHS = {int(m["glyph_index"]): int(m["advance_px"]) for m in data}
        else:
            _ARABIC_PROPORTIONAL_WIDTHS = {}
    return _ARABIC_PROPORTIONAL_WIDTHS


def _get_elf_ascii_wtable() -> Optional[bytes]:
    global _ELF_ASCII_WTABLE
    if _ELF_ASCII_WTABLE is None:
        p = Path("/work/iso_extract/SLUS_209.83")
        if p.exists():
            with p.open("rb") as f:
                f.seek(0x1DA3C0)
                _ELF_ASCII_WTABLE = f.read(224)
    return _ELF_ASCII_WTABLE


def _measure_encoded_line_px_fast(encoded_line: bytes, wtable: Optional[bytes] = None, font_size: int = 16) -> int:
    ar_widths = _get_v2_arabic_widths()
    if wtable is None:
        wtable = _get_elf_ascii_wtable()
    total = 0
    i = 0
    n = len(encoded_line)
    while i < n:
        b = encoded_line[i]
        if b >= 0xF0 and i + 1 < n:
            i += 2
        elif b >= 0x80 and i + 1 < n:
            b2 = encoded_line[i + 1]
            trail = (b2 - 0x40) if b2 < 0x7F else (b2 - 0x41)
            row = ((b + 127) & 0xFF) if b < 0x84 else ((b + 123) & 0xFF)
            gidx = row * 188 + trail
            if gidx in ar_widths:
                total += (ar_widths[gidx] * font_size) >> 4
            else:
                total += font_size
            i += 2
        elif b == 0x20:
            total += font_size >> 1
            i += 1
        elif 0x21 <= b <= 0x7E:
            if wtable is not None and (b - 0x20) < len(wtable):
                total += (wtable[b - 0x20] * font_size) >> 4
            else:
                total += font_size >> 1
            i += 1
        else:
            i += 1
    return total


TRAILING_CMD_RE = re.compile(r"((?:%(?:yn_wait|no_wait|key_wait|throt_wait|def1|sec2|sec5))+)$")


def encode_arabic_text(
    text: str,
    char_to_slot: Dict[str, Tuple[bytes, int, str]],
    right_align_multiline: bool = True,
    wtable: Optional[bytes] = None,
) -> bytes:
    """
    Encode text with Arabic + optional [0xXXXX] control codes into native PS2 bytes.
    Preserves trailing Memory Card script commands (%yn_wait, %key_wait, %no_wait,
    %throt_wait, %def1, %sec2, %sec5) verbatim at the exact byte end of the string.
    Strictly raises ValueError on any unsupported character.
    """
    m_trail = TRAILING_CMD_RE.search(text)
    trailing_cmd = b""
    if m_trail:
        trailing_cmd = m_trail.group(1).encode("ascii")
        text = text[: m_trail.start()]

    def _encode_plain(s: str) -> bytes:
        buf = bytearray()
        vis = _bidi_segment(shape_arabic(s))
        for ch in vis:
            if ch in char_to_slot:
                buf.extend(char_to_slot[ch][0])
            elif ch == "\t":
                buf.append(0x09)
            elif 0x20 <= ord(ch) <= 0x7E:
                buf.append(ord(ch))
            else:
                raise ValueError(f"Unsupported character {ch!r} (U+{ord(ch):04X}) — refusing silent replacement")
        return bytes(buf)

    def _encode_tag(tag: str) -> bytes:
        hex_body = tag[3:-1]
        return bytes(int(hex_body[k : k + 2], 16) for k in range(0, len(hex_body), 2))

    # Match balanced color/icon spans [0xF95X]...[0xF941] or single [0xXXXX] tags as atomic runs
    SPAN_RE = re.compile(r"(\[0xF95[0-9A-Fa-f]\](?:(?!\[0xF941\]).)*?\[0xF941\]|\[0xF947\](?:(?!\[0xF946\]).)*?\[0xF946\]|\[0x[0-9A-Fa-f]{4}\]|\[0x[0-9A-Fa-f]{2}\])")

    def _encode_single_line(seg: str) -> bytes:
        has_ar = any(_is_arabic(c) for c in seg)
        spans = [p for p in SPAN_RE.split(seg) if p]
        encoded_runs: List[bytes] = []
        for sp in spans:
            if SPAN_RE.fullmatch(sp):
                # Inside a balanced color/icon span, encode its sub-parts in order (preserving open/close tags!)
                sub_parts = [p for p in TAG_RE.split(sp) if p]
                run_buf = bytearray()
                for p in sub_parts:
                    if TAG_RE.fullmatch(p):
                        run_buf.extend(_encode_tag(p))
                    else:
                        run_buf.extend(_encode_plain(p))
                encoded_runs.append(bytes(run_buf))
            else:
                encoded_runs.append(_encode_plain(sp))
        if has_ar and len(encoded_runs) > 1:
            encoded_runs.reverse()
        return b"".join(encoded_runs)

    lines = text.split("\n")
    out_lines: List[bytes] = []
    for line in lines:
        if "\\n" in line:
            sub_enc = [_encode_single_line(sub) for sub in line.split("\\n")]
            out_lines.append(b"\\n".join(sub_enc))
        else:
            out_lines.append(_encode_single_line(line))

    if right_align_multiline and len(out_lines) > 1 and any(_is_arabic(c) for c in text):
        widths = [_measure_encoded_line_px_fast(ln, wtable=wtable) for ln in out_lines]
        max_w = max(widths)
        aligned = []
        for ln, w in zip(out_lines, widths):
            if w > 0 and w < max_w:
                pad_spaces = (max_w - w + 4) // 8
                aligned.append((b" " * pad_spaces) + ln)
            else:
                aligned.append(ln)
        out_lines = aligned

    return b"\n".join(out_lines) + trailing_cmd


def _load_ttf(font_path: str, px_size: int, wght: Optional[int] = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(font_path, px_size)
    if wght is not None:
        try:
            axes = font.get_variation_axes()
            vals = []
            for ax in axes:
                tag = ax["name"].decode("ascii", "ignore").lower() if isinstance(ax["name"], bytes) else str(ax["name"]).lower()
                if "weight" in tag or "wght" in tag:
                    vals.append(wght)
                else:
                    vals.append(ax["default"])
            if vals:
                font.set_variation_by_axes(vals)
        except Exception:
            pass
    return font


def _detect_baseline_y(font_path: str, wght: Optional[int] = None, scale: int = 4, font_px: int = 44) -> int:
    """Measure the font's exact tatweel/connecting stroke Y center on the supersampled canvas."""
    font = _load_ttf(font_path, font_px, wght)
    c = Image.new("L", (128, 128), 0)
    d = ImageDraw.Draw(c)
    d.text((32, 32), "\u0640", fill=255, font=font)  # Tatweel ـ
    bb = c.getbbox()
    if bb:
        return (bb[1] + bb[3]) // 2
    return 72


def render_arabic_glyph_4bpp_with_metrics(
    ch: str,
    kind: str,
    font_path: str = DEFAULT_FONT_PATH,
    wght: Optional[int] = DEFAULT_FONT_WGHT,
    target_baseline_y: int = 10,
    x_aspect: float = 0.86,
    font_px_4x: int = 46,
) -> Tuple[bytes, dict]:
    """
    4x supersampled Arabic glyph rasterizer with:
      - PS2 512x448 -> 4:3 aspect pre-compensation (x_aspect ~ 0.86)
      - Exact shared baseline alignment (target_baseline_y = 10 on 16x16 grid)
      - Crisp solid connecting strokes (CLUT index 3 = A=128) at x=0 / x=15 ONLY for
        true joining edges (never forcing non-joining letters to connect!)
      - Returns (128-byte 4bpp glyph, per-glyph metrics dict).
    """
    SCALE = 4
    font = _load_ttf(font_path, font_px_4x, wght)
    ref_base = _detect_baseline_y(font_path, wght, SCALE, font_px_4x)

    # Render at 4x resolution
    c = Image.new("L", (128, 128), 0)
    d = ImageDraw.Draw(c)
    d.text((32, 32), ch, fill=255, font=font)
    bb = c.getbbox()

    out_img = Image.new("L", (16, 16), 0)
    ink_bbox = [0, 0, 0, 0]
    join_left_y = None
    join_right_y = None

    if bb is not None:
        # Crop with vertical coordinate anchored to ref_base -> target_baseline_y * SCALE
        x0, y0, x1, y1 = bb
        w4 = x1 - x0
        h4 = y1 - y0
        crop4 = c.crop((x0, y0, x1, y1))

        # Apply PS2 aspect pre-compensation horizontally and downsample to 16x16 space
        tw = max(1, int(round((w4 / SCALE) * x_aspect)))
        th = max(1, int(round(h4 / SCALE)))

        # Clamp if taller than 15px or wider than 16px
        if tw > 16 or th > 15:
            s = min(16.0 / tw, 15.0 / th)
            tw = max(1, int(round(tw * s)))
            th = max(1, int(round(th * s)))

        glyph_img = crop4.resize((tw, th), Image.Resampling.LANCZOS)

        # Compute Y offset relative to shared baseline!
        rel_top_4x = y0 - ref_base
        dy = int(round(target_baseline_y + (rel_top_4x / SCALE)))
        dy = max(0, min(16 - th, dy))

        # Horizontal placement by joining kind:
        if kind == "initial":
            dx = 0
        elif kind == "final":
            dx = 16 - tw
        else:
            dx = (16 - tw) // 2

        out_img.paste(glyph_img, (dx, dy))

        # Contrast boost on low-res 16x16 so dots & thin strokes remain crisp after 4bpp quantization
        px = out_img.load()
        for y in range(16):
            for x in range(16):
                v = px[x, y]
                if v > 0:
                    # Gentle S-curve boost: lifts mid-tones (dots/stems) toward full opacity
                    v2 = min(255, int(round(((v / 255.0) ** 0.78) * 255.0)))
                    px[x, y] = v2

        # Solid pixel-level baseline bridge ONLY on true joining edges (x=0 for initial/medial, x=15 for final/medial)
        # Uses target_baseline_y and target_baseline_y-1 (2px stroke) at full opacity (255 -> CLUT index 3)
        by0 = max(0, target_baseline_y - 1)
        by1 = min(15, target_baseline_y)
        if kind in ("initial", "medial"):
            # Find leftmost strong ink column near baseline and bridge to x=0
            found_x = None
            for sx in range(16):
                if any(px[sx, sy] >= 120 for sy in range(max(0, by0 - 1), min(16, by1 + 2))):
                    found_x = sx
                    break
            if found_x is not None:
                for tx in range(0, found_x + 1):
                    px[tx, by0] = max(px[tx, by0], 240)
                    px[tx, by1] = max(px[tx, by1], 255)
                join_left_y = [by0, by1]

        if kind in ("final", "medial"):
            # Find rightmost strong ink column near baseline and bridge to x=15
            found_x = None
            for sx in range(15, -1, -1):
                if any(px[sx, sy] >= 120 for sy in range(max(0, by0 - 1), min(16, by1 + 2))):
                    found_x = sx
                    break
            if found_x is not None:
                for tx in range(found_x, 16):
                    px[tx, by0] = max(px[tx, by0], 240)
                    px[tx, by1] = max(px[tx, by1], 255)
                join_right_y = [by0, by1]

        obb = out_img.getbbox()
        if obb:
            ink_bbox = list(obb)

    px = out_img.load()
    g = bytearray(128)
    for y in range(16):
        for x in range(0, 16, 2):
            n0 = ALPHA_RAMP[min(15, (px[x, y] * 15 + 127) // 255)]
            n1 = ALPHA_RAMP[min(15, (px[x + 1, y] * 15 + 127) // 255)]
            g[y * 8 + (x >> 1)] = (n1 << 4) | n0

    ink_w = max(1, ink_bbox[2] - ink_bbox[0]) if ink_bbox[2] > ink_bbox[0] else 6
    metrics = {
        "native_advance_px": 16,
        "ideal_proportional_advance_px": min(16, ink_w + (0 if kind in ("initial", "medial", "final") else 2)),
        "left_bearing": ink_bbox[0],
        "right_bearing": 16 - ink_bbox[2],
        "baseline_y": target_baseline_y,
        "ink_bbox": ink_bbox,
        "join_left_y": join_left_y,
        "join_right_y": join_right_y,
    }
    return bytes(g), metrics


def render_arabic_glyph_4bpp(ch: str, kind: str, font_path: str = DEFAULT_FONT_PATH, wght: Optional[int] = DEFAULT_FONT_WGHT) -> bytes:
    g, _ = render_arabic_glyph_4bpp_with_metrics(ch, kind, font_path=font_path, wght=wght)
    return g


def inject_arabic_font_into_vtm(
    orig_vtm_raw: bytes,
    font_path: str = DEFAULT_FONT_PATH,
    wght: Optional[int] = DEFAULT_FONT_WGHT,
) -> Tuple[bytes, List[dict]]:
    """Inject all 139 Arabic glyphs into m2fontv5.fnt (0x8A bank) and return (vtm_bytes, metrics_list)."""
    _, slot_list = build_slot_table()
    vtm = bytearray(orig_vtm_raw)
    FNT_OFF = 0x2F40
    metrics_out = []
    for info in slot_list:
        g, m = render_arabic_glyph_4bpp_with_metrics(info["char"], info["kind"], font_path=font_path, wght=wght)
        gidx = info["glyph_index"]
        vtm[FNT_OFF + gidx * 128 : FNT_OFF + (gidx + 1) * 128] = g
        metrics_out.append({**info, **m})
    return bytes(vtm), metrics_out
