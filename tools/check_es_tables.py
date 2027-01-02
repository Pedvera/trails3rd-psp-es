#!/usr/bin/env python3
"""Validate Spanish table translation JSON files against the Japanese ISO tables."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from text_tables import TableError, control_sequence, encode_es_text, parse_table, read_table, unescape_controls  # noqa: E402

JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--iso", required=True, type=Path, help="Path to the Japanese ISO")
    args = ap.parse_args()
    cache: dict[str, dict] = {}
    failed = 0
    for path in args.files:
        data = json.loads(path.read_text(encoding="utf-8"))
        table = data.get("file")
        strings = data.get("strings", {})
        if table not in cache:
            raw = read_table(args.iso, table)
            parsed = parse_table(table, raw)
            cache[table] = {e["key"]: e for e in parsed["entries"]}
        entries = cache[table]
        bad = 0
        for key, es in strings.items():
            src = entries.get(key)
            if src is None:
                print(f"{path}: {key}: not found in {table}", file=sys.stderr)
                bad += 1
                continue
            try:
                unescaped = unescape_controls(es)
                if control_sequence(src["text"]) != control_sequence(unescaped):
                    print(f"{path}: {key}: control mismatch", file=sys.stderr)
                    print(f"  jp: {control_sequence(src['text'])}", file=sys.stderr)
                    print(f"  es: {control_sequence(unescaped)}", file=sys.stderr)
                    bad += 1
                    continue
                if JP_RE.search(es):
                    print(f"{path}: {key}: Japanese characters left in translation", file=sys.stderr)
                    bad += 1
                    continue
                encode_es_text(es)
            except (TableError, ValueError) as exc:
                print(f"{path}: {key}: {exc}", file=sys.stderr)
                bad += 1
        print(f"{path}: {len(strings)} strings, {bad} problems")
        failed += bad
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
