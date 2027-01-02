#!/usr/bin/env python3
"""Read, translate and repack Falcom text tables from data_3rd/text/*._dt.

The table handlers keep all binary data untouched and only replace the
NUL-terminated strings that are referenced by the file's pointer tables.
Currently supported: t_fish._dt, t_cook2._dt, t_ittxt._dt, t_ittxt2._dt, t_magic._dt, t_name._dt, t_world2._dt, t_quest._dt, t_memo._dt, t_chain._dt, t_town._dt, t_title._dt, psele.txt, t_quizNN._dt and t_bookNN._dt.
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
    "ñ": "^", "Á": "&", "É": "<", "Í": ">", "Ó": "@", "Ú": "$",
    "Ü": "U", "Ñ": "'", "¿": "_", "¡": "*",
}
FOLD = {
    "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
    "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U", "Ü": "U", "Ñ": "N",
    "¿": "?", "¡": "!", "、": ",", "。": ".", "「": '"', "」": '"',
    "『": '"', "』": '"', "・": ".", "％": "%", "＋": "+", "！": "!",
    "？": "?", "：": ":", "；": ";", "（": "(", "）": ")", "　": " ",
    "－": "-", "～": "-",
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


def _split_name_prefix(raw: bytes) -> tuple[bytes, str]:
    """Split leading icon/control bytes from a CP932 title."""
    for off in range(len(raw)):
        try:
            text = raw[off:].decode("cp932")
        except UnicodeDecodeError:
            continue
        if text and re.match(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
            return raw[:off], text
    return raw, ""


def parse_t_cook2(data: bytes, table: str = "t_cook2._dt") -> dict:
    require(len(data) >= 4, "t_cook2: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_cook2: invalid first pointer")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(ptrs[0] == first_ptr, "t_cook2: pointer table start mismatch")
    require(all(ptrs[i] < ptrs[i + 1] for i in range(count - 1)), "t_cook2: pointers not increasing")
    require(ptrs[-1] < len(data), "t_cook2: pointer beyond file")

    entries: list[dict] = []
    records: list[dict] = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < count else len(data)
        rec = data[start:end]
        require(rec.endswith(b"\0"), f"t_cook2: record {idx} not NUL-terminated")
        desc_end = len(rec) - 1
        prev_nul = rec.rfind(b"\0", 0, desc_end)
        require(prev_nul >= 0, f"t_cook2: record {idx} lacks second string")
        name_start = rec.rfind(b"\0", 0, prev_nul) + 1
        prefix = rec[:name_start]
        name_raw = rec[name_start:prev_nul]
        desc_raw = rec[prev_nul + 1:desc_end]
        if table == "t_ittxt2._dt":
            name_prefix = name_raw[:4]
            name_text = name_raw[4:].decode("cp932", "replace") if len(name_raw) >= 4 else ""
        else:
            name_prefix, name_text = _split_name_prefix(name_raw)
        desc_text = desc_raw.decode("cp932", "replace")
        rec_meta = {
            "index": idx,
            "start": start,
            "prefix": prefix,
            "name_prefix": name_prefix,
            "name_raw": name_raw,
            "desc_raw": desc_raw,
        }
        if name_text and re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", name_text):
            key = f"{table}:r{idx}:name"
            rec_meta["name_key"] = key
            entries.append({"key": key, "offset": start, "kind": "name", "text": name_text})
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", desc_text):
            key = f"{table}:r{idx}:desc"
            rec_meta["desc_key"] = key
            entries.append({"key": key, "offset": start, "kind": "description", "text": desc_text})
        records.append(rec_meta)

    return {
        "table": table,
        "format": "t_cook2-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_cook2(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_cook2: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_cook2: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        name_raw = rec["name_raw"]
        desc_raw = rec["desc_raw"]
        if "name_key" in rec and rec["name_key"] in translations:
            name_raw = rec["name_prefix"] + encode_es_text(translations[rec["name_key"]])
        if "desc_key" in rec and rec["desc_key"] in translations:
            desc_raw = encode_es_text(translations[rec["desc_key"]])
        body += rec["prefix"] + name_raw + b"\0" + desc_raw + b"\0"
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_cook2: rebuilt file exceeds 16-bit pointer range")
    return result



def parse_t_ittxt(data: bytes, table: str = "t_ittxt._dt") -> dict:
    """Item table: top-level u16 pointer table to records.

    Each record is: 4-byte raw prefix/ID + u16 name_offset + u16 desc_offset
    + NUL-terminated name + NUL-terminated description.  All offsets are
    absolute u16 values from the start of the file.
    """
    require(len(data) >= 4, "t_ittxt: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_ittxt: invalid first pointer")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(p >= first_ptr and p + 8 <= len(data) for p in ptrs), "t_ittxt: record pointer out of range")
    require(len(set(ptrs)) == count, "t_ittxt: duplicate record pointers")

    order = sorted(range(count), key=lambda i: ptrs[i])
    records: list[dict] = []
    entries: list[dict] = []
    for k, idx in enumerate(order):
        start = ptrs[idx]
        end = ptrs[order[k + 1]] if k + 1 < count else len(data)
        require(start + 8 <= end, f"t_ittxt: record {idx} too short")
        prefix = data[start:start + 4]
        name_off, desc_off = struct.unpack_from("<HH", data, start + 4)
        require(name_off >= start + 8 and desc_off >= start + 8 and name_off < end and desc_off < end,
                f"t_ittxt: record {idx} string pointer outside record")
        name_end = data.find(b"\0", name_off, end)
        desc_end = data.find(b"\0", desc_off, end)
        require(name_end >= 0 and desc_end >= 0, f"t_ittxt: record {idx} unterminated string")
        name_raw = data[name_off:name_end]
        desc_raw = data[desc_off:desc_end]
        name_text = name_raw.decode("cp932", "replace")
        desc_text = desc_raw.decode("cp932", "replace")
        rec_meta = {
            "index": idx,
            "start": start,
            "end": end,
            "prefix": prefix,
            "name_off": name_off,
            "desc_off": desc_off,
            "name_raw": name_raw,
            "desc_raw": desc_raw,
        }
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", name_text):
            key = f"{table}:r{idx}:name"
            rec_meta["name_key"] = key
            entries.append({"key": key, "offset": start, "kind": "name", "text": name_text})
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", desc_text):
            key = f"{table}:r{idx}:desc"
            rec_meta["desc_key"] = key
            entries.append({"key": key, "offset": start, "kind": "description", "text": desc_text})
        records.append(rec_meta)

    return {
        "table": table,
        "format": "t_ittxt-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_ittxt(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_ittxt: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_ittxt: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        name_raw = rec["name_raw"]
        desc_raw = rec["desc_raw"]
        if "name_key" in rec and rec["name_key"] in translations:
            name_raw = encode_es_text(translations[rec["name_key"]])
        if "desc_key" in rec and rec["desc_key"] in translations:
            desc_raw = encode_es_text(translations[rec["desc_key"]])
        name_off = start + 8
        desc_off = name_off + len(name_raw) + 1
        require(name_off <= 0xFFFF and desc_off <= 0xFFFF, "t_ittxt: string offset overflow")
        body += rec["prefix"] + struct.pack("<HH", name_off, desc_off) + name_raw + b"\0" + desc_raw + b"\0"
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_ittxt: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_magic(data: bytes, table: str = "t_magic._dt") -> dict:
    """Arts/spell table: top-level u16 pointer table to fixed-header records.

    Each record has a 0x20-byte binary header; at +0x1c and +0x1e there are
    absolute u16 offsets to the NUL-terminated name and description strings,
    which start at +0x20.  All record bytes before the strings are kept raw.
    """
    require(len(data) >= 4, "t_magic: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_magic: invalid first pointer")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(p >= first_ptr and p + 0x20 <= len(data) for p in ptrs), "t_magic: record pointer out of range")
    require(len(set(ptrs)) == count, "t_magic: duplicate record pointers")

    order = sorted(range(count), key=lambda i: ptrs[i])
    records: list[dict] = []
    entries: list[dict] = []
    for k, idx in enumerate(order):
        start = ptrs[idx]
        end = ptrs[order[k + 1]] if k + 1 < count else len(data)
        require(start + 0x20 <= end, f"t_magic: record {idx} too short")
        header = data[start:start + 0x20]
        name_off, desc_off = struct.unpack_from("<HH", header, 0x1c)
        require(start + 0x20 <= name_off < end and start + 0x20 <= desc_off < end,
                f"t_magic: record {idx} string pointer outside record")
        name_end = data.find(b"\0", name_off, end)
        desc_end = data.find(b"\0", desc_off, end)
        require(name_end >= 0 and desc_end >= 0, f"t_magic: record {idx} unterminated string")
        require(name_off == start + 0x20 and desc_off == name_end + 1 and desc_end + 1 == end,
                f"t_magic: record {idx} unexpected layout")
        name_raw = data[name_off:name_end]
        desc_raw = data[desc_off:desc_end]
        name_text = name_raw.decode("cp932", "replace")
        desc_text = desc_raw.decode("cp932", "replace")
        rec_meta = {
            "index": idx,
            "start": start,
            "end": end,
            "header": header,
            "name_raw": name_raw,
            "desc_raw": desc_raw,
        }
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", name_text):
            key = f"{table}:r{idx}:name"
            rec_meta["name_key"] = key
            entries.append({"key": key, "offset": start, "kind": "name", "text": name_text})
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", desc_text):
            key = f"{table}:r{idx}:desc"
            rec_meta["desc_key"] = key
            entries.append({"key": key, "offset": start, "kind": "description", "text": desc_text})
        records.append(rec_meta)

    return {
        "table": table,
        "format": "t_magic-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_magic(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_magic: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_magic: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        name_raw = rec["name_raw"]
        desc_raw = rec["desc_raw"]
        if "name_key" in rec and rec["name_key"] in translations:
            name_raw = encode_es_text(translations[rec["name_key"]])
        if "desc_key" in rec and rec["desc_key"] in translations:
            desc_raw = encode_es_text(translations[rec["desc_key"]])
        rec_header = bytearray(rec["header"])
        name_off = start + 0x20
        desc_off = name_off + len(name_raw) + 1
        require(name_off <= 0xFFFF and desc_off <= 0xFFFF, "t_magic: string offset overflow")
        struct.pack_into("<HH", rec_header, 0x1c, name_off, desc_off)
        body += bytes(rec_header) + name_raw + b"\0" + desc_raw + b"\0"
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_magic: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_ittxt2(data: bytes, table: str = "t_ittxt2._dt") -> dict:
    """Equipment table with fixed 8-byte record header.

    Layout: top-level u16 pointer table to records; each record is
    4-byte item ID + 4-byte raw control/icon prefix (may contain NUL bytes)
    + NUL-terminated name + NUL-terminated description.  The 8-byte header is
    kept raw and only the visible CP932 strings are translated.
    """
    require(len(data) >= 4, "t_ittxt2: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_ittxt2: invalid first pointer")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(p >= first_ptr and p + 8 <= len(data) for p in ptrs), "t_ittxt2: record pointer out of range")
    require(len(set(ptrs)) == count, "t_ittxt2: duplicate record pointers")

    order = sorted(range(count), key=lambda i: ptrs[i])
    records: list[dict] = []
    entries: list[dict] = []
    for k, idx in enumerate(order):
        start = ptrs[idx]
        end = ptrs[order[k + 1]] if k + 1 < count else len(data)
        require(start + 8 <= end, f"t_ittxt2: record {idx} too short")
        header = data[start:start + 8]
        name_off = start + 8
        name_end = data.find(b"\0", name_off, end)
        require(name_end >= 0, f"t_ittxt2: record {idx} unterminated name")
        desc_off = name_end + 1
        desc_end = data.find(b"\0", desc_off, end)
        require(desc_end >= 0, f"t_ittxt2: record {idx} unterminated description")
        require(desc_end + 1 == end, f"t_ittxt2: record {idx} unexpected trailing bytes")
        name_raw = data[name_off:name_end]
        desc_raw = data[desc_off:desc_end]
        name_text = name_raw.decode("cp932", "replace")
        desc_text = desc_raw.decode("cp932", "replace")
        rec_meta = {
            "index": idx,
            "start": start,
            "end": end,
            "header": header,
            "name_raw": name_raw,
            "desc_raw": desc_raw,
        }
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", name_text):
            key = f"{table}:r{idx}:name"
            rec_meta["name_key"] = key
            entries.append({"key": key, "offset": start, "kind": "name", "text": name_text})
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", desc_text):
            key = f"{table}:r{idx}:desc"
            rec_meta["desc_key"] = key
            entries.append({"key": key, "offset": start, "kind": "description", "text": desc_text})
        records.append(rec_meta)

    return {
        "table": table,
        "format": "t_ittxt2-v2",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_ittxt2(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_ittxt2: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_ittxt2: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        name_raw = rec["name_raw"]
        desc_raw = rec["desc_raw"]
        if "name_key" in rec and rec["name_key"] in translations:
            name_raw = encode_es_text(translations[rec["name_key"]])
        if "desc_key" in rec and rec["desc_key"] in translations:
            desc_raw = encode_es_text(translations[rec["desc_key"]])
        body += rec["header"] + name_raw + b"\0" + desc_raw + b"\0"
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_ittxt2: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_name(data: bytes, table: str = "t_name._dt") -> dict:
    """Character/display name table.

    The top-level u16 table has 116 entries and the first pointer equals the
    header size (0xe8).  Block 0 is a 2-byte alias pointer to a subrecord.
    Blocks 1..115 contain one or more subrecords: 0x20-byte raw header +
    2-byte raw name ID (may contain NUL) + NUL-terminated CP932 display name.
    """
    require(len(data) >= 4, "t_name: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 4 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_name: invalid header size")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(ptrs[0] == first_ptr, "t_name: first pointer mismatch")
    require(all(ptrs[i] < ptrs[i + 1] for i in range(count - 1)), "t_name: pointers not increasing")
    require(ptrs[-1] < len(data), "t_name: pointer beyond file")
    require(ptrs[1] - ptrs[0] == 2, "t_name: unexpected block 0 size")

    blocks: list[dict] = []
    entries: list[dict] = []
    sub_offsets: dict[int, int] = {}
    for idx in range(count):
        start = ptrs[idx]
        end = ptrs[idx + 1] if idx + 1 < count else len(data)
        if idx == 0:
            blocks.append({"index": 0, "start": start, "end": end, "alias": struct.unpack_from("<H", data, start)[0]})
            continue
        subs: list[dict] = []
        pos = start
        while pos < end:
            require(pos + 0x22 <= end, f"t_name: block {idx} truncated subrecord")
            header = data[pos:pos + 0x20]
            sid = data[pos + 0x20:pos + 0x22]
            name_start = pos + 0x22
            name_end = data.find(b"\0", name_start, end)
            require(name_end >= 0, f"t_name: block {idx} unterminated name")
            raw = data[name_start:name_end]
            text = raw.decode("cp932", "replace")
            sub = {"start": pos, "header": header, "sid": sid, "raw": raw}
            if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
                key = f"{table}:{pos}"
                sub["key"] = key
                sub_offsets[pos] = len(entries)
                entries.append({"key": key, "offset": pos, "kind": "name", "text": text})
            subs.append(sub)
            pos = name_end + 1
        require(pos == end, f"t_name: block {idx} does not end on subrecord boundary")
        blocks.append({"index": idx, "start": start, "end": end, "subs": subs})

    require(blocks[0]["alias"] in {s["start"] for b in blocks[1:] for s in b["subs"]},
            "t_name: block 0 alias target not found")

    return {
        "table": table,
        "format": "t_name-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "blocks": blocks,
            "block0_alias": blocks[0]["alias"],
        },
    }


def rebuild_t_name(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_name: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray(b"\0\0")  # block 0 placeholder
    new_offsets: dict[int, int] = {}
    base = layout["header_end"]
    for block in layout["blocks"]:
        idx = block["index"]
        if idx == 0:
            continue
        new_block_start = base + len(body)
        require(new_block_start <= 0xFFFF, "t_name: block offset overflow")
        require(block["start"] == (block["subs"][0]["start"] if block["subs"] else block["start"]), "t_name: inconsistent block")
        struct.pack_into("<H", header, 2 * idx, new_block_start)
        # block start equals first subrecord start in parsed original
        for sub in block["subs"]:
            new_sub_start = base + len(body)
            require(new_sub_start <= 0xFFFF, "t_name: subrecord offset overflow")
            new_offsets[sub["start"]] = new_sub_start
            raw = sub["raw"]
            if "key" in sub and sub["key"] in translations:
                raw = encode_es_text(translations[sub["key"]])
            body += sub["header"] + sub["sid"] + raw + b"\0"
    alias_new = new_offsets[layout["block0_alias"]]
    require(alias_new <= 0xFFFF, "t_name: alias offset overflow")
    struct.pack_into("<H", body, 0, alias_new)
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_name: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_shop(data: bytes, table: str = "t_shop._dt") -> dict:
    """Shop/location name table.

    Header: u16 pointer table of `first_ptr // 2` entries (first pointer equals
    the header size, 0x68; unused slots are 0). Each record is:
    14 raw header bytes + u16 data_ptr + u16 name_ptr + NUL-terminated CP932
    name + optional raw u16 token array. `name_ptr` points at the name string
    and `data_ptr` points to the first token right after the terminating NUL.
    Records are addressed by pointer value (not necessarily sorted by id).
    """
    require(len(data) >= 4, "t_shop: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 4 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_shop: invalid header size")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(ptrs[0] == first_ptr, "t_shop: first pointer mismatch")
    require(all(v == 0 or first_ptr <= v < len(data) for v in ptrs),
            "t_shop: pointer out of range")
    starts = sorted(set(v for v in ptrs if v))
    require(starts and starts[0] == first_ptr, "t_shop: invalid first record")
    records: list[dict] = []
    entries: list[dict] = []
    for start, end in zip(starts, starts[1:] + [len(data)]):
        require(end - start >= 18, f"t_shop: record at {start:#x} too short")
        data_ptr, name_ptr = struct.unpack_from("<HH", data, start + 14)
        require(start + 18 <= name_ptr < end, f"t_shop: bad name pointer at {start:#x}")
        nul = data.find(b"\0", name_ptr, end)
        require(nul >= 0, f"t_shop: unterminated name at {start:#x}")
        require(data_ptr == nul + 1, f"t_shop: data pointer mismatch at {start:#x}")
        raw_name = data[name_ptr:nul]
        text = raw_name.decode("cp932", "replace")
        rec = {
            "start": start,
            "header": data[start:start + 14],
            "raw_name": raw_name,
            "tokens": data[data_ptr:end],
        }
        if text.strip():
            key = f"{table}:r{len(records)}:name"
            rec["key"] = key
            entries.append({"key": key, "offset": name_ptr, "kind": "name", "text": text})
        records.append(rec)
    require(entries, "t_shop: no names found")
    return {
        "table": table,
        "format": "t_shop-v1",
        "entries": entries,
        "layout": {"header_end": first_ptr, "header": data[:first_ptr], "ptrs": ptrs, "records": records},
    }


def rebuild_t_shop(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_shop: unknown translation keys: {unknown[:5]}")
    header = bytearray(layout["header"])
    ptrs = list(layout["ptrs"])
    body = bytearray()
    base = layout["header_end"]
    for rec in layout["records"]:
        new_start = base + len(body)
        require(new_start <= 0xFFFF, "t_shop: record offset overflow")
        for idx, val in enumerate(ptrs):
            if val == rec["start"]:
                struct.pack_into("<H", header, 2 * idx, new_start)
        raw = rec["raw_name"]
        if "key" in rec and rec["key"] in translations:
            raw = encode_es_text(translations[rec["key"]])
        name_ptr = new_start + 18
        data_ptr = name_ptr + len(raw) + 1
        require(data_ptr <= 0xFFFF, "t_shop: data pointer overflow")
        body += rec["header"] + struct.pack("<HH", data_ptr, name_ptr) + raw + b"\0" + rec["tokens"]
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_shop: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_world2(data: bytes, table: str = "t_world2._dt") -> dict:
    """World-map place names.

    Header: top-level u16 pointer table (first pointer = header size).
    Each record: 8-byte raw header (ID + map coordinates/flags) + CP932 name
    terminated by NUL + one extra NUL padding byte.
    """
    require(len(data) >= 4, "t_world2: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_world2: invalid header size")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(ptrs[i] < ptrs[i + 1] for i in range(count - 1)), "t_world2: pointers not increasing")
    require(ptrs[0] == first_ptr and ptrs[-1] < len(data), "t_world2: pointer table mismatch")

    records: list[dict] = []
    entries: list[dict] = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < count else len(data)
        require(start + 8 <= end, f"t_world2: record {idx} too short")
        header = data[start:start + 8]
        name_start = start + 8
        name_end = data.find(b"\0", name_start, end)
        require(name_end >= 0, f"t_world2: record {idx} unterminated name")
        require(end - (name_end + 1) == 1 and data[name_end + 1] == 0,
                f"t_world2: record {idx} unexpected padding")
        raw = data[name_start:name_end]
        text = raw.decode("cp932", "replace")
        rec = {"index": idx, "start": start, "end": end, "header": header, "raw": raw}
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
            key = f"{table}:{start}"
            rec["key"] = key
            entries.append({"key": key, "offset": start, "kind": "place_name", "text": text})
        records.append(rec)

    return {
        "table": table,
        "format": "t_world2-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_world2(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_world2: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_world2: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        raw = rec["raw"]
        if "key" in rec and rec["key"] in translations:
            raw = encode_es_text(translations[rec["key"]])
        body += rec["header"] + raw + b"\0\0"
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_world2: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_quest(data: bytes, table: str = "t_quest._dt") -> dict:
    """Quest/door index records.

    Top-level u16 pointer table to records.  Each record: 0x12-byte raw header
    + 18 absolute u16 pointers to text fragments/strings stored after the
    table.  Most targets are NUL-terminated CP932 strings; some are short raw
    prefix fragments without NUL (e.g. a leading space shared with the next
    string).  Rebuilding preserves fragment order and updates every pointer.
    """
    require(len(data) >= 4, "t_quest: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_quest: invalid first pointer")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(ptrs[i] < ptrs[i + 1] for i in range(count - 1)), "t_quest: pointers not increasing")
    require(ptrs[0] == first_ptr and ptrs[-1] < len(data), "t_quest: pointer table mismatch")

    records: list[dict] = []
    entries: list[dict] = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < count else len(data)
        require(start + 0x36 <= end, f"t_quest: record {idx} too short")
        header = data[start:start + 0x12]
        slots = [struct.unpack_from("<H", data, start + 0x12 + 2 * j)[0] for j in range(18)]
        require(all(start + 0x36 <= v < end for v in slots), f"t_quest: record {idx} slot out of range")
        targets = sorted(set(slots))
        require(targets[0] == start + 0x36, f"t_quest: record {idx} unexpected text start")
        atoms: list[dict] = []
        for k, t in enumerate(targets):
            nt = targets[k + 1] if k + 1 < len(targets) else end
            seg = data[t:nt]
            if seg.endswith(b"\0"):
                raw = seg[:-1]
                text = raw.decode("cp932", "replace")
                atom = {"start": t, "raw": raw, "terminated": True}
                if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
                    key = f"{table}:{t}"
                    atom["key"] = key
                    entries.append({"key": key, "offset": t, "kind": "text", "text": text})
            else:
                require(b"\0" not in seg, f"t_quest: record {idx} malformed fragment")
                atom = {"start": t, "raw": seg, "terminated": False}
            atoms.append(atom)
        records.append({
            "index": idx,
            "start": start,
            "end": end,
            "header": header,
            "slots": slots,
            "atoms": atoms,
        })

    return {
        "table": table,
        "format": "t_quest-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_quest(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_quest: unknown translation keys: {unknown[:5]}")

    outer = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        new_start = layout["header_end"] + len(body)
        require(new_start <= 0xFFFF, "t_quest: record offset overflow")
        struct.pack_into("<H", outer, 2 * rec["index"], new_start)
        rec_body = bytearray(rec["header"]) + bytearray(0x24)
        base = new_start + 0x12 + 0x24
        new_starts: dict[int, int] = {}
        atom_blob = bytearray()
        for atom in rec["atoms"]:
            new_t = base + len(atom_blob)
            require(new_t <= 0xFFFF, "t_quest: text offset overflow")
            new_starts[atom["start"]] = new_t
            if atom["terminated"]:
                raw = atom["raw"]
                if "key" in atom and atom["key"] in translations:
                    raw = encode_es_text(translations[atom["key"]])
                atom_blob += raw + b"\0"
            else:
                atom_blob += atom["raw"]
        require(base + len(atom_blob) <= 0xFFFF, "t_quest: record text overflow")
        for j, old_ptr in enumerate(rec["slots"]):
            struct.pack_into("<H", rec_body, 0x12 + 2 * j, new_starts[old_ptr])
        body += rec_body + atom_blob
    result = bytes(outer) + bytes(body)
    require(len(result) <= 0xFFFF, "t_quest: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_memo(data: bytes, table: str = "t_memo._dt") -> dict:
    """Menu/battle log labels and fixed memo entries.

    Header: top-level u16 pointer table (first pointer = header size).
    Each record: 6-byte raw header + NUL-terminated CP932 label.
    """
    require(len(data) >= 4, "t_memo: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_memo: invalid header size")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(ptrs[i] < ptrs[i + 1] for i in range(count - 1)), "t_memo: pointers not increasing")
    require(ptrs[0] == first_ptr and ptrs[-1] < len(data), "t_memo: pointer table mismatch")

    records: list[dict] = []
    entries: list[dict] = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < count else len(data)
        require(start + 6 <= end, f"t_memo: record {idx} too short")
        header = data[start:start + 6]
        str_start = start + 6
        str_end = data.find(b"\0", str_start, end)
        require(str_end >= 0 and str_end + 1 == end, f"t_memo: record {idx} malformed string")
        raw = data[str_start:str_end]
        text = raw.decode("cp932", "replace")
        rec = {"index": idx, "start": start, "end": end, "header": header, "raw": raw}
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
            key = f"{table}:{start}"
            rec["key"] = key
            entries.append({"key": key, "offset": start, "kind": "label", "text": text})
        records.append(rec)

    return {
        "table": table,
        "format": "t_memo-v1",
        "entries": entries,
        "layout": {
            "header_end": first_ptr,
            "header": data[:first_ptr],
            "records": records,
        },
    }


def rebuild_t_memo(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_memo: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_memo: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        raw = rec["raw"]
        if "key" in rec and rec["key"] in translations:
            raw = encode_es_text(translations[rec["key"]])
        body += rec["header"] + raw + b"\0"
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_memo: rebuilt file exceeds 16-bit pointer range")
    return result


def _parse_chain_block(data: bytes, start: int, end: int) -> list[dict]:
    recs: list[dict] = []
    pos = start
    while pos < end:
        require(pos + 8 <= end, "t_chain: truncated record")
        header = data[pos:pos + 8]
        str_start = pos + 8
        str_end = data.find(b"\0", str_start, end)
        require(str_end >= 0, "t_chain: unterminated string")
        raw = data[str_start:str_end]
        recs.append({
            "start": pos,
            "end": str_end + 1,
            "header": header,
            "raw": raw,
            "text": raw.decode("cp932", "replace"),
        })
        pos = str_end + 1
    require(pos == end, "t_chain: block does not end on record boundary")
    return recs


def parse_t_chain(data: bytes, table: str = "t_chain._dt") -> dict:
    """Battle/chain voice phrases.

    Layout: 0x38-byte header, then 40 u64 pointers (0x38..0x178), 40 records
    (8-byte raw header + NUL string), a second table of 20 u16 pointers
    (address stored in header u16 at offset 6), and 20 further records.
    """
    require(len(data) >= 0x178, "t_chain: file too short")
    table1_start = struct.unpack_from("<H", data, 4)[0]
    require(table1_start == 0x38, "t_chain: unexpected table1 offset")
    table2_start = struct.unpack_from("<H", data, 6)[0]
    require(0x178 <= table2_start < len(data), "t_chain: invalid table2 offset")
    t1 = [struct.unpack_from("<II", data, table1_start + 8 * i) for i in range(40)]
    require(all(hi == 0 for _, hi in t1), "t_chain: unexpected high pointer bits")
    ptr1 = [lo for lo, _ in t1]
    first2 = struct.unpack_from("<H", data, table2_start)[0]
    require((first2 - table2_start) % 2 == 0, "t_chain: misaligned table2")
    count2 = (first2 - table2_start) // 2
    ptr2 = [struct.unpack_from("<H", data, table2_start + 2 * i)[0] for i in range(count2)]
    require(ptr1[0] == 0x178, "t_chain: block1 start mismatch")
    block1 = _parse_chain_block(data, 0x178, table2_start)
    block2 = _parse_chain_block(data, first2, len(data))
    require(len(block1) == 40 and len(block2) == count2, "t_chain: record count mismatch")
    require(set(ptr1) == {r["start"] for r in block1}, "t_chain: table1 does not match block1")
    require(set(ptr2) == {r["start"] for r in block2}, "t_chain: table2 does not match block2")

    entries: list[dict] = []
    for block in (block1, block2):
        for rec in block:
            if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", rec["text"]):
                key = f"{table}:{rec['start']}"
                rec["key"] = key
                entries.append({"key": key, "offset": rec["start"], "kind": "phrase", "text": rec["text"]})

    return {
        "table": table,
        "format": "t_chain-v1",
        "entries": entries,
        "layout": {
            "header": data[:0x38],
            "table1_start": table1_start,
            "table2_start": table2_start,
            "ptr1": ptr1,
            "ptr2": ptr2,
            "block1": block1,
            "block2": block2,
        },
    }


def rebuild_t_chain(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_chain: unknown translation keys: {unknown[:5]}")

    def emit_block(block: list[dict], start: int, body: bytearray) -> dict[int, int]:
        mapping: dict[int, int] = {}
        for rec in block:
            new_start = start + len(body)
            require(new_start <= 0xFFFF, "t_chain: record offset overflow")
            mapping[rec["start"]] = new_start
            raw = rec["raw"]
            if "key" in rec and rec["key"] in translations:
                raw = encode_es_text(translations[rec["key"]])
            body += rec["header"] + raw + b"\0"
        return mapping

    body1 = bytearray()
    map1 = emit_block(layout["block1"], layout["table1_start"] + 40 * 8, body1)
    new_table1_start = layout["table1_start"]
    new_table2_start = new_table1_start + 40 * 8 + len(body1)
    require(new_table2_start <= 0xFFFF, "t_chain: table2 offset overflow")
    body2 = bytearray()
    map2 = emit_block(layout["block2"], new_table2_start + len(layout["block2"]) * 2, body2)
    require(new_table2_start + len(layout["block2"]) * 2 + len(body2) <= 0xFFFF, "t_chain: file overflow")

    header = bytearray(layout["header"])
    struct.pack_into("<H", header, 6, new_table2_start)
    table1 = bytearray()
    for old_ptr in layout["ptr1"]:
        table1 += struct.pack("<II", map1[old_ptr], 0)
    table2 = bytearray()
    for old_ptr in layout["ptr2"]:
        table2 += struct.pack("<H", map2[old_ptr])
    result = bytes(header) + bytes(table1) + bytes(body1) + bytes(table2) + bytes(body2)
    require(len(result) <= 0xFFFF, "t_chain: rebuilt file exceeds 16-bit pointer range")
    return result


def _parse_town_block(data: bytes, targets: list[int], end: int) -> list[dict]:
    starts = sorted(set(targets))
    atoms: list[dict] = []
    for i, t in enumerate(starts):
        nt = starts[i + 1] if i + 1 < len(starts) else end
        require(t < nt <= len(data), "t_town: invalid string bounds")
        nul = data.find(b"\0", t, nt)
        require(nul >= 0, "t_town: unterminated string")
        raw = data[t:nul]
        gap = data[nul + 1:nt]
        atoms.append({"start": t, "raw": raw, "gap": gap, "text": raw.decode("cp932", "replace")})
    return atoms


def parse_t_town(data: bytes, table: str = "t_town._dt") -> dict:
    """City/town location labels.

    Header: top-level u16 pointer table (0..0x1c2); pointer 0 points to a
    226-entry u16 subtable (0x1c2..0x386).  After that come block 1 strings
    (224 targets from the top table) and block 2 strings (226 targets from the
    subtable).  Each string is NUL-terminated and followed by raw gap/padding
    bytes up to the next string target; gap bytes are preserved verbatim.
    """
    require(len(data) >= 0x386, "t_town: file too short")
    header_end = struct.unpack_from("<H", data, 0)[0]
    require(header_end >= 2 and header_end % 2 == 0, "t_town: invalid header size")
    top_count = header_end // 2
    top = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(top_count)]
    sub_start = top[0]
    require(sub_start == header_end, "t_town: subtable offset mismatch")
    block1_start = 0x386
    require(block1_start > sub_start, "t_town: invalid blocks")
    sub_count = (block1_start - sub_start) // 2
    sub = [struct.unpack_from("<H", data, sub_start + 2 * i)[0] for i in range(sub_count)]
    block1_targets = top[1:]
    require(all(block1_start <= t < len(data) for t in block1_targets), "t_town: block1 target out of range")
    require(all(block1_start <= t < len(data) for t in sub), "t_town: block2 target out of range")
    block2_start = min(sub)
    block1 = _parse_town_block(data, block1_targets, block2_start)
    block2 = _parse_town_block(data, sub, len(data))

    entries: list[dict] = []
    for block in (block1, block2):
        for atom in block:
            if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", atom["text"]):
                key = f"{table}:{atom['start']}"
                atom["key"] = key
                entries.append({"key": key, "offset": atom["start"], "kind": "place_label", "text": atom["text"]})

    return {
        "table": table,
        "format": "t_town-v1",
        "entries": entries,
        "layout": {
            "header": data[:header_end],
            "top": top,
            "subtable": bytearray(data[sub_start:block1_start]),
            "sub_start": sub_start,
            "block1": block1,
            "block2": block2,
        },
    }


def rebuild_t_town(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_town: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    subtable = bytearray(layout["subtable"])
    block1_start = layout["sub_start"] + len(subtable)

    def emit(block: list[dict], start: int) -> tuple[bytearray, dict[int, int]]:
        blob = bytearray()
        mapping: dict[int, int] = {}
        for atom in block:
            new_start = start + len(blob)
            require(new_start <= 0xFFFF, "t_town: offset overflow")
            mapping[atom["start"]] = new_start
            raw = atom["raw"]
            if "key" in atom and atom["key"] in translations:
                raw = encode_es_text(translations[atom["key"]])
            blob += raw + b"\0" + atom["gap"]
        return blob, mapping

    blob1, map1 = emit(layout["block1"], block1_start)
    for idx in range(1, len(layout["top"])):
        struct.pack_into("<H", header, 2 * idx, map1[layout["top"][idx]])
    block2_start = block1_start + len(blob1)
    blob2, map2 = emit(layout["block2"], block2_start)
    for idx, old in enumerate(layout["top"]):
        if idx == 0:
            continue
    # rebuild subtable entries preserving original order
    sub_count = len(subtable) // 2
    # original target order is the order stored in the subtable; decode from parsed atoms by original positions
    old_sub_values = [struct.unpack_from("<H", layout["subtable"], 2 * i)[0] for i in range(sub_count)]
    for i, old_target in enumerate(old_sub_values):
        struct.pack_into("<H", subtable, 2 * i, map2[old_target])
    result = bytes(header) + bytes(subtable) + bytes(blob1) + bytes(blob2)
    require(len(result) <= 0xFFFF, "t_town: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_t_title(data: bytes, table: str = "t_title._dt") -> dict:
    """Chapter/title strings in four pointer-table sections.

    Header: four u16 offsets to sections 1..4.  Each section is a u16 pointer
    table followed by contiguous NUL-terminated CP932 strings; pointers are
    absolute file offsets.
    """
    require(len(data) >= 8, "t_title: file too short")
    starts = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(4)]
    require(starts[0] == 8 and all(starts[i] < starts[i + 1] for i in range(3)), "t_title: invalid section offsets")
    sections: list[dict] = []
    entries: list[dict] = []
    for si, start in enumerate(starts):
        end = starts[si + 1] if si + 1 < 4 else len(data)
        require(start + 2 <= end, f"t_title: section {si + 1} too short")
        first_ptr = struct.unpack_from("<H", data, start)[0]
        require(first_ptr >= start + 2 and (first_ptr - start) % 2 == 0 and first_ptr <= end,
                f"t_title: section {si + 1} bad pointer table")
        count = (first_ptr - start) // 2
        ptrs = [struct.unpack_from("<H", data, start + 2 * i)[0] for i in range(count)]
        require(all(first_ptr <= p < end for p in ptrs), f"t_title: section {si + 1} pointer out of range")
        atoms: list[dict] = []
        pos = first_ptr
        target_seen: list[int] = []
        for p in sorted(set(ptrs)):
            require(p == pos, f"t_title: section {si + 1} gap/overlap at {p:#x}")
            nul = data.find(b"\0", p, end)
            require(nul >= 0, f"t_title: section {si + 1} unterminated string")
            raw = data[p:nul]
            text = raw.decode("cp932", "replace")
            atom = {"start": p, "raw": raw, "text": text}
            if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
                key = f"{table}:{p}"
                atom["key"] = key
                entries.append({"key": key, "offset": p, "kind": "title", "text": text})
            atoms.append(atom)
            pos = nul + 1
        require(pos == end, f"t_title: section {si + 1} trailing bytes")
        sections.append({"index": si, "start": start, "end": end, "ptrs": ptrs, "atoms": atoms})

    return {
        "table": table,
        "format": "t_title-v1",
        "entries": entries,
        "layout": {"header": data[:8], "sections": sections},
    }


def rebuild_t_title(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_title: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for sec in layout["sections"]:
        new_start = len(header) + len(body)
        require(new_start <= 0xFFFF, "t_title: section offset overflow")
        struct.pack_into("<H", header, 2 * sec["index"], new_start)
        table_len = 2 * len(sec["ptrs"])
        table = bytearray(table_len)
        atom_blob = bytearray()
        mapping: dict[int, int] = {}
        for atom in sec["atoms"]:
            mapping[atom["start"]] = new_start + table_len + len(atom_blob)
            raw = atom["raw"]
            if "key" in atom and atom["key"] in translations:
                raw = encode_es_text(translations[atom["key"]])
            atom_blob += raw + b"\0"
        for i, p in enumerate(sec["ptrs"]):
            struct.pack_into("<H", table, 2 * i, mapping[p])
        body += table + atom_blob
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_title: rebuilt file exceeds 16-bit pointer range")
    return result


def parse_psele(data: bytes, table: str = "psele.txt") -> dict:
    """Plain CP932 text table with CRLF-separated character descriptions."""
    require(data.endswith(b"\r\n"), "psele: expected final CRLF")
    text = data.decode("cp932")
    raw_lines = text.split("\r\n")
    require(raw_lines and raw_lines[-1] == "", "psele: expected trailing empty split")
    lines = raw_lines[:-1]
    entries: list[dict] = []
    layout_lines: list[dict] = []
    for idx, line in enumerate(lines):
        key = f"{table}:{idx}"
        layout_lines.append({"index": idx, "text": line, "key": key})
        if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", line):
            entries.append({"key": key, "offset": idx, "kind": "description", "text": line})
    return {
        "table": table,
        "format": "psele-v1",
        "entries": entries,
        "layout": {"lines": layout_lines},
    }


def rebuild_psele(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"psele: unknown translation keys: {unknown[:5]}")
    out_lines: list[bytes] = []
    for line in layout["lines"]:
        if line["key"] in translations:
            raw = translations[line["key"]]
            require("\r" not in raw and "\n" not in raw, "psele: newline inside line translation")
            out_lines.append(encode_es_text(raw))
        else:
            out_lines.append(line["text"].encode("cp932"))
    result = b"\r\n".join(out_lines) + b"\r\n"
    return result


def parse_t_quiz(data: bytes, table: str) -> dict:
    """Quiz records: 4-byte raw header + six u16 internal pointers + 6 strings.

    Strings are stored contiguously after the fixed 0x10-byte record header:
    question, 4 answer options and explanation.  Internal pointers are
    absolute u16 offsets.
    """
    require(len(data) >= 4, "t_quiz: file too short")
    first_ptr = struct.unpack_from("<H", data, 0)[0]
    require(first_ptr >= 2 and first_ptr % 2 == 0 and first_ptr <= len(data),
            "t_quiz: invalid header size")
    count = first_ptr // 2
    ptrs = [struct.unpack_from("<H", data, 2 * i)[0] for i in range(count)]
    require(all(ptrs[i] < ptrs[i + 1] for i in range(count - 1)), "t_quiz: pointers not increasing")
    require(ptrs[0] == first_ptr and ptrs[-1] < len(data), "t_quiz: pointer table mismatch")

    records: list[dict] = []
    entries: list[dict] = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < count else len(data)
        require(start + 16 <= end, f"t_quiz: record {idx} too short")
        header = data[start:start + 4]
        slots = [struct.unpack_from("<H", data, start + 4 + 2 * j)[0] for j in range(6)]
        pos = start + 16
        strings: list[dict] = []
        for j, slot in enumerate(slots):
            require(slot == pos, f"t_quiz: record {idx} slot {j} not contiguous")
            nul = data.find(b"\0", slot, end)
            require(nul >= 0, f"t_quiz: record {idx} slot {j} unterminated")
            raw = data[slot:nul]
            text = raw.decode("cp932", "replace")
            item = {"slot": j, "raw": raw, "text": text}
            if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
                key = f"{table}:r{idx}:s{j}"
                item["key"] = key
                entries.append({"key": key, "offset": slot, "kind": f"slot{j}", "text": text})
            strings.append(item)
            pos = nul + 1
        require(pos == end, f"t_quiz: record {idx} trailing bytes")
        records.append({"index": idx, "start": start, "end": end, "header": header, "strings": strings})

    return {
        "table": table,
        "format": "t_quiz-v1",
        "entries": entries,
        "layout": {"header_end": first_ptr, "header": data[:first_ptr], "records": records},
    }


def rebuild_t_quiz(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_quiz: unknown translation keys: {unknown[:5]}")

    header = bytearray(layout["header"])
    body = bytearray()
    for rec in layout["records"]:
        start = layout["header_end"] + len(body)
        require(start <= 0xFFFF, "t_quiz: record offset overflow")
        struct.pack_into("<H", header, 2 * rec["index"], start)
        rec_body = bytearray(rec["header"]) + bytearray(12)
        strings_blob = bytearray()
        base = start + 16
        for j, item in enumerate(rec["strings"]):
            new_slot = base + len(strings_blob)
            require(new_slot <= 0xFFFF, "t_quiz: string offset overflow")
            struct.pack_into("<H", rec_body, 4 + 2 * j, new_slot)
            raw = item["raw"]
            if "key" in item and item["key"] in translations:
                raw = encode_es_text(translations[item["key"]])
            strings_blob += raw + b"\0"
        body += rec_body + strings_blob
    result = bytes(header) + bytes(body)
    require(len(result) <= 0xFFFF, "t_quiz: rebuilt file exceeds 16-bit pointer range")
    return result


RUBY_RE = re.compile(r"#[0-9]+R[^#]*#")


def strip_ruby(text: str) -> str:
    return RUBY_RE.sub("", text)


def parse_t_book(data: bytes, table: str) -> dict:
    """Book files: 5 (title_start, body_start) u16 pairs, then 5 entries.

    Each entry is a NUL-terminated CP932 title followed by a NUL-terminated
    body. Bodies are split into game pages by the 0x02 0x03 separator; each
    page keeps its 0x01 line breaks and layout tokens. Ruby annotations
    (#<n>R<reading>#) are stripped from the translatable text (raw bytes are
    kept verbatim for untranslated entries).
    """
    require(len(data) >= 20, "t_book: file too short")
    pairs = [struct.unpack_from("<HH", data, 4 * i) for i in range(5)]
    require(pairs[0][0] == 20, "t_book: first title must start after header")
    require(all(s < b for s, b in pairs), "t_book: invalid title/body offsets")
    for i in range(4):
        require(pairs[i][1] <= pairs[i + 1][0], "t_book: overlapping records")
    records: list[dict] = []
    entries: list[dict] = []
    for idx, (title_start, body_start) in enumerate(pairs):
        body_end = pairs[idx + 1][0] if idx + 1 < 5 else len(data)
        require(body_start > title_start and body_end > body_start, f"t_book: record {idx} empty")
        require(data[body_start - 1] == 0, f"t_book: record {idx} title not terminated")
        require(data[body_end - 1] == 0, f"t_book: record {idx} body not terminated")
        title_raw = data[title_start:body_start - 1]
        require(0 not in title_raw, f"t_book: record {idx} embedded NUL in title")
        body_raw = data[body_start:body_end - 1]
        require(0 not in body_raw, f"t_book: record {idx} embedded NUL in body")
        segments = body_raw.split(b"\x02\x03")
        title_text = strip_ruby(title_raw.decode("cp932"))
        title_key = f"{table}:e{idx}:title"
        entries.append({"key": title_key, "offset": title_start, "kind": "title", "text": title_text})
        seg_items = []
        for j, seg_raw in enumerate(segments):
            seg_text = strip_ruby(seg_raw.decode("cp932"))
            key = f"{table}:e{idx}:p{j}"
            entries.append({"key": key, "offset": body_start, "kind": f"p{j}", "text": seg_text})
            seg_items.append({"key": key, "raw": seg_raw, "text": seg_text})
        records.append({
            "index": idx,
            "title_start": title_start,
            "body_start": body_start,
            "body_end": body_end,
            "title_raw": title_raw,
            "title_text": title_text,
            "segments": seg_items,
        })
    return {
        "table": table,
        "format": "t_book-v1",
        "entries": entries,
        "layout": {"header": data[:20], "records": records},
    }


def rebuild_t_book(data: bytes, parsed: dict, translations: dict[str, str]) -> bytes:
    layout = parsed["layout"]
    entries = {entry["key"]: entry for entry in parsed["entries"]}
    unknown = sorted(set(translations) - set(entries))
    require(not unknown, f"t_book: unknown translation keys: {unknown[:5]}")
    out = bytearray(20)
    for rec in layout["records"]:
        idx = rec["index"]
        title_key = f"{parsed['table']}:e{idx}:title"
        title = data[rec["title_start"]:rec["body_start"] - 1]
        if title_key in translations:
            title = encode_es_text(translations[title_key])
        title_start = len(out)
        out += title + b"\x00"
        body_start = len(out)
        for j, seg in enumerate(rec["segments"]):
            raw = seg["raw"]
            if seg["key"] in translations:
                raw = encode_es_text(translations[seg["key"]])
            out += raw
            if j + 1 < len(rec["segments"]):
                out += b"\x02\x03"
        out += b"\x00"
        require(title_start <= 0xFFFF and body_start <= 0xFFFF, "t_book: offset overflow")
        struct.pack_into("<HH", out, 4 * idx, title_start, body_start)
    return bytes(out)


def parse_table(table: str, data: bytes) -> dict:
    if table == "t_fish._dt":
        return parse_t_fish(data, table)
    if table == "t_cook2._dt":
        return parse_t_cook2(data, table)
    if table == "t_ittxt2._dt":
        return parse_t_ittxt2(data, table)
    if table == "t_ittxt._dt":
        return parse_t_ittxt(data, table)
    if table == "t_magic._dt":
        return parse_t_magic(data, table)
    if table == "t_name._dt":
        return parse_t_name(data, table)
    if table == "t_shop._dt":
        return parse_t_shop(data, table)
    if table == "t_world2._dt":
        return parse_t_world2(data, table)
    if table == "t_quest._dt":
        return parse_t_quest(data, table)
    if table == "t_memo._dt":
        return parse_t_memo(data, table)
    if table == "t_chain._dt":
        return parse_t_chain(data, table)
    if table == "t_town._dt":
        return parse_t_town(data, table)
    if table == "t_title._dt":
        return parse_t_title(data, table)
    if table == "psele.txt":
        return parse_psele(data, table)
    if re.fullmatch(r"t_quiz\d\d\._dt", table):
        return parse_t_quiz(data, table)
    if re.fullmatch(r"t_book\d\d\._dt", table):
        return parse_t_book(data, table)
    raise TableError(f"unsupported table: {table}")


def repack_table(table: str, data: bytes, translations: dict[str, str]) -> bytes:
    parsed = parse_table(table, data)
    if table == "t_fish._dt":
        return rebuild_t_fish(data, parsed, translations)
    if table == "t_cook2._dt":
        return rebuild_t_cook2(data, parsed, translations)
    if table == "t_ittxt2._dt":
        return rebuild_t_ittxt2(data, parsed, translations)
    if table == "t_ittxt._dt":
        return rebuild_t_ittxt(data, parsed, translations)
    if table == "t_magic._dt":
        return rebuild_t_magic(data, parsed, translations)
    if table == "t_name._dt":
        return rebuild_t_name(data, parsed, translations)
    if table == "t_shop._dt":
        return rebuild_t_shop(data, parsed, translations)
    if table == "t_world2._dt":
        return rebuild_t_world2(data, parsed, translations)
    if table == "t_quest._dt":
        return rebuild_t_quest(data, parsed, translations)
    if table == "t_memo._dt":
        return rebuild_t_memo(data, parsed, translations)
    if table == "t_chain._dt":
        return rebuild_t_chain(data, parsed, translations)
    if table == "t_town._dt":
        return rebuild_t_town(data, parsed, translations)
    if table == "t_title._dt":
        return rebuild_t_title(data, parsed, translations)
    if table == "psele.txt":
        return rebuild_psele(data, parsed, translations)
    if re.fullmatch(r"t_quiz\d\d\._dt", table):
        return rebuild_t_quiz(data, parsed, translations)
    if re.fullmatch(r"t_book\d\d\._dt", table):
        return rebuild_t_book(data, parsed, translations)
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
