#!/usr/bin/env python3
"""Validate Spanish battle text/quotes translations against recipes and the ISO."""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import textwrap
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))
sys.path.insert(0, str(ROOT / "tools"))

from battle_text import parse_tail  # noqa: E402
from formats import Iso9660  # noqa: E402
from pspfont_es import patch_pspfont  # noqa: E402
import text_tables as tt  # noqa: E402

BATTLE_DIR = "PSP_GAME/USRDIR/data_3rd/battle/dat/"
FONT = "PSP_GAME/USRDIR/data_3rd/system/pspfont.dat"
TAG = re.compile(r"#[0-9]+[A-Za-z]")
JP = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
CRAFT_NAME_LIMIT = 300
CRAFT_LINE1_LIMIT = 295
CRAFT_LINE2_LIMIT = 365


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    ap.add_argument("--dir", type=Path, default=ROOT / "translation" / "es" / "battle")
    args = ap.parse_args()
    iso = Iso9660(str(args.iso))
    recipes = ROOT / "patcher" / "recipes"
    text_recipe = json.loads((recipes / "battle-text-recipe.json").read_text(encoding="utf-8"))
    quote_recipe = json.loads((recipes / "battle-quotes-recipe.json").read_text(encoding="utf-8"))
    text_file = json.loads((args.dir / "battle-text.json").read_text(encoding="utf-8"))
    quote_file = json.loads((args.dir / "battle-quotes.json").read_text(encoding="utf-8"))
    text_tr = text_file["strings"]
    quote_tr = quote_file["strings"]
    problems: list[str] = []

    font = patch_pspfont(iso.get(FONT))
    widths = [struct.unpack_from("<I", font, 0xC4 + 4 * i)[0] >> 24 for i in range(15240)]

    def wpx(value: str) -> int:
        clean = re.sub(r"#[0-9]+[A-Za-z]", "", value).replace("\\n", "")
        return sum(widths[c] + 1 for c in tt.encode_es_text(clean))

    def check_common(key: str, source: str, value: str) -> None:
        if JP.search(value):
            problems.append(f"{key}: Japanese characters left")
        try:
            encoded = tt.encode_es_text(value)
            if not encoded:
                problems.append(f"{key}: empty encoded value")
        except Exception as exc:
            problems.append(f"{key}: cannot encode ({exc})")
        if source.strip() and TAG.findall(source) != TAG.findall(value):
            problems.append(f"{key}: control tag mismatch {TAG.findall(source)} != {TAG.findall(value)}")

    # Battle text entries: craft names/descriptions + monster name/description.
    expected_text = set()
    monster_descs = 0
    for entry in text_recipe["entries"] + text_recipe["variant_entries"]:
        pf = entry["psp_file"]
        data = iso.get(BATTLE_DIR + pf)
        if "fields" in entry:
            spans = [tuple(f["psp_span"]) for f in entry["fields"]]
        else:
            _, _, spans = parse_tail(data, entry["count_offset"], True)
        for i, (a, b) in enumerate(spans):
            source = data[a:b - 1].decode("cp932")
            if not source.strip():
                continue
            key = f"{pf}:{a}"
            expected_text.add(key)
            if key not in text_tr:
                problems.append(f"{key}: missing translation")
                continue
            value = text_tr[key]
            check_common(key, source, value)
            if i == len(spans) - 1:
                monster_descs += 1
                prose = " ".join(value.replace("\\n", " ").split())
                lines = textwrap.wrap(prose, width=22, break_long_words=False, break_on_hyphens=False)
                if len(lines) > 5 or any(len(line) > 22 for line in lines):
                    problems.append(f"{key}: monster description exceeds 5x22 ({len(lines)} lines)")
            elif i < len(spans) - 2:
                if i % 2 == 0:
                    if wpx(value) > CRAFT_NAME_LIMIT:
                        problems.append(f"{key}: craft name too wide ({wpx(value)}px)")
                else:
                    parts = value.split("\\n")
                    for li, line in enumerate(parts):
                        limit = CRAFT_LINE1_LIMIT if li == 0 and len(parts) > 1 else CRAFT_LINE2_LIMIT
                        if wpx(line) > limit:
                            problems.append(f"{key}: craft description line {li} too wide ({wpx(line)}px)")

    # Battle speech entries: each string must fit the 64-byte PSP text buffer.
    expected_quotes = set()
    for entry in quote_recipe["entries"]:
        pf = entry["psp_file"]
        data = iso.get(BATTLE_DIR + pf)
        for a, b, _c, _d in entry["fields"]:
            source = data[a:b - 1].decode("cp932")
            if not source.strip():
                continue
            key = f"{pf}:{a}"
            expected_quotes.add(key)
            if key not in quote_tr:
                problems.append(f"{key}: missing translation")
                continue
            value = quote_tr[key]
            check_common(key, source, value)
            try:
                size = len(tt.encode_es_text(value))
                if size > 64:
                    problems.append(f"{key}: battle quote exceeds 64-byte buffer ({size})")
            except Exception:
                pass

    for key in sorted(set(text_tr) - expected_text):
        problems.append(f"{key}: unexpected key in battle-text.json")
    for key in sorted(set(quote_tr) - expected_quotes):
        problems.append(f"{key}: unexpected key in battle-quotes.json")

    print(f"battle text: {len(text_tr)} strings ({monster_descs} bestiary descriptions); "
          f"battle quotes: {len(quote_tr)} strings; problems: {len(problems)}")
    for problem in problems[:80]:
        print(" -", problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
