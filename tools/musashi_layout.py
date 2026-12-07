#!/usr/bin/env python3
"""
Phase 4: Native Pixel-Based Translation Layout Engine for Musashi: Samurai Legend (SLUS-20983).
Uses the exact verified renderer metrics from SLUS_209.83:
  - CFntMan::proportionalFontWidth (ELF file offset 0x1da3c0, VA 0x2d93c0, 224 bytes)
  - CFntMan::_getPFontSize (VA 0x119508): width = table[c - 0x20] * font_size // 16
  - CFnt::makePkt (VA 0x10a354..0x10a3b0):
      * 2-byte Shift-JIS (including 0x8A Arabic bank) -> full font_size (16px at size=16)
      * Space (0x20) -> font_size // 2 (8px at size=16)
      * Control codes ([0xF1XX]..[0xF9XX]) -> 0px advance
  - Shapes Arabic and applies BiDi per-line AFTER final line breaks.
  - Never silently truncates text; reports exact pixel overflow and line-count overflow.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import musashi_arabic as ar

ELF_PATH = Path("/work/iso_extract/SLUS_209.83")
WIDTH_TABLE_ELF_OFFSET = 0x1DA3C0
TAG_RE = re.compile(r"(\[0x[0-9A-Fa-f]{4}\]|\[0x[0-9A-Fa-f]{2}\])")

_WIDTH_TABLE: Optional[bytes] = None
_ARABIC_WIDTHS: Optional[Dict[int, int]] = None


def get_proportional_width_table() -> bytes:
    global _WIDTH_TABLE
    if _WIDTH_TABLE is None:
        with ELF_PATH.open("rb") as f:
            f.seek(WIDTH_TABLE_ELF_OFFSET)
            _WIDTH_TABLE = f.read(224)
    return _WIDTH_TABLE


def get_arabic_proportional_widths() -> Dict[int, int]:
    """Load approved V2 proportional glyph widths for 0x8A bank (indices 940..1078)."""
    global _ARABIC_WIDTHS
    if _ARABIC_WIDTHS is None:
        p = Path("/work/milestones/typography_v2_approved/arabic_proportional_metrics_v2.json")
        if p.exists():
            import json
            data = json.loads(p.read_text(encoding="utf-8"))
            _ARABIC_WIDTHS = {int(m["glyph_index"]): int(m["advance_px"]) for m in data}
        else:
            _ARABIC_WIDTHS = {}
    return _ARABIC_WIDTHS


# Verified window profiles (font_size=16 baseline)
WINDOW_PROFILES = {
    "title_menu": {"max_lines": 1, "max_width_px": 240, "font_size": 16},
    "dialogue_bubble": {"max_lines": 3, "max_width_px": 256, "font_size": 16},
    "dialogue_box": {"max_lines": 4, "max_width_px": 360, "font_size": 16},
    "tutorial": {"max_lines": 4, "max_width_px": 360, "font_size": 16},
    "system_menu": {"max_lines": 2, "max_width_px": 320, "font_size": 16},
}


def measure_encoded_line_px(encoded_line: bytes, font_size: int = 16, font_space: int = 0) -> int:
    """Measure exact pixel width of one native-encoded line using approved V2 proportional metrics."""
    wtable = get_proportional_width_table()
    ar_widths = get_arabic_proportional_widths()
    total = 0
    i = 0
    n = len(encoded_line)
    while i < n:
        b = encoded_line[i]
        if b >= 0xF0 and i + 1 < n:
            i += 2
            continue
        elif b >= 0x80 and i + 1 < n:
            b2 = encoded_line[i + 1]
            trail = (b2 - 0x40) if b2 < 0x7F else (b2 - 0x41)
            row = ((b + 127) & 0xFF) if b < 0x84 else ((b + 123) & 0xFF)
            gidx = row * 188 + trail
            if gidx in ar_widths:
                total += ((ar_widths[gidx] * font_size) >> 4) + font_space
            else:
                total += font_size + font_space
            i += 2
        elif b == 0x20:
            total += (font_size >> 1) + font_space
            i += 1
        elif b == 0x09:
            total += ((font_size >> 1) * 4) + font_space
            i += 1
        elif 0x21 <= b <= 0x7E:
            idx = b - 0x20
            w = (wtable[idx] * font_size) >> 4 if idx < len(wtable) else (font_size >> 1)
            total += w + font_space
            i += 1
        else:
            i += 1
    return total


@dataclass
class LayoutValidationResult:
    ok: bool
    line_count: int
    max_lines: int
    line_widths_px: List[int]
    max_width_px: int
    errors: List[str]
    encoded_bytes: Optional[bytes]


def validate_layout(
    text: str,
    char_to_slot: Dict[str, Tuple[bytes, int, str]],
    max_lines: int = 3,
    max_width_px: int = 256,
    font_size: int = 16,
    font_space: int = 0,
) -> LayoutValidationResult:
    """Encode text line-by-line (shaping + BiDi per line) and check pixel/line limits."""
    errors: List[str] = []
    try:
        encoded = ar.encode_arabic_text(text, char_to_slot)
    except ValueError as exc:
        return LayoutValidationResult(
            ok=False,
            line_count=len(text.split("\n")),
            max_lines=max_lines,
            line_widths_px=[],
            max_width_px=max_width_px,
            errors=[str(exc)],
            encoded_bytes=None,
        )

    enc_lines = encoded.split(b"\n")
    # Strip non-rendered trailing Memory Card script commands (%yn_wait, %key_wait, etc.) before measuring visible width
    visible_lines = list(enc_lines)
    if visible_lines:
        last_dec = visible_lines[-1].decode("latin1")
        m_tr = ar.TRAILING_CMD_RE.search(last_dec)
        if m_tr:
            visible_lines[-1] = last_dec[: m_tr.start()].encode("latin1")
    widths = [measure_encoded_line_px(ln, font_size=font_size, font_space=font_space) for ln in visible_lines]

    if len(enc_lines) > max_lines:
        errors.append(f"Line overflow: {len(enc_lines)} lines > max {max_lines}")
    for idx, w in enumerate(widths):
        if w > max_width_px:
            errors.append(f"Line {idx + 1} width overflow: {w}px > max {max_width_px}px")

    return LayoutValidationResult(
        ok=(len(errors) == 0),
        line_count=len(enc_lines),
        max_lines=max_lines,
        line_widths_px=widths,
        max_width_px=max_width_px,
        errors=errors,
        encoded_bytes=encoded,
    )


def auto_wrap_arabic(
    text: str,
    char_to_slot: Dict[str, Tuple[bytes, int, str]],
    max_width_px: int = 256,
    font_size: int = 16,
) -> str:
    """
    Word-wrap Arabic/mixed paragraphs into lines <= max_width_px without ever
    splitting a connected Arabic word. Preserves explicit newlines.
    """
    out_lines: List[str] = []
    for para in text.split("\n"):
        if not para.strip():
            out_lines.append(para)
            continue
        words = para.split(" ")
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip() if cur else w
            res = validate_layout(cand, char_to_slot, max_lines=999, max_width_px=max_width_px, font_size=font_size)
            if res.encoded_bytes is not None and res.line_widths_px and res.line_widths_px[0] <= max_width_px:
                cur = cand
            else:
                if cur:
                    out_lines.append(cur)
                cur = w
        if cur:
            out_lines.append(cur)
    return "\n".join(out_lines)
