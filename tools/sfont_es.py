#!/usr/bin/env python3
"""Build a Spanish glyph atlas for the game's 8x16 text font (sfont.itp).

`data_3rd/system/sfont.itp` is an indexed ITP texture (kind 1005,
AFastMode2) holding 16x16 cells of 8x16 pixels. Rows 4..9 contain the
printable ASCII glyphs (0x21..0x7E). The game actually loads this file
from `data_3rd/start.dat` (entry `sfont.itp`, stored raw), so the atlas
must be injected there as well.

Spanish accented characters are mapped to unused ASCII codes (single
byte, so glyph advance is preserved):

    ~ á   ` é   | í   { ó   } ú   \\ ü   ^ ñ
    & Á   + É   < Í   > Ó   @ Ú   $ Ü   = Ñ
    % ¿   * ¡

Usage:
    python tools/sfont_es.py --iso <original ISO> --output work/fonts/sfont_es.itp
    python tools/sfont_es.py --iso <original ISO> --output work/fonts/sfont_es.itp --preview work/fonts/sfont_es.png

No game data is stored in the repository; outputs go to work/.
"""
import argparse
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))

from formats import Iso9660, falcom3, u32  # noqa: E402
from archives import encode_falcom3  # noqa: E402

SFONT_ISO_PATH = "PSP_GAME/USRDIR/data_3rd/system/sfont.itp"

# Spanish character -> single-byte ASCII placeholder code
PLACEHOLDER = {
    "á": "~", "é": "`", "í": "|", "ó": "{", "ú": "}", "ü": "\\", "ñ": "^",
    "Á": "&", "É": "+", "Í": "<", "Ó": ">", "Ú": "@", "Ü": "$", "Ñ": "=",
    "¿": "%", "¡": "*",
}
# Other typographic characters folded to ASCII when building text
FOLD = {
    "«": '"', "»": '"', "“": '"', "”": '"',
    "—": "-", "–": "-", "─": "-", "―": "-", "‐": "-", "‑": "-", "‒": "-",
    "…": "...", "•": "*", "·": ".",
}

W, H = 128, 256


def cell_of(ch: str) -> tuple[int, int]:
    """Return (band, cell) of a printable ASCII glyph cell in sfont.itp."""
    i = ord(ch) - 0x21
    if i < 15:
        return 4, i + 1
    i -= 15
    return 5 + i // 16, i % 16


