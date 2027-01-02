#!/usr/bin/env python3
"""Patch Spanish UI strings into the PSP game executable (BOOT.BIN ELF).

Uses the fixed-slot field map from patcher/recipes/native-ui-recipe.json and a
small Spanish ASCII table (no game data in the repository). Payloads must fit
inside the original slot and keep printf/format control sequences.
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "patcher" / "recipes" / "native-ui-recipe.json"
PRINTF = re.compile(rb"%(?:[-+ #0]*\d*(?:\.\d+)?[hlL]?[diuoxXfFeEgGcspn]|%)")

# ASCII Spanish (folded accents/signs) keyed by BOOT.BIN file offset (hex).
UI_ES = {
    # --- battle menu / messages ---
    "0x25c3fc": "Retirarse?",
    "0x25c40c": "Si",
    "0x25c414": "No",
    "0x25c41c": "#5CEl grupo se retiro.",
    "0x25c438": "Craft en cadena",
    "0x25c44c": "Cuadrado: info",
    "0x25c460": "Asignar %c%c%s%c%c a S-Break?",
    "0x25c48c": "Se asigno %c%c%s%c%c a S-Break.\n\t\t\t\t\t\t\t\tSe cambia en [%c%c%s%c%c] del campamento.",
    "0x25c510": "   ARTES   ",
    "0x25c520": "  CRAFT   ",
    "0x25c530": "  OBJETOS ",
    "0x25c540": "No hay personaje elegido.",
    "0x25c568": "   MOVER   ",
    "0x25c594": "  ATACAR  ",
    "0x25c5a4": "Emboscado!",
    "0x25c5b8": "Ventaja!",
    "0x260ce8": "#5CEl grupo fue derrotado.",
    "0x260d04": "#5CEl enemigo escapo.",
    "0x260d3c": "Otra vez",
    "0x260d48": "Seguir",
    "0x260d54": "Bajar nivel",
    "0x260d6c": "Al titulo",
    # --- elements (3-byte slots: 2-letter abbreviations) ---
    "0x260b98": "Ti", "0x260b9c": "Ag", "0x260ba0": "Fu",
    "0x260ba4": "Vi", "0x260ba8": "Tm", "0x260bac": "Es", "0x260bb0": "Il",
    "0x263534": "Ti", "0x263537": "Ag", "0x26353a": "Fu",
    "0x26353d": "Vi", "0x263540": "Tm", "0x263543": "Es", "0x263546": "Il",
    # --- equip / quartz ---
    "0x260bb8": "Quitar equipo.",
    "0x260bcc": "[Atrib.:#%dI%s Valor:",
    "0x260bf0": "Ning.]\n",
    "0x260bec": "]\n",
    "0x260bf8": "[#%dI%s: ",
    "0x260c04": "]",
    "0x2658c8": "Quitar cuarzo",
    "0x26cfcc": "Quitar cuarzo",
    "0x259368": "Quitar cuarzos",
    "0x25937c": "Cambiar cuarzos",
    "0x260c08": "Puede colocar cuarzos.",
    "0x260c24": "Puede equipar armas.",
    "0x260c3c": "Puede equipar ropa.",
    "0x260c54": "Equipar calzado.",
    "0x260c68": "Equipar accesorios.",
    "0x265058": "Desequipar",
    "0x26cfa4": "Desequipar",
    "0x26506c": "Cualq. elem.",
    "0x26507c": "Elem. Tierra",
    "0x26508c": "Elem. Agua",
    "0x26509c": "Elem. Fuego",
    "0x2650ac": "Elem. Viento",
    "0x2650bc": "Elem. Tiempo",
    "0x2650cc": "Elem. Esp.",
    "0x2650dc": "Elem. Ilus.",
    "0x26cfb4": "Cualq. elem.",
    # --- option screen ---
    "0x264f08": "- Estado",
    "0x264f18": "Mostrar",
    "0x264f24": "Ocultar",
    "0x264f30": "- Minimapa",
    "0x264f40": "Norte arriba",
    "0x264f50": "Con rotacion",
    "0x264f60": "- Camara",
    "0x264f70": "Libre",
    "0x264f7c": "-45 grados",
    "0x264f88": "Giro inv.",
    "0x264f98": "45 grad.",
    "0x264fa4": "- Voces",
    "0x264fb4": "No",
    "0x264fbc": "Si",
    "0x264fc4": "- Marcha",
    "0x264fd4": "Rap.",
    "0x264fdc": "Paso",
    "0x264fe4": "- Destino",
    "0x264ff0": "Analog.",
    "0x264ffc": "Digital",
    "0x26500c": " Vol. BGM",
    "0x26501c": " Vol. sonido",
    # --- item / target selection ---
    "0x2650f0": "Elige objetivo para el arte.",
    "0x265128": "Elige archivo para guardar.",
    "0x265150": "Elige archivo para cargar.",
    "0x265178": "Borra la partida guardada.",
    "0x265194": "Vuelve al titulo.",
    "0x2651ac": "Muestra u oculta el estado.",
    "0x2651dc": "Muestra u oculta el minimapa.",
    "0x26520c": "Cambia el giro de la camara.",
    "0x265238": "Activa o desactiva voces.",
    "0x265260": "Cambia velocidad de marcha.",
    "0x265288": "Cambia el control de destino.",
    "0x2652bc": "Cambia el volumen de BGM.",
    "0x2652d8": "Volumen de efectos.",
    "0x265314": "   USAR   ",
    "0x265320": "  TIRAR  ",
    "0x26532c": "Elige a quien usar el objeto.",
    "0x265354": "Descartar este objeto?",
    "0x265370": "Abierto",
    "0x26537c": "Abrible",
    "0x265388": "No abre",
    "0x265394": "Intact",
    "0x2654e8": "%c No se puede cambiar fila.",
    "0x265514": "Triangulo: menu rapido",
    "0x265530": "#%dI#2C%s#5C no disponible.",
    "0x265554": "#%dI#2C%s#5C no se tiene.",
    "0x265578": "%c Modo tactico no disponible.",
    "0x2655b0": "Volver al titulo?",
    # --- tactics ---
    "0x2655d8": "Form. marcha",
    "0x2655e8": "Form. lucha",
    "0x2655f8": "Reg. S-Break",
    "0x2662d8": "Cambia la fila en marcha.",
    "0x2662f4": "Cambia la fila en combate.",
    "0x266310": "Registra un S-Break.",
}


def patch_boot(boot: bytes) -> bytes:
    rec = json.loads(RECIPE.read_text(encoding="utf-8"))
    fields = {f["psp_start"]: f for f in rec["fields"]}
    out = bytearray(boot)
    for off_s, text in UI_ES.items():
        off = int(off_s, 16)
        f = fields.get(off)
        if f is not None:
            a, b = f["psp_start"], f["psp_end"]
        else:
            extra = {0x263534:3, 0x263537:3, 0x26353a:3, 0x26353d:3,
                     0x263540:3, 0x263543:3, 0x263546:3,
                     0x260bec:4, 0x260bf8:12, 0x260c04:3}
            if off in extra:
                a, b = off, off + extra[off]
            else:
                raise ValueError(f"offset {off_s} not in native-ui recipe")
        payload = text.encode("ascii")
        original = boot[a:b]
        slot_len = len(original)
        if b"\0" in payload or len(payload) >= slot_len:
            raise ValueError(f"{off_s}: payload length {len(payload)} does not fit slot {slot_len}: {text!r}")
        orig_text = original.split(b"\0", 1)[0]
        if PRINTF.findall(orig_text) != PRINTF.findall(payload):
            raise ValueError(f"{off_s}: printf sequence mismatch: {PRINTF.findall(orig_text)} vs {PRINTF.findall(payload)}")
        # Preserve simple # control tags (e.g. #5C, #2C, #%dI)
        tag_re = rb"#(?:%dI|[0-9]+[A-Za-z])"
        if re.findall(tag_re, orig_text) != re.findall(tag_re, payload):
            raise ValueError(f"{off_s}: control tags mismatch: {re.findall(tag_re, orig_text)} vs {re.findall(tag_re, payload)}")
        out[a:b] = payload.ljust(slot_len, b"\0")
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iso", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    sys.path.insert(0, str(ROOT / "patcher"))
    from formats import Iso9660
    iso = Iso9660(str(args.iso))
    boot = iso.get("PSP_GAME/SYSDIR/BOOT.BIN")
    patched = patch_boot(boot)
    args.output.write_bytes(patched)
    print(f"patched {len(UI_ES)} UI fields -> {args.output} ({len(patched)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
