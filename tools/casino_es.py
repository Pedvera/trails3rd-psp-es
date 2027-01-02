#!/usr/bin/env python3
"""Patch Spanish casino dialogue records in minigame/m10.dat and m11.dat.

Each file is a u16 pointer table followed by unique records.  Text records have
an 11-byte header, a NUL-terminated speaker name, a control-coded body and an
optional small suffix.  We replace only the name/body text, preserve every
other record byte-for-byte and rebuild the pointer table for the new offsets.
"""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))
sys.path.insert(0, str(ROOT / "tools"))

from formats import Iso9660, require, u16  # noqa: E402
import text_tables as tt  # noqa: E402

TR_DIR = ROOT / "translation" / "es" / "casino"
MINI_DIR = "PSP_GAME/USRDIR/data_3rd/minigame/"
FILES = ("m10.dat", "m11.dat")
TOKEN = re.compile(rb"#[0-9]+[A-Za-z]?|\x02|\x03")


def load_translation(name: str) -> dict:
    data = json.loads((TR_DIR / (Path(name).stem + ".json")).read_text(encoding="utf-8"))
    require(data.get("file") == name, f"casino translation metadata mismatch: {name}")
    return data["records"]


def parse_table(data: bytes) -> tuple[list[int], list[int]]:
    first = u16(data, 0)
    require(first and first % 2 == 0, "invalid casino pointer table")
    count = first // 2
    require(4 <= count <= 2000 and first <= len(data), "unexpected casino pointer count")
    pointers = list(struct.unpack_from(f"<{count}H", data, 0))
    require(pointers[0] == first and all(first <= p < len(data) for p in pointers),
            "casino pointer out of range")
    offsets = sorted(set(pointers))
    return pointers, offsets


def split_record(record: bytes) -> tuple[bytes, bytes, bytes, bytes, bytes] | None:
    """Return (header, name, visible_body, terminator, suffix) for text-like records."""
    if len(record) < 12:
        return None
    header = record[:11]
    if header[6:8] != b"\x02\x00":
        return None
    z = record.find(b"\0", 11)
    if z < 11 or z >= 40:
        return None
    name = record[11:z]
    rest = record[z + 1 :]
    if b"\x02\x00" in rest:
        k = rest.rfind(b"\x02\x00") + 2
        return header, name, rest[: k - 2], b"\x02\x00", rest[k:]
    k = rest.rfind(b"\x00")
    if k < 0:
        return None
    return header, name, rest[:k], b"", rest[k:]


def patch_file(data: bytes, records_tr: dict, name: str) -> bytes:
    pointers, offsets = parse_table(data)
    rebuilt = bytearray(2 * len(pointers))
    old_to_new: dict[int, int] = {}
    expected_segments: list[tuple[int, bytes]] = []
    expected_text: set[int] = set()
    for i, off in enumerate(offsets):
        end = offsets[i + 1] if i + 1 < len(offsets) else len(data)
        record = data[off:end]
        parts = split_record(record)
        is_text = parts is not None and (
            bool(re.search(rb"[\x82-\x9f\xe0-\xfc]", parts[2])) or parts[2].startswith(b"#5C")
        )
        if is_text:
            expected_text.add(off)
        key = f"0x{off:x}"
        if parts is not None and key in records_tr:
            header, old_name, old_body, terminator, suffix = parts
            tr = records_tr[key]
            require(isinstance(tr, dict) and "name" in tr and "body" in tr,
                    f"{name}: invalid translation entry {key}")
            new_name = tt.encode_es_text(tr["name"])
            require(b"\0" not in new_name, f"{name}: NUL in speaker name {key}")
            new_body = tt.encode_es_text(tr["body"])
            require(b"\0" not in new_body, f"{name}: NUL in dialogue body {key}")
            require(TOKEN.findall(old_body) == TOKEN.findall(new_body),
                    f"{name}: control tokens changed in {key}: "
                    f"{TOKEN.findall(old_body)} != {TOKEN.findall(new_body)}")
            record = header + new_name + b"\0" + new_body + terminator + suffix
            expected_segments.append((len(rebuilt), record))
        old_to_new[off] = len(rebuilt)
        rebuilt.extend(record)
    require(set(int(k, 16) for k in records_tr) <= expected_text,
            f"{name}: translation keys do not match text records")
    require(expected_text <= set(int(k, 16) for k in records_tr),
            f"{name}: missing text records: {[hex(o) for o in sorted(expected_text - set(int(k, 16) for k in records_tr))]}")
    for idx, off in enumerate(pointers):
        new_off = old_to_new[off]
        require(new_off <= 0xFFFF, f"{name}: rebuilt file exceeds 16-bit offsets")
        struct.pack_into("<H", rebuilt, idx * 2, new_off)
    require(len(rebuilt) <= 0xFFFF, f"{name}: rebuilt file too large")
    new_pointers, new_offsets = parse_table(bytes(rebuilt))
    require(new_pointers[0] == 2 * len(new_pointers), f"{name}: rebuilt data start mismatch")
    require(len(new_offsets) == len(offsets), f"{name}: record count changed")
    for new_off, expected in expected_segments:
        require(rebuilt[new_off : new_off + len(expected)] == expected,
                f"{name}: readback record mismatch at {hex(new_off)}")
    return bytes(rebuilt)


def build_casino_replacements(iso: Iso9660) -> dict[str, bytes]:
    replacements = {}
    for name in FILES:
        path = MINI_DIR + name
        old = iso.get(path)
        new = patch_file(old, load_translation(name), name)
        replacements[path] = new
    # Update cached copies inside _m10.dat (m10 + poker help) and
    # _m11.dat (m11 + blackjack help). This also keeps the plain-text cache
    # replacements from plain_es.py in sync when both tools are applied.
    from archives import repack_cclm
    from plain_es import build_minigame

    for cache_name, member, help_files in (
        ("_m10.dat", "m10.dat", ("m04_tx1.txt", "m04_tx2.txt", "m04_tx3.txt")),
        ("_m11.dat", "m11.dat", ("m02_tx1.txt", "m02_tx2.txt")),
    ):
        changes = {member: replacements[MINI_DIR + member]}
        changes.update({n: build_minigame(n) for n in help_files})
        path = MINI_DIR + cache_name
        replacements[path] = repack_cclm(iso.get(path), changes)
    return replacements


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    args = ap.parse_args()
    iso = Iso9660(str(args.iso))
    reps = build_casino_replacements(iso)
    print("casino replacements:", len(reps), "files")
    for path, data in reps.items():
        print(" ", path.replace("PSP_GAME/USRDIR/data_3rd/", ""), len(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