def decode_indexed(data: bytes):
    """Decode kind-1005 ITP to (palette RGBA colors, alpha/index grid, palette blob)."""
    kind, width, height = struct.unpack_from("<III", data, 0)
    if kind != 1005 or width != W or height != H:
        raise ValueError("Unexpected sfont.itp format")
    p = 12
    count = u32(data, p)
    p += 4

    def compressed(pos):
        size = u32(data, pos) + 4
        return falcom3(data[pos:pos + size]), pos + size

    palette_raw, p = compressed(p)
    prev = 0
    colors = []
    for (v,) in struct.iter_unpack("<I", palette_raw):
        v = (v + prev) & 0xFFFFFFFF
        prev = v
        colors.append(v)
    packed_size = u32(data, p)
    p += 4
    raw, p = compressed(p)
    if p != len(data) or len(raw) != packed_size:
        raise ValueError("Unexpected sfont.itp compressed layout")
    tiles = (W // 16) * (H // 8)
    header = tiles // 2
    ncolors = [n + 1 if n else 0 for v in raw[:header] for n in (v >> 4, v & 15)]
    color_end = header + sum(ncolors)
    if raw[color_end] != 0:
        raise ValueError("Unsupported AFastMode2 encoding")
    idx = [0] * (W * H)
    ci = 0
    cursor = color_end + 1
    tile = 0
    for top in range(0, H, 8):
        for left in range(0, W, 16):
            n = ncolors[tile]
            if not n:
                tile += 1
                continue
            local = raw[header + ci:header + ci + n]
            ci += n
            for j, v in enumerate(raw[cursor:cursor + 64]):
                idx[(top + (j * 2) // 16) * W + left + (j * 2) % 16] = local[v >> 4]
                idx[(top + (j * 2 + 1) // 16) * W + left + (j * 2 + 1) % 16] = local[v & 15]
            cursor += 64
            tile += 1
    return colors, idx, palette_raw


def encode_indexed(colors, idx, palette_raw, orig_data: bytes) -> bytes:
    """Re-encode index grid as kind-1005 ITP (AFastMode2, FALCOM3 compressed)."""
    palette_blob = orig_data[16:16 + 4 + u32(orig_data, 16)]
    tiles = []
    for top in range(0, H, 8):
        for left in range(0, W, 16):
            pix = [idx[(top + y) * W + left + x] for y in range(8) for x in range(16)]
            uniq = sorted(set(pix))
            if uniq == [0]:
                tiles.append((pix, []))
                continue
            if 0 not in uniq:
                uniq = [0] + uniq
            if len(uniq) > 16:
                cnt = Counter(pix)
                keep = sorted([u for u, _ in cnt.most_common() if u != 0][:15])

                def nearest(v):
                    return min(keep, key=lambda k: abs(k - v))

                pix = [0 if v == 0 else (v if v in keep else nearest(v)) for v in pix]
                uniq = sorted(set(pix) | {0})
            tiles.append((pix, uniq))
    header = bytearray()
    for i in range(0, len(tiles), 2):
        n1 = len(tiles[i][1])
        n2 = len(tiles[i + 1][1])
        header.append(((n1 - 1 if n1 else 0) << 4) | (n2 - 1 if n2 else 0))
    color_bytes = bytearray()
    for _, uniq in tiles:
        color_bytes.extend(uniq)
    data_bytes = bytearray()
    for pix, uniq in tiles:
        if not uniq:
            continue
        loc = {v: i for i, v in enumerate(uniq)}
        for j in range(64):
            a, b = pix[2 * j], pix[2 * j + 1]
            data_bytes.append((loc[a] << 4) | loc[b])
    raw = bytes(header) + bytes(color_bytes) + b"\x00" + bytes(data_bytes)
    enc = encode_falcom3(raw, compress=True)
    return bytes(orig_data[:16]) + palette_blob + struct.pack("<I", len(raw)) + enc


def _blank():
    return [[0] * 8 for _ in range(16)]


def _acute():
    g = _blank()
    for (r, c), v in {(0, 4): 200, (0, 5): 255, (1, 3): 140, (1, 4): 255}.items():
        g[r][c] = v
    return g


def _diaeresis(cols=(1, 2, 5, 6)):
    g = _blank()
    for r in (0, 1):
        for c in cols:
            g[r][c] = 235 if r == 0 else 255
    return g


def _tilde_soft():
    g = _blank()
    vals = {(0, 1): 110, (0, 2): 220, (0, 3): 160, (0, 4): 70, (0, 5): 130, (0, 6): 210,
            (1, 0): 70, (1, 1): 150, (1, 2): 220, (1, 3): 240, (1, 4): 180, (1, 5): 200, (1, 6): 140}
    for (r, c), v in vals.items():
        g[r][c] = v
    return g


def build_spanish_sfont(iso_path: Path) -> bytes:
    iso = Iso9660(str(iso_path))
    orig = iso.get(SFONT_ISO_PATH)
    colors, idx, palette_raw = decode_indexed(orig)

    def get_glyph(ch):
        band, cell = cell_of(ch)
        x0, y0 = cell * 8, band * 16
        return [[idx[(y0 + y) * W + x0 + x] for x in range(8)] for y in range(16)]

    def put_glyph(ch, grid):
        band, cell = cell_of(ch)
        x0, y0 = cell * 8, band * 16
        for y in range(16):
            for x in range(8):
                idx[(y0 + y) * W + x0 + x] = max(0, min(255, int(grid[y][x])))

    def blit(dst, src, dx=0, dy=0):
        for y in range(len(src)):
            for x in range(len(src[0])):
                if src[y][x] and 0 <= y + dy < 16 and 0 <= x + dx < 8:
                    dst[y + dy][x + dx] = max(dst[y + dy][x + dx], src[y][x])

    def lower(base, mark, clear_top=False):
        g = [row[:] for row in get_glyph(base)]
        if clear_top:
            for r in range(3):
                for c in range(8):
                    g[r][c] = 0
        blit(g, mark, 0, 0)
        return g

    def upper(base, mark):
        src = get_glyph(base)
        g = _blank()
        for r in range(16):
            for c in range(8):
                if src[r][c] and r + 2 < 16:
                    g[r + 2][c] = src[r][c]
        blit(g, mark, 0, 0)
        return g

    newglyphs = {
        "á": lower("a", _acute()),
        "é": lower("e", _acute()),
        "í": lower("i", _acute(), clear_top=True),
        "ó": lower("o", _acute()),
        "ú": lower("u", _acute()),
        "ü": lower("u", _diaeresis()),
        "ñ": lower("n", _tilde_soft()),
        "Á": upper("A", _acute()),
        "É": upper("E", _acute()),
        "Í": upper("I", _acute()),
        "Ó": upper("O", _acute()),
        "Ú": upper("U", _acute()),
        "Ü": upper("U", _diaeresis((1, 2, 5, 6))),
        "Ñ": upper("N", _tilde_soft()),
    }
    # Inverted marks are the base glyph rotated 180 degrees (both axes).
    for ch, base in (("¿", "?"), ("¡", "!")):
        newglyphs[ch] = [row[::-1] for row in get_glyph(base)[::-1]]

    for ch, placeholder in PLACEHOLDER.items():
        put_glyph(placeholder, newglyphs[ch])

    out = encode_indexed(colors, idx, palette_raw, orig)
    # Self-check with upstream ITP reader
    import itp  # noqa: E402
    w, h, rgba = itp.decode(out)
    if (w, h) != (W, H):
        raise ValueError("Re-encoded sfont.itp failed decode")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--preview", type=Path, help="Optional PNG preview path")
    args = ap.parse_args()
    out = build_spanish_sfont(args.iso)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(out)
    print(f"wrote {args.output} ({len(out)} bytes)")
    if args.preview:
        try:
            from PIL import Image
        except ImportError:
            print("Pillow not installed; skipping preview")
            return 0
        import itp  # noqa: E402
        w, h, rgba = itp.decode(out)
        im = Image.frombytes("RGBA", (w, h), rgba)
        bg = Image.new("RGBA", (w, h), (10, 10, 30, 255))
        comp = Image.alpha_composite(bg, im).convert("RGB")
        comp.resize((w * 4, h * 4), Image.NEAREST).save(args.preview)
        print(f"wrote {args.preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
