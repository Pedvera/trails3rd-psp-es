#!/usr/bin/env python3
"""Extract battle text references from the Japanese ISO into work/ (never commit raw text).

Writes work/corpus/jp_battle.json with the original spans for local reference and
prints only counts. The translation files in translation/es/battle/ hold our
Spanish strings keyed by <file>:<offset>, without duplicating the Japanese corpus.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))

from battle_text import parse_tail  # noqa: E402
from formats import Iso9660  # noqa: E402

BATTLE_DIR = "PSP_GAME/USRDIR/data_3rd/battle/dat/"


def extract(iso_path: Path) -> dict:
    iso = Iso9660(str(iso_path))
    recipes = ROOT / "patcher" / "recipes"
    text_recipe = json.loads((recipes / "battle-text-recipe.json").read_text(encoding="utf-8"))
    quote_recipe = json.loads((recipes / "battle-quotes-recipe.json").read_text(encoding="utf-8"))
    text_entries = []
    for entry in text_recipe["entries"] + text_recipe["variant_entries"]:
        pf = entry["psp_file"]
        data = iso.get(BATTLE_DIR + pf)
        if "fields" in entry:
            spans = [tuple(f["psp_span"]) for f in entry["fields"]]
        else:
            _, _, spans = parse_tail(data, entry["count_offset"], True)
        for idx, (a, b) in enumerate(spans):
            text_entries.append({
                "key": f"{pf}:{a}", "file": pf, "span": [a, b], "idx": idx,
                "text": data[a:b - 1].decode("cp932"),
            })
    quote_entries = []
    for entry in quote_recipe["entries"]:
        pf = entry["psp_file"]
        data = iso.get(BATTLE_DIR + pf)
        for idx, (a, b, _c, _d) in enumerate(entry["fields"]):
            quote_entries.append({
                "key": f"{pf}:{a}", "file": pf, "span": [a, b], "idx": idx,
                "text": data[a:b - 1].decode("cp932"),
            })
    return {"text": text_entries, "quotes": quote_entries}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    ap.add_argument("--output", type=Path, default=ROOT / "work" / "corpus" / "jp_battle.json")
    args = ap.parse_args()
    data = extract(args.iso)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    counts = {kind: Counter(e["text"] for e in rows if e["text"].strip())
              for kind, rows in data.items()}
    for kind, rows in data.items():
        print(f"{kind}: {len(rows)} spans, {sum(1 for e in rows if e['text'].strip())} non-empty, "
              f"{len(counts[kind])} unique non-empty texts")
    print("written", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
