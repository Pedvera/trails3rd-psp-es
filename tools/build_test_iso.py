#!/usr/bin/env python3
"""Build a local test ISO with Spanish script batches (Phase 1 proof of concept).

Current proof-of-concept mode folds Spanish accents to ASCII so the original
Latin font can render the text. Accented glyph support comes in a later step.
No game data is stored in the repository; the output ISO goes to work/.
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))

from formats import Iso9660, cclm_members  # noqa: E402
from scena import Script  # noqa: E402
from archives import repack_cclm, append_iso_files  # noqa: E402

ASCII_FOLD = str.maketrans({
    "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
    "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U", "Ü": "U", "Ñ": "N",
    "¿": "?", "¡": "!", "«": '"', "»": '"', "—": "-", "–": "-", "…": "...",
    "─": "-", "―": "-", "‐": "-", "‑": "-", "‒": "-", "•": "*", "·": ".",
})


def unescape(text: str) -> str:
    return re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), text)


def fold_ascii(text: str) -> str:
    out = []
    for ch in text:
        if ord(ch) < 128:
            out.append(ch)
            continue
        rep = ASCII_FOLD.get(ord(ch))
        if rep is not None:
            out.append(rep)
            continue
        norm = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode("ascii")
        if not norm:
            raise ValueError(f"cannot fold character {ch!r} (U+{ord(ch):04X}) to ASCII")
        out.append(norm)
    return "".join(out)


def build(iso_path: Path, batch_paths: list[Path], output: Path, keep_accents: bool = False) -> dict:
    batches = [json.loads(p.read_text(encoding="utf-8")) for p in batch_paths]
    iso = Iso9660(str(iso_path))
    archive_raw: dict[str, bytes] = {}
    member_archives: dict[str, list[str]] = defaultdict(list)
    for path in iso.entries:
        if not path.endswith(".mc1"):
            continue
        raw = iso.get(path)
        archive_raw[path] = raw
        for m in cclm_members(raw):
            member_archives[m.name].append(path)

    archive_changes: dict[str, dict[str, bytes]] = defaultdict(dict)
    targets = []
    for data in batches:
        target_file = data["file"]
        archs = member_archives.get(target_file, [])
        if not archs:
            raise SystemExit(f"{target_file} not found in any .mc1 archive")
        # read the source member from the first archive that contains it
        raw_source = None
        for m in cclm_members(archive_raw[archs[0]]):
            if m.name == target_file:
                raw_source = m.read(archive_raw[archs[0]])
                break
        if raw_source is None:
            raise SystemExit(f"could not read {target_file}")
        script = Script(raw_source)
        by_start = {sp.start: sp for sp in script.texts}
        replacements = []
        ascii_folded = 0
        for key, es in data["strings"].items():
            start = int(key.rsplit(":", 1)[1])
            sp = by_start.get(start)
            if sp is None:
                raise SystemExit(f"span {key} not found in {target_file}")
            text = unescape(es)
            if not keep_accents:
                folded = fold_ascii(text)
                if folded != text:
                    ascii_folded += 1
                text = folded
            try:
                encoded = text.encode("cp932")
            except UnicodeEncodeError as exc:
                raise SystemExit(f"{key}: cannot encode {text!r} as cp932: {exc}") from None
            replacements.append((sp.start, sp.end, encoded + b"\0"))
        new_script = script.rebuild(replacements)
        # sanity: parse the rebuilt script
        check = Script(new_script)
        if len(check.texts) != len(script.texts):
            raise SystemExit(f"{target_file}: rebuilt script text span count changed")
        for arch in archs:
            archive_changes[arch][target_file] = new_script
        targets.append({
            "target": target_file,
            "strings": len(replacements),
            "archives": archs,
            "accented_strings_folded_to_ascii": ascii_folded,
        })

    replacements_iso = {
        path: repack_cclm(archive_raw[path], changes, compress=True)
        for path, changes in archive_changes.items()
    }
    if output.exists():
        output.unlink()
    output.parent.mkdir(parents=True, exist_ok=True)
    append_iso_files(str(iso_path), str(output), replacements_iso)
    check_iso = Iso9660(str(output))
    for item in targets:
        target_file = item["target"]
        found = False
        expected = archive_changes[item["archives"][0]][target_file]
        for path in replacements_iso:
            raw = check_iso.get(path)
            for m in cclm_members(raw):
                if m.name == target_file:
                    if m.read(raw) != expected:
                        raise SystemExit(f"readback mismatch for {target_file}")
                    found = True
        if not found:
            raise SystemExit(f"{target_file} not found on readback")
    return {
        "output": str(output),
        "targets": targets,
        "strings": sum(t["strings"] for t in targets),
        "archives_updated": len(replacements_iso),
        "accented_strings_folded_to_ascii": sum(t["accented_strings_folded_to_ascii"] for t in targets),
        "size": output.stat().st_size,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    ap.add_argument("--batch", required=True, nargs="+", type=Path, help="One or more translation batch JSON files")
    ap.add_argument("--output", type=Path, default=ROOT / "work" / "prueba_prologo.iso")
    ap.add_argument("--keep-accents", action="store_true", help="Require cp932-encodable accents (will fail for Spanish accents)")
    args = ap.parse_args()
    info = build(args.iso, args.batch, args.output, args.keep_accents)
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
