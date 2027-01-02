#!/usr/bin/env python3
"""Patch Spanish battle text, battle quotes and bestiary copies into an ISO.

The translation source files are versioned in translation/es/battle/ and hold
only our Spanish strings (no Japanese corpus).  Binary layout and numeric data
come from the original ISO and the recipes in patcher/recipes/.
"""
from __future__ import annotations

import bisect
import json
import struct
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))
sys.path.insert(0, str(ROOT / "tools"))

from archives import encode_falcom3  # noqa: E402
from battle_packs import repack_records, translate_copy  # noqa: E402
from battle_text import parse_tail  # noqa: E402
from formats import Iso9660, falcom3, require, u16  # noqa: E402
from scena import Script  # noqa: E402
import text_tables as tt  # noqa: E402

BATTLE_DIR = "PSP_GAME/USRDIR/data_3rd/battle/dat/"
DTPACK = "PSP_GAME/USRDIR/data_3rd/battle2/dtpack.da2"
MONSNOTE = "PSP_GAME/USRDIR/data_3rd/monsnote/monsnote.dt2"
RECIPE_DIR = ROOT / "patcher" / "recipes"
TR_DIR = ROOT / "translation" / "es" / "battle"
DESC_WIDTH = 22
DESC_LINES = 5


def load_translations() -> tuple[dict, dict]:
    text = json.loads((TR_DIR / "battle-text.json").read_text(encoding="utf-8"))["strings"]
    quotes = json.loads((TR_DIR / "battle-quotes.json").read_text(encoding="utf-8"))["strings"]
    return text, quotes


def load_recipes() -> tuple[dict, dict, dict]:
    text = json.loads((RECIPE_DIR / "battle-text-recipe.json").read_text(encoding="utf-8"))
    quotes = json.loads((RECIPE_DIR / "battle-quotes-recipe.json").read_text(encoding="utf-8"))
    packs = json.loads((RECIPE_DIR / "battle-packs-recipe.json").read_text(encoding="utf-8"))
    return text, quotes, packs


def format_description(text: str) -> str:
    """Rewrap a bestiary description into the PSP panel (<=5 lines x 22 chars)."""
    prose = " ".join(text.replace("\\n", " ").split())
    lines = textwrap.wrap(prose, width=DESC_WIDTH, break_long_words=False, break_on_hyphens=False)
    require(0 < len(lines) <= DESC_LINES, "Monster description exceeds PSP panel")
    require(all(len(s) <= DESC_WIDTH for s in lines), "Monster description line too long")
    return "\\n".join(lines)


def with_source_spacing(source: str, translation: str) -> str:
    lead = source[: len(source) - len(source.lstrip(" "))]
    trail = source[len(source.rstrip(" ")) :]
    return lead + translation.strip() + trail


def encode_translation(source: str, translation: str) -> bytes:
    value = with_source_spacing(source, translation)
    encoded = tt.encode_es_text(value)
    require(b"\0" not in encoded, "NUL byte in battle translation")
    return encoded


def _relocate_quotes(source: bytes, edits: list[tuple[int, int, bytes]], pointers: list[int]) -> bytes:
    """Same pointer relocation contract as patcher.battle_quotes.transplant."""
    ends = [b for a, b, v in edits]
    deltas = [0]
    for a, b, v in edits:
        deltas.append(deltas[-1] + len(v) - (b - a))

    def relocated(offset: int) -> int:
        require(0 <= offset <= len(source), "Battle speech address out of range")
        i = bisect.bisect_right(ends, offset)
        require(i == len(edits) or not edits[i][0] < offset < edits[i][1],
                "Battle speech address points inside text")
        result = offset + deltas[i]
        require(0 <= result <= 0xFFFF, "Battle speech 16-bit address overflow")
        return result

    require(len(source) + deltas[-1] <= 0xFFFF, "Battle speech file exceeds 16-bit address range")
    require(pointers == sorted(set(pointers)), "Duplicate or unordered battle speech relocations")
    expected = []
    previous = -2
    for position in pointers:
        require(previous + 2 <= position and position + 2 <= len(source),
                "Overlapping or truncated battle speech relocation")
        require(all(position + 2 <= a or b <= position for a, b, v in edits),
                "Battle speech relocation overlaps text")
        target = u16(source, position)
        require(target < len(source) and all(not a <= target < b for a, b, v in edits),
                "Battle speech target points into text")
        value = relocated(target)
        expected.append((relocated(position), value, position, struct.pack("<H", value)))
        previous = position
    result = Script._edit(source, 0, len(source), edits + [(p, p + 2, v) for _, _, p, v in expected])
    for position, target, _, _ in expected:
        require(u16(result, position) == target, "Battle speech relocated target differs")
    for a, b, value in edits:
        start = relocated(a)
        require(result[start : start + len(value)] == value, "Battle speech readback differs")
    # Every byte other than the text spans and relocated pointers must match.
    old_removed = [(a, b, b"") for a, b, v in edits] + [(p, p + 2, b"") for p in pointers]
    new_removed = [(relocated(a), relocated(a) + len(v), b"") for a, b, v in edits] + [
        (p, p + 2, b"") for p, _, _, _ in expected
    ]
    require(
        Script._edit(source, 0, len(source), old_removed)
        == Script._edit(result, 0, len(result), new_removed),
        "Non-text battle speech data changed",
    )
    return result


