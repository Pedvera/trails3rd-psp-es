#!/usr/bin/env python3
"""Extract Japanese script text spans from the PSP ISO into a local JSONL corpus.

Output goes to work/ by default (ignored by git: never commit the Japanese script).
Each JSONL line: id, file, start, end, kind, bytes, text.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))

from formats import Iso9660, cclm_members  # noqa: E402
from scena import Script  # noqa: E402


def extract(iso_path: Path, out_path: Path, limit: int | None = None) -> dict:
    iso = Iso9660(str(iso_path))
    sources = {}
    for path in iso.entries:
        if not path.endswith(".mc1"):
            continue
        raw = iso.get(path)
        for member in cclm_members(raw):
            if member.name.endswith(".bin"):
                sources.setdefault(member.name, member.read(raw))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    parsed = failed = 0
    kinds = collections.Counter()
    total_bytes = 0
    written = 0
    with out_path.open("w", encoding="utf-8", newline="\n") as out:
        for name in sorted(sources):
            raw = sources[name]
            try:
                script = Script(raw)
            except Exception as exc:  # noqa: BLE001 - report and fail at the end
                failed += 1
                print(f"FAILED TO PARSE {name}: {exc}", file=sys.stderr)
                continue
            parsed += 1
            for span in list(script.texts) + list(script.string_spans):
                seg = raw[span.start:span.end]
                if seg.endswith(b"\0"):
                    seg = seg[:-1]
                text = seg.decode("cp932", "replace")
                record = {
                    "id": f"{name}:{span.start}",
                    "file": name,
                    "start": span.start,
                    "end": span.end,
                    "kind": span.kind,
                    "bytes": len(seg),
                    "text": text,
                }
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                written += 1
                kinds[span.kind] += 1
                total_bytes += len(seg)
                if limit is not None and written >= limit:
                    break
            if limit is not None and written >= limit:
                break
    return {
        "scripts_parsed": parsed,
        "scripts_failed": failed,
        "spans": written,
        "bytes": total_bytes,
        "kinds": dict(kinds),
        "output": str(out_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", required=True, type=Path, help="Path to the Japanese ULJM05353 v1.01 ISO")
    parser.add_argument("--out", type=Path, default=ROOT / "work" / "corpus" / "jp_scripts.jsonl")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of spans (debug)")
    args = parser.parse_args()
    summary = extract(args.iso, args.out, args.limit)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["scripts_failed"] == 0 and summary["scripts_parsed"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
