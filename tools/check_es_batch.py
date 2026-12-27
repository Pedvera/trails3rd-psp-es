#!/usr/bin/env python3
"""Validate Spanish translation batches against the local Japanese corpus.

Usage: python tools/check_es_batch.py translation/es/scripts/e1210.json
Checks: every id exists in work/corpus/jp_scripts.jsonl, and the sequence of
control codes (#123F, \\x01, \\x02, \\x03, ...) matches the Japanese source.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CTRL = re.compile(r"#[0-9]+[A-Za-z]|\x07.|\x1f..|\x01|\x02|\x03|\x1f=|\x00|\x05|\x04|\x06|\x18")


def unescape(text: str) -> str:
    return re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), text)


def control_sequence(text: str) -> list[str]:
    return CTRL.findall(text)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--corpus", type=Path, default=ROOT / "work" / "corpus" / "jp_scripts.jsonl")
    args = ap.parse_args()
    rows = {}
    for line in args.corpus.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        rows[rec["id"]] = rec
    failed = 0
    for path in args.files:
        data = json.loads(path.read_text(encoding="utf-8"))
        strings = data.get("strings", {})
        bad = 0
        for key, es in strings.items():
            src = rows.get(key)
            if src is None:
                print(f"{path}: {key}: not found in corpus", file=sys.stderr)
                bad += 1
                continue
            a = control_sequence(src["text"])
            b = control_sequence(unescape(es))
            if a != b:
                print(f"{path}: {key}: control mismatch\n  jp: {a}\n  es: {b}", file=sys.stderr)
                bad += 1
        print(f"{path}: {len(strings)} strings, {bad} problems")
        failed += bad
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