def patch_quotes_file(source: bytes, entry: dict, translations: dict) -> bytes:
    pf = entry["psp_file"]
    edits = []
    previous = 0
    for a, b, c, d in entry["fields"]:
        require(previous <= a < b <= len(source) and 0 <= c < d, "Invalid battle speech span")
        old = source[a:b]
        require(old.endswith(b"\0") and b"\0" not in old[:-1], "Battle speech must be terminated")
        src = old[:-1].decode("cp932")
        if src.strip():
            key = f"{pf}:{a}"
            require(key in translations, f"missing battle quote translation: {key}")
            encoded = encode_translation(src, translations[key])
            require(len(encoded) <= 64, f"Battle speech exceeds PSP text buffer: {key}")
            edits.append((a, b, encoded + b"\0"))
        previous = b
    require(edits, f"Empty battle speech patch: {pf}")
    return _relocate_quotes(source, edits, entry["pointers"])


def patch_battle_text_file(old: bytes, entry: dict, translations: dict) -> bytes:
    pf = entry["psp_file"]
    count_offset = entry["count_offset"]
    if "fields" in entry:
        spans = [tuple(f["psp_span"]) for f in entry["fields"]]
    else:
        _, _, spans = parse_tail(old, count_offset, True)
    edits = []
    desc_index = len(spans) - 1
    for i, (a, b) in enumerate(spans):
        raw = old[a:b]
        require(raw.endswith(b"\0") and b"\0" not in raw[:-1], "Monster field must be terminated")
        src = raw[:-1].decode("cp932")
        if not src.strip():
            continue
        key = f"{pf}:{a}"
        require(key in translations, f"missing battle text translation: {key}")
        value = translations[key]
        if i == desc_index:
            value = format_description(value)
        edits.append((a, b, encode_translation(src, value) + b"\0"))
    new = Script._edit(old, 0, len(old), edits)
    before, trailer, _ = parse_tail(old, count_offset, True)
    after, trailer2, new_spans = parse_tail(new, count_offset, True)
    require(
        old[: count_offset + 1] == new[: count_offset + 1]
        and [r[0] for r in before] == [r[0] for r in after]
        and trailer == trailer2
        and old[spans[-1][1] :] == new[new_spans[-1][1] :],
        f"Monster numeric data changed: {pf}",
    )
    return new


