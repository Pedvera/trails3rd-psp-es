#!/usr/bin/env python3
"""Check pixel widths of table descriptions against the PSP UI boxes."""
from __future__ import annotations
import argparse, json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "patcher")); sys.path.insert(0, str(ROOT / "tools"))
from formats import Iso9660
import text_tables as tt

LIMITS = {"t_magic": (295, 365), "t_ittxt": (345, 345), "t_ittxt2": (345, 345),
          "t_cook2": (365, 365)}
FONT = "PSP_GAME/USRDIR/data_3rd/system/pspfont.dat"

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--iso",required=True,type=Path); args=ap.parse_args()
    font=Iso9660(str(args.iso)).get(FONT)
    widths=[struct.unpack_from("<I",font,0xC4+4*i)[0]>>24 for i in range(15240)]
    def wpx(s): return sum(widths[c]+1 for c in tt.encode_es_text(s))
    bad=0; total=0
    for p in sorted((ROOT/"translation/es/tables").glob("*.json")):
        name=p.stem
        if name not in LIMITS: continue
        lim1,lim2=LIMITS[name]
        S=json.loads(p.read_text(encoding="utf-8")).get("strings",{})
        for k,v in S.items():
            if not k.endswith(":desc"): continue
            total+=1; parts=v.split("\\n")
            for i,part in enumerate(parts):
                lim=lim1 if i==0 and len(parts)>1 else lim2
                if wpx(part)>lim:
                    print(f"{name}: {k} line{i}: {wpx(part)}px > {lim}px", file=sys.stderr); bad+=1
    print(f"checked {total} descriptions, {bad} over width")
    return 1 if bad else 0

if __name__=="__main__": raise SystemExit(main())
