#!/usr/bin/env python3
"""Add Spanish glyphs to the empty slots of data_3rd/system/pspfont.dat.

The PSP engine renders text one byte per character (ord(ch) & 0xFF) and uses
pspfont.dat entries indexed by that byte. The 3rd's file has 81,077 entries of
8 bytes and 18 empty entries (unicode field 0xCCCCCCCC at indices 2-7, 10-15,
18-23), which we reuse for Spanish characters. This mirrors the method verified
on SC by Jcgarval/traduccion-trails-sc-psp (see docs/research/prior-art.md).

No game data is stored in this repo: run this on your own ISO copy.
"""
import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))

FONT_PATH = "PSP_GAME/USRDIR/data_3rd/system/pspfont.dat"
ENTRY_SIZE = 8
EMPTY = 0xCCCCCCCC

# Byte-code index -> Spanish character (codepoint stored in the unicode field).
ES_GLYPHS = {
    2: "á",
    3: "é",
    4: "í",
    5: "ó",
    6: "ú",
    7: "ñ",
    10: "¿",
    11: "¡",
    12: "ü",
    13: "Á",
    14: "É",
    15: "Í",
    18: "Ó",
    19: "Ú",
    20: "Ñ",
    21: "Ü",
    22: "«",
    23: "»",
}


def patch_font(data: bytes) -> bytes:
    """Return a copy of pspfont.dat with Spanish codepoints in empty entries."""
    if len(data) % ENTRY_SIZE:
        raise ValueError(f"pspfont.dat size {len(data)} is not a multiple of {ENTRY_SIZE}")
    entries = len(data) // ENTRY_SIZE
    out = bytearray(data)
    for index, char in ES_GLYPHS.items():
        if index >= entries:
            raise ValueError(f"font has only {entries} entries, need index {index}")
        offset = index * ENTRY_SIZE
        current, sjis = struct.unpack_from("<II", out, offset)
        if current == ord(char):
            continue
        if current != EMPTY:
            raise ValueError(
                f"entry {index} is not empty (unicode=0x{current:08X}); refusing to overwrite a real glyph"
            )
        struct.pack_into("<I", out, offset, ord(char))
        # keep sjis field as-is (0xCCCCCCCC); renderer uses the index as byte code
    return bytes(out)


def read_glyph_map(data: bytes) -> dict[int, str]:
    if len(data) % ENTRY_SIZE:
        raise ValueError("pspfont.dat size is not a multiple of 8")
    result = {}
    for index, char in ES_GLYPHS.items():
        offset = index * ENTRY_SIZE
        if offset + ENTRY_SIZE > len(data):
            break
        (uni,) = struct.unpack_from("<I", data, offset)
        if uni == ord(char):
            result[index] = char
    return result


def build_test_iso(iso_path: Path, output: Path) -> dict:
    from archives import append_iso_files
    from formats import Iso9660

    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    iso = Iso9660(str(iso_path))
    original = iso.get(FONT_PATH)
    patched = patch_font(original)
    output.parent.mkdir(parents=True, exist_ok=True)
    append_iso_files(str(iso_path), str(output), {FONT_PATH: patched})
    check = Iso9660(str(output))
    if check.get(FONT_PATH) != patched:
        raise RuntimeError("readback of patched pspfont.dat failed")
    return {"output": str(output), "font_bytes": len(original), "glyphs": len(ES_GLYPHS)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, help="Input ISO (only reads pspfont.dat)")
    parser.add_argument("--output", type=Path, help="New ISO path with patched font")
    parser.add_argument("--check", action="store_true", help="Run a synthetic self-check and exit")
    args = parser.parse_args()
    if args.check:
        # synthetic 32-entry font with the same empty slots
        buf = bytearray(32 * ENTRY_SIZE)
        for i in range(32):
            struct.pack_into("<II", buf, i * ENTRY_SIZE, EMPTY, EMPTY)
        patched = patch_font(bytes(buf))
        got = read_glyph_map(patched)
        assert got == ES_GLYPHS, got
        assert len(patched) == len(buf)
        print(f"OK: {len(ES_GLYPHS)} glyphs mapped (see ES_GLYPHS in tools/psp_font_es.py)")
        return 0
    if not args.iso or not args.output:
        parser.error("--iso and --output are required (or use --check)")
    info = build_test_iso(args.iso, args.output)
    print(f"Created {info['output']} ({info['glyphs']} Spanish glyphs; pspfont.dat {info['font_bytes']} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
