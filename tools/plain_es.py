#!/usr/bin/env python3
"""Patch Spanish plain-text files (character select, minigame help, XMB metadata)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher"))
sys.path.insert(0, str(ROOT / "tools"))

from archives import repack_cclm  # noqa: E402
from formats import Iso9660, require  # noqa: E402
import text_tables as tt  # noqa: E402

TR_DIR = ROOT / "translation" / "es" / "plain"
TEXT_DIR = "PSP_GAME/USRDIR/data_3rd/text/"
MINI_DIR = "PSP_GAME/USRDIR/data_3rd/minigame/"
SAVE_DIR = "PSP_GAME/USRDIR/savefile/"
MINIGAME_FILES = ["m00_tx1.txt", "m02_tx1.txt", "m02_tx2.txt",
                  "m04_tx1.txt", "m04_tx2.txt", "m04_tx3.txt"]
MINIGAME_PAGE_COUNTS = {"m00_tx1.txt": 17, "m02_tx1.txt": 20, "m02_tx2.txt": 9,
                        "m04_tx1.txt": 13, "m04_tx2.txt": 10, "m04_tx3.txt": 12}


def build_psele(iso: Iso9660) -> bytes:
    """Use the same psele translation data as the text-table pipeline."""
    source = (ROOT / "translation" / "es" / "tables" / "psele.json")
    data = json.loads(source.read_text(encoding="utf-8"))
    require(data.get("file") == "psele.txt", "psele table metadata mismatch")
    raw = iso.get(TEXT_DIR + "psele.txt")
    lines = [data["strings"][f"psele.txt:{i}"] for i in range(16)]
    require(all(line.count("/") == 1 for line in lines), "psele line must have one slash break")
    return tt.repack_table("psele.txt", raw, data["strings"])


def build_minigame(name: str) -> bytes:
    raw_lines = (TR_DIR / "minigame" / name).read_text(encoding="utf-8").splitlines()
    pages: list[list[str]] = []
    current: list[str] = []
    for line in raw_lines:
        if line.strip() == "*":
            pages.append(current)
            current = []
        elif line.strip():
            current.append(line.strip())
    pages.append(current)
    require(len(pages) == MINIGAME_PAGE_COUNTS[name],
            f"{name}: expected {MINIGAME_PAGE_COUNTS[name]} pages, got {len(pages)}")
    page_texts = []
    for page in pages:
        require(page, f"{name}: empty page")
        for line in page:
            require("*" not in line and "¡" not in line and "¿" not in line,
                    f"{name}: forbidden page/placeholder character in line")
        page_texts.append("/".join(page))
    value = "*".join(page_texts)
    # encode_es_text adds accent placeholders; ensure no star was introduced inside pages
    encoded = tt.encode_es_text(value)
    require(encoded.count(b"*") == len(pages) - 1, f"{name}: page delimiter count changed")
    return encoded


def build_xmb(name: str) -> bytes:
    text = (TR_DIR / "xmb" / name).read_text(encoding="utf-8").strip()
    if name == "detail.txt":
        return b"\xef\xbb\xbf" + text.encode("utf-8")
    return text.encode("utf-8")


def build_plain_replacements(iso: Iso9660) -> dict[str, bytes]:
    replacements: dict[str, bytes] = {}
    psele = build_psele(iso)
    replacements[TEXT_DIR + "psele.txt"] = psele
    path = "PSP_GAME/USRDIR/data_3rd/map5/dt0001.dat"
    replacements[path] = repack_cclm(iso.get(path), {"psele.txt": psele})

    mini = {name: build_minigame(name) for name in MINIGAME_FILES}
    for name, data in mini.items():
        replacements[MINI_DIR + name] = data
    cache_path = MINI_DIR + "_m10.dat"
    replacements[cache_path] = repack_cclm(iso.get(cache_path), {
        n: mini[n] for n in ("m04_tx1.txt", "m04_tx2.txt", "m04_tx3.txt")
    })
    cache_path = MINI_DIR + "_m11.dat"
    replacements[cache_path] = repack_cclm(iso.get(cache_path), {
        n: mini[n] for n in ("m02_tx1.txt", "m02_tx2.txt")
    })

    xmb = {name: build_xmb(name) for name in ("detail.txt", "dtitle.txt", "title.txt")}
    for name, data in xmb.items():
        replacements[SAVE_DIR + name] = data
    cache_path = "PSP_GAME/USRDIR/data_3rd/map5/dt0002.dat"
    replacements[cache_path] = repack_cclm(iso.get(cache_path), xmb)
    return replacements


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    args = ap.parse_args()
    iso = Iso9660(str(args.iso))
    reps = build_plain_replacements(iso)
    print("plain Spanish replacements:", len(reps), "files")
    for path, data in reps.items():
        print(" ", path.replace("PSP_GAME/USRDIR/data_3rd/", ""), len(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
