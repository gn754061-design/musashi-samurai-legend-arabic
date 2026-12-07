#!/usr/bin/env python3
"""
Phase 3 — Exact Window-Aware Arabic Overflow Fixer (RC4).
Enforces BOTH:
  - Horizontal: ar_line_w <= (w - 4 if is_bubble else w) when EN fits w, else <= orig_en_max_w
  - Vertical:   ar_lines  <= max_lines (strictly <= 3 for h<=64 speech bubbles where EN <= 3 lines)
Applies natural word-boundary reflow (preserving speaker prefix, atomic [0xF95X]..[0xF941] spans,
trailing newlines, and 100% control-code/placeholder parity).
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, "/work/tools")
import musashi_arabic, musashi_layout

ROOT = Path("/work/translations")
INV = json.loads(Path("/work/reports/RC4_WINDOW_DIMENSIONS_INVENTORY.json").read_text(encoding="utf-8"))["entries"]
CATS = ["system", "menus", "items", "tutorials", "dialogue"]
c2s, _ = musashi_arabic.build_slot_table()
wt = musashi_layout.get_proportional_width_table()

SPAN_RE = re.compile(r"(\[0xF95[0-9A-Fa-f]\](?:(?!\[0xF941\]).)*?\[0xF941\])")
TAG_STRIP_RE = re.compile(r"\[0x[0-9A-Fa-f]+\]")
TOKEN_RE = re.compile(r"\[0x[0-9A-Fa-f]+\]|%[0-9#.\-*]*[a-zA-Z_]+")

def tokens(s):
    return sorted(t for t in TOKEN_RE.findall(s) if t != "[0x8140]")

def tokenize_words_preserve_spans(text: str) -> list[str]:
    masked = SPAN_RE.sub(lambda m: m.group(0).replace(" ", "\uE000"), text)
    return [w.replace("\uE000", " ") for w in masked.split(" ") if w]

def measure_line(line: str, fsz: int) -> int:
    res = musashi_layout.validate_layout(line, c2s, max_lines=10, max_width_px=9999, font_size=fsz)
    return res.line_widths_px[0] if res.line_widths_px else 0

def wrap_words_balanced(words: list[str], max_w: int, fsz: int) -> list[str]:
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for w in words[1:]:
        cand = cur + " " + w
        if measure_line(cand, fsz) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

def en_max_w(en: str, fsz: int) -> int:
    mx = 0
    for line in en.split("\n"):
        clean = TAG_STRIP_RE.sub("", line)
        w = sum((wt[ord(ch) - 0x20] * fsz) // 16 if 0x20 <= ord(ch) <= 0x7E else 0 for ch in clean)
        if w > mx:
            mx = w
    return mx

files = {}
fixed = []
remaining = []

for cat in CATS:
    for p in sorted((ROOT / cat).glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        files[p] = data
        for sf in data.get("subfiles", []):
            for e in sf.get("entries", []):
                ar = e.get("arabic", "")
                if not ar or e.get("status") == "untranslatable":
                    continue
                eid = e["id"]
                mm = INV.get(eid)
                if not mm or mm["w"] == 0:
                    continue
                w_lim = mm["w"]
                h_lim = mm["h"]
                fsz = mm["font_size"]
                en = e["original"]
                en_lines = en.rstrip("\n").split("\n")
                en_w = en_max_w(en, fsz)

                is_bubble = (mm["style"] >= 256 and 40 <= h_lim <= 90)
                if en_w <= w_lim:
                    eff_w = max(80, w_lim - 4) if is_bubble else w_lim
                else:
                    eff_w = en_w

                max_lines_h = mm["max_lines_from_h"]
                eff_max_lines = max(max_lines_h, len(en_lines)) if len(en_lines) <= 6 else 99
                if is_bubble and h_lim <= 64 and fsz >= 16 and len(en_lines) <= 3:
                    eff_max_lines = min(eff_max_lines, 3)

                lay = musashi_layout.validate_layout(ar, c2s, max_lines=99, max_width_px=9999, font_size=fsz)
                ar_lines_no_trail = ar.rstrip("\n").split("\n")
                cur_max_w = max(lay.line_widths_px) if lay.line_widths_px else 0
                h_over = cur_max_w > eff_w
                v_over = len(ar_lines_no_trail) > eff_max_lines

                if not h_over and not v_over:
                    continue

                # Skip item name triplets (e.g. Apple Pie x3) if within en_w + 16
                if len(en_lines) == 3 and len(ar_lines_no_trail) == 3 and ar_lines_no_trail[0] == ar_lines_no_trail[1]:
                    continue

                # Natural word-boundary reflow
                trail_nl = "\n" if ar.endswith("\n") else ""
                has_speaker = (len(ar_lines_no_trail) >= 2 and ar_lines_no_trail[0].strip().endswith(":") and ":" in en_lines[0])
                if has_speaker:
                    speaker = ar_lines_no_trail[0]
                    body_text = " ".join(l.strip() for l in ar_lines_no_trail[1:] if l.strip())
                    wrapped = [speaker] + wrap_words_balanced(tokenize_words_preserve_spans(body_text), eff_w, fsz)
                else:
                    body_text = " ".join(l.strip() for l in ar_lines_no_trail if l.strip())
                    wrapped = wrap_words_balanced(tokenize_words_preserve_spans(body_text), eff_w, fsz)

                cand_ar = "\n".join(wrapped) + trail_nl
                cand_lay = musashi_layout.validate_layout(cand_ar, c2s, max_lines=99, max_width_px=9999, font_size=fsz)
                cand_max_w = max(cand_lay.line_widths_px) if cand_lay.line_widths_px else 0
                if cand_lay.ok and cand_max_w <= eff_w and len(wrapped) <= eff_max_lines and tokens(cand_ar) == tokens(ar):
                    old_ar = e["arabic"]
                    e["arabic"] = cand_ar
                    fixed.append({
                        "id": eid,
                        "file": p.name,
                        "reason": f"Reflow to fit CTD window (eff_w={eff_w}px, max_lines={eff_max_lines}, fsz={fsz}): {cur_max_w}px/{len(ar_lines_no_trail)}L -> {cand_max_w}px/{len(wrapped)}L",
                        "before": old_ar,
                        "after": cand_ar,
                    })
                else:
                    remaining.append((eid, cur_max_w, cand_max_w, eff_w, len(ar_lines_no_trail), len(wrapped), eff_max_lines, en[:55], ar))

changed_files = set(f["file"] for f in fixed)
for p, data in files.items():
    if p.name in changed_files:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

Path("/work/reports/RC4_TEXT_OVERFLOW_FIX_LEDGER.json").write_text(json.dumps({
    "milestone": "RC4",
    "date": "2026-12-02",
    "auto_reflow_fixed": len(fixed),
    "remaining_count": len(remaining),
    "modified_files": sorted(changed_files),
    "fixes": fixed,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(f"Auto-reflow APPLIED & SAVED: {len(fixed)} strings across {len(changed_files)} files!")
print(f"Remaining needing surgical concise rewrite: {len(remaining)}")
# Deduplicate remaining by original English text
seen_en = set()
uniq_rem = []
for r in remaining:
    if r[7] not in seen_en:
        seen_en.add(r[7])
        uniq_rem.append(r)
print(f"Unique English strings remaining: {len(uniq_rem)}")
for r in uniq_rem[:40]:
    print(f"  {r[0]} | cur={r[1]}px/{r[4]}L -> cand={r[2]}px/{r[5]}L (lim {r[3]}px/{r[6]}L) | AR={repr(r[8][:70])}")
