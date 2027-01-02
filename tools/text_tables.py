#!/usr/bin/env python3
"""Read, translate and repack Falcom text tables from data_3rd/text/*._dt.

The table handlers keep all binary data untouched and only replace the
NUL-terminated strings that are referenced by the file's pointer tables.
Currently supported: t_fish._dt (fish descriptions, prompt and fishing lines).
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))
from formats import Iso9660  # noqa: E402

ISO_TABLE_DIR = "PSP_GAME/USRDIR/data_3rd/text/"

PLACE = {
    "á": "~", "é": "`", "í": "|", "ó": "{", "ú": "}", "ü": "\\",
    "ñ": "^", "Á": "&", "É": "+", "Í": "<", "Ó": ">", "Ú": "@",
    "Ü": "$", "Ñ": "=", "¿": "%", "¡": "*",
}
FOLD = {
    "«": '"', "»": '"', "“": '"', "”": '"', "’": "'", "—": "-",
    "–": "-", "─": "-", "―": "-", "‐": "-", "‑": "-", "‒": "-",
    "…": "...", "•": "*", "·": ".", "×": "x", "※": "(!)", "│": "-",
    "┌": "-", "┐": "-", "└": "-", "┘": "-", "■": "-", "△": "T",
    "◆": "-", "○": "O", "☆": "o", "♪": "!", "『": '"', "』": '"',
    "【": "[", "】": "]", "《": '"', "》": '"', "⇒": "=>", "←": "<-",
    "≪": "<<", "≫": ">>", "★": "*", "●": "*", "□": "[]", "▲": "^",
    "◎": "O", "￥": "Y",
}
CTRL = re.compile(r"#[0-9]+[A-Za-z]|\x07.|\x1f..|\x01|\x02|\x03|\x1f=|\x00|\x05|\x04|\x06|\x18")


class TableError(ValueError):
    pass


def require(cond: bool, message: str) -> None:
    if not cond:
        raise TableError(message)


def unescape_controls(text: str) -> str:
    return re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), text)


def control_sequence(text: str) -> list[str]:
    return CTRL.findall(text)


def encode_es_text(value: str) -> bytes:
    """Encode a translation value (JSON-style \\xHH controls included)."""
    text = unescape_controls(value)
    out = bytearray()
    for ch in text:
        if ch == "\x1f":
            raise TableError("unexpected placeholder in table translation")
        if ord(ch) < 128:
            out.append(ord(ch))
            continue
        rep = PLACE.get(ch)
        if rep is None:
            rep = FOLD.get(ch)
        if rep is not None:
            out += rep.encode("ascii")
            continue
        norm = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode("ascii")
        if not norm:
            raise TableError(f"cannot encode character {ch!r} U+{ord(ch):04X}")
        out += norm.encode("ascii")
    if 0 in out:
        raise TableError("NUL byte inside translation value")
    return bytes(out)


def parse_t_fish(data: bytes, table: str = "t_fish._dt") -> dict:
    require(len(data) >= 0x100, "t_fish: file too short")
    # Fish records are 0x3c bytes; each has a u16 description pointer at +0x0c.
    fish_ptr_pos: list[int] = []
    fish_starts: list[int] = []
    pos = 0x0C
    while pos + 2 <= len(data):
        value = struct.unpack_from("<H", data, pos)[0]
        if value < 0xF66 or value >= len(data):
            break
        if fish_starts and value <= fish_starts[-1]:
            break
        fish_ptr_pos.append(pos)
        fish_starts.append(value)
        pos += 0x3C
    require(len(fish_ptr_pos) >= 2, "t_fish: fish pointer table not found")
    require(fish_starts[0] == 0xF66, "t_fish: unexpected description start")

    last_desc_nul = data.find(b"\0", fish_starts[-1])
    require(last_desc_nul > 0, "t_fish: unterminated description")
    descs: list[dict] = []
    i = fish_starts[0]
    while i <= last_desc_nul:
        j = data.find(b"\0", i, last_desc_nul + 1)
        require(j >= 0, "t_fish: description terminator missing")
        raw = data[i:j]
        descs.append({"start": i, "raw": raw, "text": raw.decode("cp932", "replace")})
        i = j + 1
    require(i == last_desc_nul + 1, "t_fish: gap in descriptions")
    require([d["start"] for d in descs] == fish_starts, "t_fish: fish pointers do not match descriptions")

    special_ptr_pos = last_desc_nul + 1
    require(special_ptr_pos + 2 <= len(data), "t_fish: missing prompt pointer")
    special_start = struct.unpack_from("<H", data, special_ptr_pos)[0]
    require(special_start > special_ptr_pos, "t_fish: invalid prompt pointer")
    array_start = special_ptr_pos + 2
    require((special_start - array_start) % 2 == 0, "t_fish: misaligned phrase pointer table")
    array_count = (special_start - array_start) // 2
    require(array_count > 0, "t_fish: empty phrase pointer table")

    region: list[dict] = []
    i = special_start
    while i < len(data):
        j = data.find(b"\0", i)
        require(j >= 0, "t_fish: unterminated prompt/phrase string")
        raw = data[i:j]
        k = j + 1
        while k < len(data) and data[k] == 0:
            k += 1
        gap_len = k - (j + 1)
        region.append({
            "start": i,
            "raw": raw,
            "text": raw.decode("cp932", "replace"),
            "gap_len": gap_len,
        })
        if k >= len(data):
            break
        i = k
    require(len(region) >= 2, "t_fish: prompt/phrase strings not found")
    region_starts = {r["start"]: idx for idx, r in enumerate(region)}
    require(region_starts.get(special_start) == 0, "t_fish: prompt start mismatch")
    array_vals = [struct.unpack_from("<H", data, array_start + 2 * idx)[0] for idx in range(array_count)]
    require(all(v in region_starts and region_starts[v] >= 1 for v in array_vals),
            "t_fish: phrase pointer outside string table")

    entries: list[dict] = []
    for d in descs:
        entries.append({
            "key": f"{table}:{d['start']}",
            "offset": d["start"],
            "kind": "fish_description",
            "text": d["text"],
        })
    for idx, r in enumerate(region):
        kind = "prompt" if idx == 0 else "phrase"
        if r["text"] == "\u3000\x02":
            kind = "spacer"
        entries.append({
            "key": f"{table}:{r['start']}",
            "offset": r["start"],
            "kind": kind,
            "text": r["text"],
        })

    return {
        "table": table,
        "format": "t_fish-v1",
        "entries": entries,
        "layout": {
            "records_end": fish_starts[0],
            "records": data[:fish_starts[0]],
            "fish_ptr_pos": fish_ptr_pos,
            "fish_starts": fish_starts,
            "descs": descs,
            "special_ptr_pos": special_ptr_pos,
            "special_start": special_start,
            "array_start": array_start,
            "array_count": array_count,
            "array_vals": array_vals,
            "region": region,
            "region_starts": region_starts,
        },
    }


def rebuild_t_fish(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_fish: unknown translation keys: {unknown[:5]}")

    table = parsed["table"]
    descs = layout["descs"]
    region = layout["region"]

    def translated_raw(offset: int, original: bytes) -> bytes:
        key = f"{table}:{offset}"
        if key not in translations:
            return original
        return encode_es_text(translations[key])

    # Rebuild fish descriptions after the fixed 0xf66-byte record area.
    records = bytearray(layout["records"])
    desc_blob = bytearray()
    new_desc_starts: list[int] = []
    for d in descs:
        new_desc_starts.append(layout["records_end"] + len(desc_blob))
        desc_blob += translated_raw(d["start"], d["raw"]) + b"\0"
    for pos, start in zip(layout["fish_ptr_pos"], new_desc_starts):
        require(start <= 0xFFFF, "t_fish: description offset overflow")
        struct.pack_into("<H", records, pos, start)

    pointer_block = bytearray(data[layout["special_ptr_pos"]:layout["special_start"]])
    region_base = layout["records_end"] + len(desc_blob) + len(pointer_block)

    region_blob = bytearray()
    new_region_starts: list[int] = []
    for r in region:
        new_region_starts.append(region_base + len(region_blob))
        raw = translated_raw(r["start"], r["raw"])
        region_blob += raw + b"\0" + b"\0" * r["gap_len"]
    require(new_region_starts[0] <= 0xFFFF, "t_fish: prompt offset overflow")
    struct.pack_into("<H", pointer_block, 0, new_region_starts[0])
    for idx, value in enumerate(layout["array_vals"]):
        region_idx = layout["region_starts"][value]
        target = new_region_starts[region_idx]
        require(target <= 0xFFFF, "t_fish: phrase offset overflow")
        struct.pack_into("<H", pointer_block, 2 + 2 * idx, target)

    result = bytes(records) + bytes(desc_blob) + bytes(pointer_block) + bytes(region_blob)
    require(len(result) <= 0xFFFF, "t_fish: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_table(table: str, data: bytes) -> dict:
    if table == "t_fish._dt":
        return parse_t_fish(data, table)
    raise TableError(f"unsupported table: {table}")


def repack_table(table: str, data: bytes, translations: dict[str, str]) -> bytes:
    parsed = parse_table(table, data)
    if table == "t_fish._dt":
        return rebuild_t_fish(data, parsed, translations)
    raise TableError(f"unsupported table: {table}")


def read_table(iso_path: Path, table: str) -> bytes:
    iso = Iso9660(str(iso_path))
    return iso.get(ISO_TABLE_DIR + table)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)

    ex = sub.add_parser("extract", help="Extract table entries to a local JSON inventory")
    ex.add_argument("--iso", required=True, type=Path)
    ex.add_argument("--table", required=True)
    ex.add_argument("--out", required=True, type=Path)

    rp = sub.add_parser("repack", help="Repack translated strings into a ._dt file")
    rp.add_argument("--iso", required=True, type=Path)
    rp.add_argument("--table", required=True)
    rp.add_argument("--json", required=True, type=Path)
    rp.add_argument("--out", required=True, type=Path)

    vr = sub.add_parser("roundtrip", help="Verify byte-identical roundtrip with no translations")
    vr.add_argument("--iso", required=True, type=Path)
    vr.add_argument("--table", required=True)

    args = ap.parse_args()
    data = read_table(args.iso, args.table)
    if args.command == "extract":
        parsed = parse_table(args.table, data)
        payload = {
            "table": args.table,
            "format": parsed["format"],
            "entries": parsed["entries"],
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{args.table}: {len(parsed['entries'])} entries -> {args.out}")
        return 0
    if args.command == "roundtrip":
        rebuilt = repack_table(args.table, data, {})
        if rebuilt != data:
            print(f"{args.table}: roundtrip differs ({len(rebuilt)} vs {len(data)} bytes)", file=sys.stderr)
            return 1
        print(f"{args.table}: roundtrip byte-identical ({len(data)} bytes)")
        return 0
    payload = json.loads(args.json.read_text(encoding="utf-8"))
    if payload.get("file") != args.table:
        raise SystemExit(f"JSON file field {payload.get('file')!r} does not match {args.table!r}")
    rebuilt = repack_table(args.table, data, payload.get("strings", {}))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(rebuilt)
    print(f"{args.table}: repacked {len(payload.get('strings', {}))} strings, {len(data)} -> {len(rebuilt)} bytes -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