def build_battle_replacements(iso: Iso9660) -> dict[str, bytes]:
    """Return ISO-path -> new bytes for battle dt files, dtpack.da2 and monsnote.dt2."""
    text_tr, quote_tr = load_translations()
    text_recipe, quote_recipe, pack_recipe = load_recipes()

    replacements: dict[str, bytes] = {}
    monster_updates: dict[int, tuple[bytes, bytes, int]] = {}
    for entry in text_recipe["entries"] + text_recipe["variant_entries"]:
        pf = entry["psp_file"]
        path = BATTLE_DIR + pf
        old = iso.get(path)
        new = patch_battle_text_file(old, entry, text_tr)
        replacements[path] = new
        fid = int(pf[2:8], 16)
        monster_updates[fid] = (old, new, entry["count_offset"])

    runtime_updates: dict[int, tuple[bytes, bytes]] = {
        fid: (old, new) for fid, (old, new, _) in monster_updates.items()
    }
    for entry in quote_recipe["entries"]:
        pf = entry["psp_file"]
        path = BATTLE_DIR + pf
        old = iso.get(path)
        new = patch_quotes_file(old, entry, quote_tr)
        fid = int(pf[2:8], 16)
        require(fid not in runtime_updates, f"battle record overlap: {pf}")
        replacements[path] = new
        runtime_updates[fid] = (old, new)

    # Runtime copy loaded during battles (also cached inside start.dat).
    packed, _ = repack_records(
        falcom3(iso.get(DTPACK)), 1,
        lambda fid, data: _runtime_member(fid, data, runtime_updates),
    )
    new_dtpack = encode_falcom3(packed, compress=True)
    replacements[DTPACK] = new_dtpack

    # Bestiary database: copy translated text fields from standalone monster files.
    variants = {e["fid"]: e for e in pack_recipe["bestiary_variants"]}

    def bestiary_member(fid: int, data: bytes) -> bytes:
        if fid not in monster_updates:
            return data
        old, new, offset = monster_updates[fid]
        variant = variants.get(fid)
        if variant:
            require(_sha256(data) == variant["source_sha256"], "Bestiary variant source mismatch")
            approved = variant["approved_text_differences"]
        else:
            require(data == old, "Unexpected bestiary variant")
            approved = ()
        return translate_copy(data, old, new, offset, approved)

    bestiary, _ = repack_records(iso.get(MONSNOTE), 2, bestiary_member)
    replacements[MONSNOTE] = bestiary
    return replacements


def _runtime_member(fid: int, data: bytes, updates: dict[int, tuple[bytes, bytes]]) -> bytes:
    if fid not in updates:
        return data
    old, new = updates[fid]
    require(data == old, f"Runtime battle record differs from standalone source: {fid}")
    return new


def _sha256(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def verify_replacements(iso: Iso9660, replacements: dict[str, bytes]) -> dict[str, int]:
    """Verify standalone battle files, dtpack records and bestiary records."""
    from battle_packs import records

    text_recipe, quote_recipe, _ = load_recipes()
    checked = {"battle_files": 0, "dtpack_records": 0, "bestiary_records": 0}
    for entry in text_recipe["entries"] + text_recipe["variant_entries"]:
        pf = entry["psp_file"]
        path = BATTLE_DIR + pf
        old = iso.get(path)
        new = replacements[path]
        old_recs, old_trailer, old_spans = parse_tail(old, entry["count_offset"], True)
        new_recs, new_trailer, new_spans = parse_tail(new, entry["count_offset"], True)
        require(old_trailer == new_trailer, f"readback trailer mismatch: {pf}")
        require([r[0] for r in old_recs] == [r[0] for r in new_recs], f"readback record data mismatch: {pf}")
        require(len(old_spans) == len(new_spans), f"readback span count mismatch: {pf}")
        require(old[: entry["count_offset"] + 1] == new[: entry["count_offset"] + 1],
                f"readback header mismatch: {pf}")
        checked["battle_files"] += 1
    for entry in quote_recipe["entries"]:
        new = replacements[BATTLE_DIR + entry["psp_file"]]
        require(len(new) <= 0xFFFF, "quote file too large")
        require(new != iso.get(BATTLE_DIR + entry["psp_file"]), "quote file unchanged")
        checked["battle_files"] += 1
    runtime = dict(records(falcom3(replacements[DTPACK]), 1))
    for entry in text_recipe["entries"] + text_recipe["variant_entries"] + quote_recipe["entries"]:
        pf = entry["psp_file"]
        fid = int(pf[2:8], 16)
        require(runtime.get(fid) == replacements[BATTLE_DIR + pf], f"dtpack readback mismatch: {pf}")
    checked["dtpack_records"] = len(runtime)
    bestiary = records(replacements[MONSNOTE], 2)
    checked["bestiary_records"] = len(bestiary)
    require(len(bestiary) > 0, "empty bestiary")
    return checked

def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    args = ap.parse_args()
    iso = Iso9660(str(args.iso))
    reps = build_battle_replacements(iso)
    info = verify_replacements(iso, reps)
    print("battle Spanish replacements built:", len(reps), info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
