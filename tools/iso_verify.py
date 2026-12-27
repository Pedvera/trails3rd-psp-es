#!/usr/bin/env python3
"""Verify that a local Trails in the Sky the 3rd PSP ISO is the supported base.

Checks the SHA-256 of the ISO and the hashes of the 395 PSP scripts and the five
plain-text files listed in patcher/recipes. Does not read PC files and does not
modify the ISO.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))

from formats import Iso9660, cclm_members  # noqa: E402
from builder import BASE_HASH  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_iso(iso_path: Path, check_iso_hash: bool = True) -> dict:
    report = {"iso": str(iso_path), "ok": False, "errors": []}
    if check_iso_hash:
        actual = sha256_file(iso_path)
        report["sha256"] = actual
        report["expected_sha256"] = BASE_HASH
        if actual != BASE_HASH:
            report["errors"].append("ISO SHA-256 does not match BASE_HASH")
            return report
    iso = Iso9660(str(iso_path))
    sources = {}
    for path in iso.entries:
        if not path.endswith(".mc1"):
            continue
        raw = iso.get(path)
        for member in cclm_members(raw):
            if member.name.endswith(".bin"):
                sources.setdefault(member.name, member.read(raw))
    recipes = ROOT / "patcher" / "recipes"
    scripts = json.loads((recipes / "scripts.json").read_text(encoding="utf-8"))["scripts"]
    ok = bad = missing = 0
    for entry in scripts:
        raw = sources.get(entry["file"])
        if raw is None:
            missing += 1
        elif hashlib.sha256(raw).hexdigest() == entry["sha256"]:
            ok += 1
        else:
            bad += 1
    report["scripts"] = {"ok": ok, "bad": bad, "missing": missing, "total": len(scripts)}
    if bad or missing:
        report["errors"].append(f"script hash mismatch: {bad} bad, {missing} missing")
    plain = json.loads((recipes / "plain-text-recipe.json").read_text(encoding="utf-8"))["files"]
    pok = pbad = 0
    for entry in plain:
        raw = iso.get(entry["path"])
        if hashlib.sha256(raw).hexdigest() == entry["source_sha256"]:
            pok += 1
        else:
            pbad += 1
    report["plain_text"] = {"ok": pok, "bad": pbad, "total": len(plain)}
    if pbad:
        report["errors"].append(f"plain-text hash mismatch: {pbad}")
    report["ok"] = not report["errors"]
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", required=True, type=Path, help="Path to the Japanese ULJM05353 v1.01 ISO")
    parser.add_argument("--skip-iso-hash", action="store_true", help="Skip the full-ISO SHA-256 (faster, less strict)")
    args = parser.parse_args()
    report = verify_iso(args.iso, check_iso_hash=not args.skip_iso_hash)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
