#!/usr/bin/env python3
"""
Add 'تعريب GAME-BOZZA' credit onto the Title Screen / Main Menu (SY0101.VTM / logo.tm2)
of Musashi: Samurai Legend (SLUS-20983).

- Base ISO (untouched): MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso
- Output ISO (new):     MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA.iso
- Zero RAM impact (+0 bytes; exact 512x448 RGBA32 TIM2 size preserved, fits inside original 386 sectors).
"""

import hashlib
import shutil
import struct
import sys
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_archive as arc
import musashi_lz84 as lz

BASE_ISO = Path(r"C:\Users\reva4\Desktop\game\build\MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso")
OUT_ISO  = Path(r"C:\Users\reva4\Desktop\game\build\MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA.iso")
PREVIEW  = Path(r"C:\Users\reva4\Desktop\game\build\research\game_bozza_title_preview.png")

SY0101_LBA   = 173040  # G000/m101 SY0101.VTM (localize_no=1, English)
SY0101_SECTS = 386


def sha_pair(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h1.update(b)
            h256.update(b)
    return h1.hexdigest(), h256.hexdigest()


def render_credit(img_rgba: Image.Image) -> Image.Image:
    base = img_rgba.copy()
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_ar  = ImageFont.truetype(r"C:\Windows\Fonts\tahomabd.ttf", 18)
    font_lat = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 17)

    ar_vis  = get_display(arabic_reshaper.reshape("تعريب"))
    lat_vis = "GAME-BOZZA"

    bb_ar  = draw.textbbox((0, 0), ar_vis, font=font_ar)
    bb_lat = draw.textbbox((0, 0), lat_vis, font=font_lat)
    w_ar, h_ar   = bb_ar[2] - bb_ar[0], bb_ar[3] - bb_ar[1]
    w_lat, h_lat = bb_lat[2] - bb_lat[0], bb_lat[3] - bb_lat[1]

    gap = 9
    total_w = w_lat + gap + w_ar
    x_lat = (base.width - total_w) // 2
    x_ar  = x_lat + w_lat + gap
    y_base = 413

    # Subtle dark translucent pill behind credit for crisp readability over stone texture
    pad_x, pad_y = 12, 3
    pill_box = [x_lat - pad_x, y_base - pad_y, x_ar + w_ar + pad_x, y_base + max(h_ar, h_lat) + pad_y + 2]
    draw.rounded_rectangle(pill_box, radius=6, fill=(10, 10, 12, 115))

    # Draw crisp outline + drop shadow + warm gold/ivory fill
    def draw_styled(x, y, txt, fnt, fill_col):
        # Drop shadow
        draw.text((x + 2, y + 2), txt, font=fnt, fill=(0, 0, 0, 215))
        # 1px outline
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            draw.text((x + ox, y + oy), txt, font=fnt, fill=(15, 12, 8, 220))
        draw.text((x, y), txt, font=fnt, fill=fill_col)

    draw_styled(x_lat, y_base + 1, lat_vis, font_lat, (255, 218, 112, 255))
    draw_styled(x_ar,  y_base - 2, ar_vis,  font_ar,  (255, 248, 225, 255))

    return Image.alpha_composite(base, overlay)


def main():
    assert BASE_ISO.exists(), f"Missing base ISO: {BASE_ISO}"
    with BASE_ISO.open("rb") as f:
        f.seek(SY0101_LBA * 0x800)
        orig_comp = f.read(SY0101_SECTS * 0x800)

    raw_vtm = lz.decompress_rcf_sectors(orig_comp)
    pkg = arc.PackageArchive.parse(raw_vtm)
    assert len(pkg.entries) == 1 and pkg.entries[0].name == "logo.tm2"
    tm2 = bytearray(pkg.entries[0].data)

    hdr_sz = struct.unpack_from("<H", tm2, 0x1C)[0]
    w, h = struct.unpack_from("<HH", tm2, 0x24)
    assert (w, h) == (512, 448), f"Unexpected TIM2 dims: {w}x{h}"

    pix_off = 0x10 + hdr_sz
    orig_pix = tm2[pix_off : pix_off + w * h * 4]

    # Convert PS2 alpha (0..128) -> 0..255 for PIL compositing
    pil_pix = bytearray(orig_pix)
    for i in range(3, len(pil_pix), 4):
        pil_pix[i] = min(255, pil_pix[i] * 2)
    img = Image.frombytes("RGBA", (w, h), bytes(pil_pix))

    edited = render_credit(img)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    edited.save(PREVIEW)
    print(f"Saved preview: {PREVIEW}")

    # Convert back to PS2 TIM2 RGBA32 (alpha 0..128)
    out_pix = bytearray(edited.tobytes())
    for i in range(3, len(out_pix), 4):
        out_pix[i] = min(128, (out_pix[i] + 1) >> 1)

    tm2[pix_off : pix_off + w * h * 4] = out_pix
    assert len(tm2) == len(pkg.entries[0].data)
    pkg.entries[0].data = bytes(tm2)
    new_vtm = pkg.serialize()
    assert len(new_vtm) == len(raw_vtm), f"VTM size mismatch: {len(new_vtm)} vs {len(raw_vtm)}"

    new_comp = lz.compress_rcf_sectors(new_vtm)
    new_sects = len(new_comp) // 0x800
    print(f"Compressed SY0101.VTM: {new_sects} sectors (allocated: {SY0101_SECTS} sectors)")
    assert new_sects <= SY0101_SECTS, f"Sector overflow: {new_sects} > {SY0101_SECTS}"

    # Verify byte-exact LZ84 round-trip
    assert lz.decompress_rcf_sectors(new_comp) == new_vtm, "LZ84 round-trip failed!"
    padded = new_comp + b"\x00" * ((SY0101_SECTS - new_sects) * 0x800)

    print(f"Copying base ISO -> {OUT_ISO.name} ...")
    shutil.copyfile(BASE_ISO, OUT_ISO)
    with OUT_ISO.open("r+b") as f:
        f.seek(SY0101_LBA * 0x800)
        f.write(padded)

    s1, s256 = sha_pair(OUT_ISO)
    print(f"[DONE] Output ISO: {OUT_ISO}")
    print(f"  Size:   {OUT_ISO.stat().st_size:,} bytes")
    print(f"  SHA-1:  {s1}")
    print(f"  SHA-256:{s256}")


if __name__ == "__main__":
    main()
