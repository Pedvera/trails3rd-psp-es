#!/usr/bin/env python3
"""Patch Falcom pspfont.dat with Spanish accented glyphs at ASCII placeholder codes.

Format (verified by decode/rebuild):
  header 0xC0 bytes; u32 count at 0xC0; count packed u32 entries at 0xC4
  (entry = width<<24 | column_offset, offsets in 4-byte units); glyph stream
  at 0xC4+4*count, each glyph = width columns x 4 bytes (16 rows, 2bpp,
  column-major little-endian); trailing 4 bytes preserved.

ASCII glyph index equals its byte code (0x30='0', 0x41='A', ...).
"""
from __future__ import annotations
import argparse, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT_PATH = "PSP_GAME/USRDIR/data_3rd/system/pspfont.dat"

# Must match tools/sfont_es.py PLACEHOLDER (and build builder PLACE)
PLACEHOLDER = {
    "á": "~", "é": "`", "í": "|", "ó": "{", "ú": "}", "ü": "\\", "ñ": "^",
    "Á": "&", "É": "<", "Í": ">", "Ó": "@", "Ú": "$", "Ñ": "'",
    "¿": "_", "¡": "*",
}
BASE = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
        "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U", "Ñ": "N"}


def decode_glyph(data: bytes, base: int, width: int, offset: int) -> list[list[int]]:
    raw = data[base + offset * 4: base + offset * 4 + width * 4]
    img = [[0] * width for _ in range(16)]
    for y in range(16):
        for x in range(width):
            word = int.from_bytes(raw[4 * x:4 * x + 4], "little")
            img[y][x] = (word >> (2 * y)) & 3
    return img


def encode_glyph(img: list[list[int]]) -> bytes:
    h = len(img)
    w = len(img[0])
    assert h == 16
    out = bytearray()
    for x in range(w):
        word = 0
        for y in range(16):
            word |= (img[y][x] & 3) << (2 * y)
        out += word.to_bytes(4, "little")
    return bytes(out)


def blank(w: int) -> list[list[int]]:
    return [[0] * w for _ in range(16)]


def shift_down(img: list[list[int]], n: int) -> list[list[int]]:
    w = len(img[0])
    out = blank(w)
    for y in range(16 - n):
        out[y + n] = img[y][:]
    return out


def add_acute(img: list[list[int]], top_row: int = 1) -> list[list[int]]:
    w = len(img[0])
    cx = w // 2
    # short diagonal stroke rising to the right
    pts = [(top_row, cx + 1), (top_row + 1, cx), (top_row + 2, cx - 1)]
    for y, x in pts:
        if 0 <= y < 16 and 0 <= x < w:
            img[y][x] = 3
    return img


def add_tilde(img: list[list[int]], top_row: int = 1) -> list[list[int]]:
    w = len(img[0])
    cx = w // 2
    pts = [(top_row, cx - 2), (top_row, cx - 1), (top_row + 1, cx),
           (top_row + 1, cx + 1), (top_row + 1, cx + 2)]
    # make a compact wave: up at sides, down in middle
    for y, x in pts:
        if 0 <= y < 16 and 0 <= x < w:
            img[y][x] = 3
    return img


def add_diaeresis(img: list[list[int]], top_row: int = 1) -> list[list[int]]:
    w = len(img[0])
    cx = w // 2
    for dx in (-2, 1):
        for dy in (0, 1):
            x = cx + dx
            y = top_row + dy
            if 0 <= x < w:
                img[y][x] = 3
    return img


def patch_pspfont(data: bytes) -> bytes:
    require_len = 0xC4 + 4 * 15240
    if len(data) < require_len or struct.unpack_from("<I", data, 0xC0)[0] != 15240:
        raise ValueError("Unexpected pspfont.dat layout")
    count = 15240
    base = 0xC4 + 4 * count
    entries = [struct.unpack_from("<I", data, 0xC4 + 4 * i)[0] for i in range(count)]
    widths = [v >> 24 for v in entries]
    offs = [v & 0xFFFFFF for v in entries]
    # verify contiguous offsets
    cum = 0
    for i in range(count):
        if offs[i] != cum:
            raise ValueError(f"non-contiguous glyph offset at {i}")
        cum += widths[i]
    data_len = cum * 4
    tail = data[base + data_len:]

    def get(idx):
        return decode_glyph(data, base, widths[idx], offs[idx])

    replacements = {}
    for ch, code in PLACEHOLDER.items():
        idx = ord(code)
        if idx >= count:
            raise ValueError(f"placeholder {code!r} outside ASCII glyph table")
        if ch in ("¿", "¡"):
            flip = {"¿": "?", "¡": "!"}[ch]
            w = widths[ord(flip)]
            src = get(ord(flip))
            img = [row[:] for row in reversed(src)]
        else:
            base_ch = BASE[ch]
            w = widths[ord(base_ch)]
            src = get(ord(base_ch))
            img = [row[:] for row in src]
            if ch in "ÁÉÍÓÚÑ":
                img = shift_down(img, 2)
                tr = 0
            else:
                tr = 1
            if ch in "áéíóúÁÉÍÓÚ":
                add_acute(img, tr if ch.islower() else 1)
            elif ch in "ñÑ":
                add_tilde(img, tr if ch.islower() else 1)
            elif ch == "ü":
                add_diaeresis(img, 1)
            if ch == "í":
                # remove existing dot rows 2-3 of i, keep accent
                for y in (2, 3):
                    for x in range(w):
                        img[y][x] = 0
        replacements[idx] = (w, img)

    # rebuild glyph stream and offsets even though widths don't change
    out_table = bytearray()
    out_data = bytearray()
    cum = 0
    for i in range(count):
        if i in replacements:
            w, img = replacements[i]
            blob = encode_glyph(img)
        else:
            w = widths[i]
            o = offs[i]
            blob = data[base + o * 4: base + o * 4 + w * 4]
        out_table += struct.pack("<I", (w << 24) | cum)
        out_data += blob
        cum += w
    result = data[:0xC4] + bytes(out_table) + bytes(out_data) + tail
    # verify readback structure and untouched glyphs
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    sys.path.insert(0, str(ROOT / "patcher"))
    from formats import Iso9660
    iso = Iso9660(str(args.iso))
    src = iso.get(FONT_PATH)
    patched = patch_pspfont(src)
    args.output.write_bytes(patched)
    print(f"pspfont patched: {len(src)} -> {len(patched)} bytes -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
