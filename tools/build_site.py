#!/usr/bin/env python3
"""Genera el sitio estático del proyecto en docs/ para GitHub Pages.

Lee los borradores de translation/es/scripts/*.json y las entradas de
docs/blog/*.md, y escribe:
  - docs/index.html        (tablero de avance + últimas entradas)
  - docs/bitacora.html     (blog completo)
  - docs/guion.html        (visor de guion; consume docs/data/scripts.json)
  - docs/colaborar.html    (cómo colaborar / reportar erratas)
  - docs/data/progress.json, scripts.json, blog.json

No necesita el corpus japonés ni archivos del juego para ejecutarse.
Uso: python tools/build_site.py
"""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SCRIPTS_DIR = ROOT / "translation" / "es" / "scripts"
TABLES_DIR = ROOT / "translation" / "es" / "tables"
BATTLE_DIR = ROOT / "translation" / "es" / "battle"
BLOG_DIR = DOCS / "blog"
DATA_DIR = DOCS / "data"

# Corpus japonés (datos verificados en docs/STATUS.md; no se guarda el corpus aquí).
CORPUS_TOTAL_SPANS = 23628
CORPUS_TOTAL_FILES = 352
CORPUS_BY_PREFIX = {
    "t": {"spans": 8016, "files": 96, "label": "Puertas y episodios"},
    "m": {"spans": 5774, "files": 115, "label": "Historia principal"},
    "u": {"spans": 5401, "files": 80, "label": "Escenas"},
    "e": {"spans": 1961, "files": 13, "label": "Prólogo y epílogo"},
    "c": {"spans": 1135, "files": 23, "label": "Misiones y escenas"},
    "p": {"spans": 818, "files": 13, "label": "Escenas"},
    "r": {"spans": 467, "files": 9, "label": "Registros"},
    "otros": {"spans": 56, "files": 3, "label": "Otros"},
}
PREFIX_ORDER = ["m", "t", "u", "c", "e", "p", "r", "otros"]
REPO_URL = "https://github.com/Pedvera/trails3rd-psp-es"
TABLES_TOTAL_FILES = 59
TABLES_META = {
    "t_fish._dt": {"total": 74, "label": "Pesca"},
    "t_cook2._dt": {"total": 123, "label": "Cocina y recetas"},
    "t_ittxt2._dt": {"total": 388, "label": "Armas y equipo"},
    "t_ittxt._dt": {"total": 992, "label": "Objetos y consumibles"},
    "t_magic._dt": {"total": 505, "label": "Artes y magias"},
    "t_name._dt": {"total": 96, "label": "Nombres de personajes"},
    "t_world2._dt": {"total": 65, "label": "Lugares del mapa"},
    "t_quest._dt": {"total": 547, "label": "Misiones y puertas"},
    "t_memo._dt": {"total": 68, "label": "Historial y menús"},
    "t_chain._dt": {"total": 59, "label": "Frases de cadena"},
    "t_town._dt": {"total": 414, "label": "Lugares y tiendas"},
    "t_title._dt": {"total": 53, "label": "Títulos y capítulos"},
    "psele.txt": {"total": 16, "label": "Selección de personajes"},
    "t_quiz01._dt": {"total": 190, "label": "Quiz (nivel 1)"},
    "t_quiz02._dt": {"total": 162, "label": "Quiz (nivel 2)"},
    "t_quiz03._dt": {"total": 186, "label": "Quiz (nivel 3)"},
    "t_quiz04._dt": {"total": 154, "label": "Quiz (nivel 4)"},
    "t_book13._dt": {"total": 22, "label": "Libro: El caballero de la muñeca (vol. 3-7)"},
    "t_book15._dt": {"total": 23, "label": "Libro: El caballero de la muñeca (vol. 13-17)"},
    "t_book14._dt": {"total": 25, "label": "Libro: El caballero de la muñeca (vol. 8-12)"},
    "t_book16._dt": {"total": 26, "label": "Libro: El caballero de la muñeca (vol. 18-final)"},
    "t_book12._dt": {"total": 34, "label": "Libro: Gambler Jack y El caballero de la muñeca (vol. 1-2)"},
    "t_book04._dt": {"total": 27, "label": "Libro: óptica cristalina, idioma gatuno y ecología"},
    "t_book10._dt": {"total": 36, "label": "Libro: Jack el Apostador (entregas 2-6)"},
    "t_book11._dt": {"total": 41, "label": "Libro: Jack el Apostador (entregas 7-11)"},
    "t_book05._dt": {"total": 33, "label": "Libro: 31 cipreses y Carnelia"},
    "t_book06._dt": {"total": 35, "label": "Libro: Carnelia (entregas 5-9)"},
    "t_book07._dt": {"total": 32, "label": "Libro: Carnelia (10-final) y Liberl News 1-3"},
    "t_book08._dt": {"total": 30, "label": "Libro: Liberl News 4-7 y especial"},
    "t_book09._dt": {"total": 34, "label": "Libro: Liberl News 8-11 y Jack el Apostador (entrega 1)"},
    "t_book03._dt": {"total": 27, "label": "Libro: Crónica de los Cien Días, economía de Ruan y Liberl News (especial)"},
    "t_book02._dt": {"total": 31, "label": "Libro: Liberl News 5-9"},
    "t_book01._dt": {"total": 33, "label": "Libro: Liberl News (especial y n.º 1-4)"},
    "t_shop._dt": {"total": 48, "label": "Nombres de tiendas y lugares"},
}
def e(value) -> str:
    return html.escape(str(value), quote=True)


def pct(part: int, total: int) -> float:
    return round(part / total * 100, 1) if total else 0.0


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def format_date_es(value: str) -> str:
    try:
        d = datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return value
    months = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
              "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    return f"{d.day} de {months[d.month - 1]} de {d.year}"


# ---------------------------------------------------------------------------
# Datos de traducción
# ---------------------------------------------------------------------------

def load_translations():
    scripts = []
    prefix_strings = defaultdict(int)
    prefix_scripts = defaultdict(int)
    for path in sorted(SCRIPTS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        file_name = data.get("file") or path.stem + ".bin"
        strings = data.get("strings") or {}
        lines = [{"key": k, "text": v} for k, v in strings.items()]
        scripts.append({
            "file": file_name,
            "scope": data.get("scope", ""),
            "status": data.get("status", "ai_draft_pending_human_review"),
            "notes": data.get("notes", ""),
            "count": len(lines),
            "strings": lines,
        })
        prefix = file_name[:1].lower()
        key = prefix if prefix in CORPUS_BY_PREFIX else "otros"
        prefix_strings[key] += len(lines)
        prefix_scripts[key] += 1
    scripts.sort(key=lambda s: s["file"])
    total_strings = sum(s["count"] for s in scripts)
    total_scripts = len(scripts)
    now = datetime.now().astimezone()
    offset = now.strftime("%z")
    if len(offset) == 5:
        offset = offset[:3] + ":" + offset[3:]
    progress = {
        "updated_at": now.isoformat(timespec="seconds"),
        "updated_display": now.strftime("%d/%m/%Y %H:%M") + " (" + offset + ")",
        "translated_strings": total_strings,
        "translated_scripts": total_scripts,
        "total_spans": CORPUS_TOTAL_SPANS,
        "total_files": CORPUS_TOTAL_FILES,
        "remaining_spans": CORPUS_TOTAL_SPANS - total_strings,
        "pct_spans": pct(total_strings, CORPUS_TOTAL_SPANS),
        "pct_scripts": pct(total_scripts, CORPUS_TOTAL_FILES),
        "by_prefix": [
            {
                "prefix": key,
                "label": CORPUS_BY_PREFIX[key]["label"],
                "strings": prefix_strings.get(key, 0),
                "scripts": prefix_scripts.get(key, 0),
                "corpus_spans": CORPUS_BY_PREFIX[key]["spans"],
                "corpus_files": CORPUS_BY_PREFIX[key]["files"],
                "pct": pct(prefix_strings.get(key, 0), CORPUS_BY_PREFIX[key]["spans"]),
            }
            for key in PREFIX_ORDER
        ],
    }
    return scripts, progress


def load_tables():
    rows = []
    translated = 0
    completed = 0
    for path in sorted(TABLES_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        file_name = data.get("file") or path.stem
        count = len(data.get("strings") or {})
        meta = TABLES_META.get(file_name, {"total": count, "label": file_name})
        total = meta["total"]
        translated += count
        if total and count >= total:
            completed += 1
        rows.append({
            "file": file_name,
            "label": meta["label"],
            "strings": count,
            "total": total,
            "pct": pct(count, total),
        })
    rows.sort(key=lambda r: (-r["pct"], r["file"]))
    return {
        "translated_strings": translated,
        "started_tables": len(rows),
        "completed_tables": completed,
        "total_tables": TABLES_TOTAL_FILES,
        "pending_tables": max(TABLES_TOTAL_FILES - len(rows), 0),
        "tables": rows,
    }



def load_battle():
    files = []
    total = 0
    unique_values = set()
    for path in sorted(BATTLE_DIR.glob("*.json"), key=lambda p: (0 if p.stem == "battle-text" else 1, p.name)):
        data = json.loads(path.read_text(encoding="utf-8"))
        strings = data.get("strings") or {}
        count = len(strings)
        total += count
        unique_values.update(strings.values())
        files.append({
            "file": data.get("file") or path.stem,
            "strings": count,
            "status": data.get("status", "ai_draft_pending_human_review"),
        })
    return {
        "translated_strings": total,
        "unique_strings": len(unique_values),
        "files": files,
    }


def load_ui_native():
    import native_ui_es as nu

    recipe = json.loads((ROOT / "patcher" / "recipes" / "native-ui-recipe.json").read_text(encoding="utf-8"))
    fields = {f["psp_start"] for f in recipe["fields"]}
    keys = {int(k, 16) for k in nu.UI_ES}
    return {
        "translated_fields": len(fields & keys),
        "total_fields": len(fields),
        "extra_slots": len(keys - fields),
    }


def load_plain():
    tables_dir = ROOT / "translation" / "es" / "tables"
    psele_path = tables_dir / "psele.json"
    psele_lines = 0
    if psele_path.exists():
        psele_lines = len((json.loads(psele_path.read_text(encoding="utf-8")).get("strings") or {}))
    mini_dir = ROOT / "translation" / "es" / "plain" / "minigame"
    mini_files = sorted(mini_dir.glob("*.txt")) if mini_dir.exists() else []
    mini_pages = 0
    for path in mini_files:
        text = path.read_text(encoding="utf-8")
        pages = [line.strip() for line in text.splitlines() if line.strip() == "*"]
        mini_pages += 1 + len(pages)
    xmb_dir = ROOT / "translation" / "es" / "plain" / "xmb"
    xmb_files = len(list(xmb_dir.glob("*.txt"))) if xmb_dir.exists() else 0
    casino_dir = ROOT / "translation" / "es" / "casino"
    casino_files = sorted(casino_dir.glob("*.json")) if casino_dir.exists() else []
    casino_records = sum(
        len((json.loads(path.read_text(encoding="utf-8")).get("records") or {}))
        for path in casino_files
    )
    return {
        "psele_lines": psele_lines,
        "minigame_files": len(mini_files),
        "minigame_pages": mini_pages,
        "xmb_files": xmb_files,
        "casino_files": len(casino_files),
        "casino_records": casino_records,
    }

# ---------------------------------------------------------------------------
# Blog (Markdown muy sencillo con front matter)
# ---------------------------------------------------------------------------

def parse_front_matter(text: str):
    meta = {}
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
            body = parts[2].lstrip("\n")
    return meta, body


def inline_md(text: str) -> str:
    out = e(text)
    out = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1" loading="lazy">', out)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', out)
    return out


def render_markdown(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    para = []
    list_items = []

    def flush_para():
        if para:
            out.append("<p>" + inline_md(" ".join(para)).strip() + "</p>")
            para.clear()

    def flush_list():
        if list_items:
            out.append("<ul>" + "".join("<li>" + inline_md(i) + "</li>" for i in list_items) + "</ul>")
            list_items.clear()

    for raw in lines:
        line = raw.strip()
        if not line:
            flush_para()
            flush_list()
            continue
        if line.startswith("## "):
            flush_para(); flush_list()
            out.append("<h2>" + inline_md(line[3:]) + "</h2>")
        elif line.startswith("### "):
            flush_para(); flush_list()
            out.append("<h3>" + inline_md(line[4:]) + "</h3>")
        elif line.startswith("> "):
            flush_para(); flush_list()
            out.append("<blockquote>" + inline_md(line[2:]) + "</blockquote>")
        elif line.startswith("- "):
            flush_para()
            list_items.append(line[2:])
        else:
            flush_list()
            para.append(line)
    flush_para(); flush_list()
    return "\n".join(out)


def load_blog_posts():
    posts = []
    if BLOG_DIR.exists():
        for path in sorted(BLOG_DIR.glob("*.md")):
            meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
            date = meta.get("date", path.stem[:10])
            posts.append({
                "slug": path.stem,
                "title": meta.get("title", path.stem),
                "date": date,
                "date_display": format_date_es(date),
                "tag": meta.get("tag", "Avance"),
                "image": meta.get("image", ""),
                "image_alt": meta.get("image_alt", ""),
                "excerpt": meta.get("excerpt", ""),
                "html": render_markdown(body),
            })
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


# ---------------------------------------------------------------------------
# Plantillas HTML
# ---------------------------------------------------------------------------

def nav(current: str) -> str:
    links = [
        ("index.html", "Inicio"),
        ("bitacora.html", "Bitácora"),
        ("guion.html", "Guion"),
        ("colaborar.html", "Colaborar"),
    ]
    parts = []
    for href, label in links:
        current_attr = ' aria-current="page"' if href == current else ""
        parts.append(f'<a href="{href}"{current_attr}>{label}</a>')
    return "".join(parts)


def header(current: str) -> str:
    cta = "" if current == "colaborar.html" else '\n    <a class="btn btn-primary btn-nav" href="colaborar.html">Reportar errata</a>'
    return f"""<a class="skip-link" href="#contenido">Saltar al contenido</a>
<header class="site-header" data-od-id="topnav">
  <div class="wrap masthead">
    <a class="brand" href="index.html" aria-label="Trails 3rd ES, inicio">
      <span class="brand-mark" aria-hidden="true">T3</span>
      <span class="brand-text"><strong>Trails 3rd ES</strong><span>Traducción fan · PSP</span></span>
    </a>
    <nav class="nav-links" aria-label="Navegación principal">{nav(current)}</nav>{cta}
  </div>
</header>"""


def footer() -> str:
    return f"""<footer class="site-footer" data-od-id="footer">
  <div class="wrap footer-grid">
    <div class="footer-colophon">
      <p class="footer-brand"><span class="brand-mark" aria-hidden="true">T3</span> Trails 3rd ES</p>
      <p>Traducción fan al español de <em>The Legend of Heroes: Trails in the Sky the 3rd</em> (PSP, ULJM05353 v1.01).</p>
      <p>Proyecto abierto y sin fines de lucro. No se distribuye el juego: solo herramientas, documentación y traducción propia. Textos en <strong>CC BY-SA 4.0</strong>; código del toolkit base bajo MIT.</p>
      <p>Obra original © Nihon Falcom / XSEED Games. Proyecto no oficial, sin afiliación ni respaldo.</p>
    </div>
    <div class="footer-links">
      <p><a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">Repositorio en GitHub ↗</a></p>
      <p><a href="{REPO_URL}/issues" target="_blank" rel="noopener noreferrer">Issues / erratas ↗</a></p>
      <p><a href="colaborar.html">Cómo colaborar</a></p>
      <p class="footer-updated">Actualizado: {e(datetime.now().astimezone().strftime("%d/%m/%Y %H:%M"))}</p>
    </div>
  </div>
</footer>"""


def page(title: str, current: str, body: str, description: str = "") -> str:
    desc = description or "Traducción fan al español de The Legend of Heroes: Trails in the Sky the 3rd (PSP). Avance, bitácora y guion abierto para revisión."
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="theme-color" content="#000000">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="preload" href="assets/fonts/inter-tight-300_700-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="assets/fonts/fonts.css">
  <link rel="stylesheet" href="assets/style.css">
</head>
<body>
{header(current)}
<main id="contenido">
{body}
</main>
{footer()}
<script src="assets/app.js" defer></script>
</body>
</html>
"""


def post_card(p: dict) -> str:
    media = ""
    if p["image"]:
        media = f'\n  <div class="post-media"><img src="{e(p["image"])}" alt="{e(p["image_alt"] or p["title"])}" loading="lazy"></div>'
    return f"""<a class="post-card" href="bitacora.html#{e(p["slug"])}">{media}
  <div class="post-card-body">
    <div class="post-meta"><span class="pill">{e(p["tag"])}</span><time datetime="{e(p["date"])}">{e(p["date_display"])}</time></div>
    <h3>{e(p["title"])}</h3>
    <p>{e(p["excerpt"])}</p>
  </div>
</a>"""


def render_index(progress: dict, posts: list[dict]) -> str:
    p = progress
    battle = p["battle"]
    ui_native = p["ui_native"]
    plain = p["plain"]
    latest = "\n".join(post_card(post) for post in posts[:3])
    bars = []
    for idx, item in enumerate(p["by_prefix"]):
        bars.append(f"""      <div class="prefix-row" role="row">
        <span class="prefix-name" role="cell">{e(item["prefix"])}</span>
        <span class="prefix-label" role="cell">{e(item["label"])}</span>
        <span class="prefix-bar" role="cell" title="{e(item["label"])}: {fmt_int(item["strings"])} de {fmt_int(item["corpus_spans"])} spans"><span class="bar-fill" style="--bar-scale:{max(item["pct"] / 100, 0.012):.4f};--bar-delay:{idx * 60}ms"></span></span>
        <span class="prefix-val" role="cell">{fmt_int(item["strings"])} · {item["pct"]:.1f}%</span>
      </div>""")
    bars_html = "\n".join(bars)
    tables = p["tables"]
    table_rows = []
    for idx, item in enumerate(tables["tables"]):
        table_rows.append(f"""      <div class="prefix-row" role="row">
        <span class="prefix-name" role="cell">{e(item["file"])}</span>
        <span class="prefix-label" role="cell">{e(item["label"])}</span>
        <span class="prefix-bar" role="cell" title="{e(item["label"])}: {fmt_int(item["strings"])} de {fmt_int(item["total"])} cadenas"><span class="bar-fill" style="--bar-scale:{max(item["pct"] / 100, 0.012):.4f};--bar-delay:{idx * 60}ms"></span></span>
        <span class="prefix-val" role="cell">{fmt_int(item["strings"])} de {fmt_int(item["total"])} · {item["pct"]:.1f}%</span>
      </div>""")
    table_rows_html = "\n".join(table_rows)
    body = f"""
<section class="hero" data-od-id="hero">
  <div class="wrap hero-split">
    <div class="hero-copy">
      <p class="hero-kicker">Traducción fan · japonés → español</p>
      <h1>Trails in the Sky the 3rd,<br><span class="hero-em">en español.</span></h1>
      <p class="hero-lead">Un proyecto abierto para traducir al español neutro el tercer capítulo de la trilogía de Liberl en PSP. Acá podés seguir el avance, leer la bitácora y revisar el borrador completo del guion.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="guion.html">Explorar el guion</a>
        <a class="btn btn-outline" href="colaborar.html">Reportar una errata</a>
      </div>
      <p class="hero-note"><strong>Borrador abierto:</strong> todos los textos son borradores asistidos por IA y quedan pendientes de revisión humana. Tu ojo crítico es parte del proceso.</p>
    </div>
    <figure class="hero-visual">
      <div class="hero-shot">
        <img src="assets/capturas/prologo-01.png" width="960" height="540" alt="Prueba local del prólogo: el Anfitrión dice «Hace diez años, un día como hoy, nuestra empresa Conrad…» en español.">
      </div>
      <div class="hero-float">
        <div class="hero-float-top">
          <span class="hero-float-label">Avance global</span>
          <span class="hero-float-pct">{p["pct_spans"]:.1f}%</span>
        </div>
        <div class="hero-progress" role="progressbar" aria-label="Avance global del corpus" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{p["pct_spans"]:.1f}"><span style="width:{p["pct_spans"]:.1f}%;--bar-scale:1"></span></div>
        <p class="hero-float-note">{fmt_int(p["translated_strings"])} cadenas en {p["translated_scripts"]} de {p["total_files"]} scripts · actualizado {e(p["updated_display"])}</p>
      </div>
    </figure>
  </div>
</section>

<section class="section section-stats" data-od-id="stats">
  <div class="wrap stats-grid">
    <div class="stat">
      <div class="stat-num">{fmt_int(p["translated_strings"])}</div>
      <p class="stat-label">cadenas traducidas, todas en borrador y pendientes de revisión humana.</p>
    </div>
    <div class="stat">
      <div class="stat-num">{p["translated_scripts"]} <span class="stat-unit">/ {p["total_files"]}</span></div>
      <p class="stat-label">scripts iniciados: {p["pct_scripts"]:.1f}% de los archivos del corpus.</p>
    </div>
    <div class="stat">
      <div class="stat-num">{fmt_int(p["remaining_spans"])}</div>
      <p class="stat-label">spans restantes sobre {fmt_int(p["total_spans"])} extraídos del guion japonés.</p>
    </div>
  </div>
</section>

<section class="section section-ice" data-od-id="how">
  <div class="wrap">
    <div class="panel">
      <div class="panel-head">
        <h2>Cómo se traduce</h2>
        <p>Cada tanda elige un script, traduce sus cadenas, valida los códigos de control y deja el borrador listo para que alguien lo revise.</p>
      </div>
      <div class="how-grid">
        <figure class="shot-figure">
          <img src="assets/capturas/prologo-02.png" width="960" height="540" alt="Prueba local del prólogo: el Caballero Enmascarado dice «Desde luego, por su historial, es todo un personaje.» en español." loading="lazy">
          <figcaption>Prueba local · Prólogo · diálogo del Caballero Enmascarado</figcaption>
        </figure>
        <ol class="steps">
          <li><span class="step-num">01</span><div><h3>Extraer</h3><p>Los spans del guion japonés marcan el total del corpus ({fmt_int(CORPUS_TOTAL_SPANS)}). Cada script se separa y se validan sus códigos de control.</p></div></li>
          <li><span class="step-num">02</span><div><h3>Traducir</h3><p>Las cadenas en español viven en archivos JSON versionados dentro de <code>translation/es/scripts/</code>; nada de capturas de pantalla estáticas como única fuente.</p></div></li>
          <li><span class="step-num">03</span><div><h3>Validar y probar</h3><p>Se revisan etiquetas, longitudes y glifos de la fuente PSP, y el parche se prueba en PPSSPP sobre una ISO propia sin tocar la original.</p></div></li>
          <li><span class="step-num">04</span><div><h3>Revisar</h3><p>El <a href="guion.html">visor de guion</a> permite leer todos los borradores, buscar por texto o archivo y abrir un issue de GitHub desde una línea concreta.</p></div></li>
        </ol>
      </div>
    </div>
  </div>
</section>

<section class="section" data-od-id="progress">
  <div class="wrap">
    <div class="section-head">
      <h2>Avance por tipo de script</h2>
      <p>El contador global suma todas las cadenas traducidas y las compara con los {fmt_int(CORPUS_TOTAL_SPANS)} spans extraídos del guion japonés. Las barras muestran cuánto se avanzó en cada prefijo de archivo.</p>
    </div>
    <div class="prefix-table" role="table" aria-label="Avance por prefijo de archivo">
      <div class="prefix-row prefix-head" role="row">
        <span class="prefix-name" role="columnheader">Prefijo</span>
        <span class="prefix-label" role="columnheader">Tipo de script</span>
        <span class="prefix-bar" role="columnheader">Avance</span>
        <span class="prefix-val" role="columnheader">Cadenas · %</span>
      </div>
{bars_html}
    </div>
    <div class="notes-two">
      <div><h3>Tablero transparente</h3><p>Los números salen directo de <code>translation/es/scripts/*.json</code>: qué scripts existen, cuántas cadenas tienen y qué porcentaje representan.</p></div>
      <div><h3>Guion abierto a revisión</h3><p>El <a href="guion.html">visor de guion</a> permite leer todos los borradores, buscar por texto o archivo y abrir un issue de GitHub desde una línea concreta.</p></div>
    </div>
  </div>
</section>

<section class="section section-ice" data-od-id="tables">
  <div class="wrap">
    <div class="section-head">
      <h2>Tablas de texto</h2>
      <p>Además de los guiones, el juego guarda nombres y descripciones de objetos, artes, recetas y tiendas en tablas binarias. Las 34 tablas con texto visible ya están completas; las 25 restantes son binarias o no tienen texto visible. Este avance va separado del contador de los {fmt_int(CORPUS_TOTAL_SPANS)} spans del guion.</p>
    </div>
    <div class="stats-grid">
      <div class="stat">
        <div class="stat-num">{fmt_int(tables["translated_strings"])}</div>
        <p class="stat-label">cadenas de tablas traducidas, también en borrador pendiente de revisión humana.</p>
      </div>
      <div class="stat">
        <div class="stat-num">{tables["started_tables"]} <span class="stat-unit">/ {tables["total_tables"]}</span></div>
        <p class="stat-label">tablas con texto visible completas: {tables["completed_tables"]} de {tables["total_tables"]}; las {tables["pending_tables"]} restantes son binarias o sin texto visible.</p>
      </div>
      <div class="stat">
        <div class="stat-num">{tables["completed_tables"]}</div>
        <p class="stat-label">tablas completas: objetos, artes, equipo, libros, misión, pesca, cocina, quiz y tiendas, entre otras.</p>
      </div>
    </div>
    <div class="prefix-table" role="table" aria-label="Avance por tabla de texto">
      <div class="prefix-row prefix-head" role="row">
        <span class="prefix-name" role="columnheader">Tabla</span>
        <span class="prefix-label" role="columnheader">Tipo</span>
        <span class="prefix-bar" role="columnheader">Avance</span>
        <span class="prefix-val" role="columnheader">Cadenas · %</span>
      </div>
{table_rows_html}
    </div>
    <div class="notes-two">
      <div><h3>Tablas completas</h3><p>Las cadenas salen de <code>translation/es/tables/*.json</code>. Las 25 tablas restantes de <code>data_3rd/text/</code> se revisaron y son binarias o no contienen texto visible.</p></div>
      <div><h3>Separado del guion</h3><p>El porcentaje del guion ({p["pct_spans"]:.1f}%) mide solo los spans de los scripts. Las tablas se muestran aparte para no mezclar dos corpus con formatos y tamaños distintos.</p></div>
    </div>
  </div>
</section>

<section class="section" data-od-id="battle">
  <div class="wrap">
    <div class="section-head">
      <h2>Textos de batalla</h2>
      <p>Los nombres de enemigos, técnicas, descripciones y frases de combate viven en archivos binarios aparte de los guiones. Ya están traducidos e integrados en la ISO local de revisión, junto con la copia del bestiario.</p>
    </div>
    <div class="stats-grid">
      <div class="stat">
        <div class="stat-num">{fmt_int(battle["files"][0]["strings"]) if battle["files"] else 0}</div>
        <p class="stat-label">cadenas de texto de batalla y bestiario traducidas (borrador pendiente de revisión humana).</p>
      </div>
      <div class="stat">
        <div class="stat-num">{fmt_int(battle["files"][1]["strings"]) if len(battle["files"]) > 1 else 0}</div>
        <p class="stat-label">frases de combate traducidas, ajustadas al búfer de 64 bytes del juego.</p>
      </div>
      <div class="stat">
        <div class="stat-num">{fmt_int(battle["unique_strings"])}</div>
        <p class="stat-label">textos únicos reutilizados entre enemigos, ataques y frases.</p>
      </div>
    </div>
    <div class="notes-two">
      <div><h3>Por código</h3><p>Se parchean los archivos <code>dt*._dt</code>, la copia de runtime <code>dtpack.da2</code>, el paquete embebido en <code>start.dat</code> y el bestiario <code>monsnote.dt2</code>; todo se valida contra las recetas originales.</p></div>
      <div><h3>Todavía pendiente</h3><p>Quedan los diálogos binarios de casino y, al final, las texturas con texto y las cinemáticas.</p></div>
    </div>
  </div>
</section>

<section class="section section-ice" data-od-id="ui-native">
  <div class="wrap">
    <div class="section-head">
      <h2>UI nativa del ejecutable</h2>
      <p>Los textos fijos que el juego guarda dentro de <code>BOOT.BIN</code> y <code>EBOOT.BIN</code> (menús de herencia, avisos, compras, alquimia, guardado, pesca, puertas y mensajes de sistema) ya están en español y se aplican por código.</p>
    </div>
    <div class="stats-grid">
      <div class="stat">
        <div class="stat-num">{ui_native["translated_fields"]} <span class="stat-unit">/ {ui_native["total_fields"]}</span></div>
        <p class="stat-label">ranuras fijas del ejecutable traducidas, con formato y etiquetas de control preservados.</p>
      </div>
      <div class="stat">
        <div class="stat-num">{ui_native["extra_slots"]}</div>
        <p class="stat-label">ranuras auxiliares extra parcheadas además del mapa principal: etiquetas de elemento, formato y banner de resultado (Objeto, Técnica, etc.).</p>
      </div>
      <div class="stat">
        <div class="stat-num">0</div>
        <p class="stat-label">ranuras fijas con texto japonés restante en el ejecutable parcheado.</p>
      </div>
    </div>
    <div class="notes-two">
      <div><h3>Por código</h3><p><code>tools/native_ui_es.py</code> valida que cada texto quepa en su ranura original y conserva los códigos <code>%s</code>, <code>%d</code>, colores y saltos de línea.</p></div>
      <div><h3>Al final</h3><p>Las pestañas, botones e iconos con texto horneado en texturas y las cinemáticas quedan para la última etapa.</p></div>
    </div>
  </div>
</section>

<section class="section" data-od-id="plain">
  <div class="wrap">
    <div class="section-head">
      <h2>Textos sueltos, minijuegos y casino</h2>
      <p>Además de los guiones, las tablas y la batalla, el juego guarda ayudas de casino, diálogos de blackjack, descripciones de selección de personajes y metadatos XMB en archivos aparte. Ya están traducidos e integrados, incluidas sus copias empaquetadas.</p>
    </div>
    <div class="stats-grid">
      <div class="stat">
        <div class="stat-num">{plain["minigame_files"]} <span class="stat-unit">archivos</span></div>
        <p class="stat-label">ayudas de ruleta, blackjack y póker ({plain["minigame_pages"]} páginas) y {plain["casino_records"]} registros de diálogo de casino (Jack y Hal).</p>
      </div>
      <div class="stat">
        <div class="stat-num">{plain["psele_lines"]}</div>
        <p class="stat-label">descripciones de selección de personajes, ahora más compactas para caber en el panel.</p>
      </div>
      <div class="stat">
        <div class="stat-num">{plain["xmb_files"]}</div>
        <p class="stat-label">metadatos XMB traducidos: título, título de partida y descripción.</p>
      </div>
    </div>
    <div class="notes-two">
      <div><h3>Copias sincronizadas</h3><p>Se actualizan los archivos sueltos, los diálogos de casino <code>m10.dat</code>/<code>m11.dat</code> y sus copias en <code>map5/dt0001.dat</code>, <code>map5/dt0002.dat</code>, <code>_m10.dat</code> y <code>_m11.dat</code>.</p></div>
      <div><h3>Aún pendiente</h3><p>Por código ya no queda texto pendiente: la última fase son las texturas con texto (título, tarjetas de capítulo, botones) y las cinemáticas.</p></div>
    </div>
  </div>
</section>

<section class="section" data-od-id="log">
  <div class="wrap">
    <div class="section-head">
      <h2>Últimos avances</h2>
      <a class="link-arrow" href="bitacora.html">Ver toda la bitácora <span aria-hidden="true">→</span></a>
    </div>
    <div class="post-grid">{latest}</div>
  </div>
</section>

<section class="cta" data-od-id="cta">
  <div class="wrap cta-inner">
    <h2>¿Encontraste algo raro o una mejor forma de decirlo?</h2>
    <p>Podés reportar una errata desde el visor o abrir un issue general. No hace falta saber programar; alcanza con indicar archivo, línea y una propuesta.</p>
    <a class="btn btn-primary" href="colaborar.html">Cómo ayudar</a>
  </div>
</section>"""
    return page("Trails 3rd ES — Traducción al español", "index.html", body)


def render_bitacora(posts: list[dict]) -> str:
    articles = []
    for post in posts:
        cover = ""
        if post["image"]:
            cover = f"""<figure class="blog-cover">
  <img src="{e(post["image"])}" alt="{e(post["image_alt"] or post["title"])}" loading="lazy">
  <figcaption class="figcaption">{e(post["image_alt"])}</figcaption>
</figure>"""
        articles.append(f"""<article class="blog-post" id="{e(post["slug"])}">
  <header class="blog-head">
    <div class="post-meta"><span class="tag">{e(post["tag"])}</span><time datetime="{e(post["date"])}">{e(post["date_display"])}</time></div>
    <h2>{e(post["title"])}</h2>
  </header>
  {cover}
  <div class="blog-body">{post["html"]}</div>
</article>""")
    body = f"""
<section class="page-hero" data-od-id="page-head">
  <div class="wrap">
    <p class="hero-kicker">Bitácora del proyecto</p>
    <h1>Avances, sin spoilers pesados.</h1>
    <p class="page-lead">Entradas breves sobre hitos de traducción, zonas del juego que se van cubriendo y capturas de cómo se ve el texto en pantalla. La bitácora se actualiza por día, no por cada tanda automática.</p>
    <p class="dark-note"><strong>Nota:</strong> las capturas corresponden a pruebas locales con una ISO propia; el repositorio no incluye archivos del juego.</p>
  </div>
</section>
<section class="section section-ice" data-od-id="timeline">
  <div class="wrap-narrow timeline">{''.join(articles)}</div>
</section>"""
    return page("Bitácora — Trails 3rd ES", "bitacora.html", body)


def render_guion(scripts: list[dict], progress: dict) -> str:
    prefixes = sorted({s["file"][0].lower() for s in scripts})
    prefix_labels = {"m": "m · historia", "t": "t · puertas", "u": "u · escenas", "c": "c · misiones", "e": "e · prólogo", "p": "p · escenas", "r": "r · registros"}
    chips = ['<button class="chip" type="button" data-prefix="all" aria-pressed="true">Todos</button>']
    for prefix in ["m", "t", "u", "c", "e", "p", "r"]:
        if prefix in prefixes:
            chips.append(f'<button class="chip" type="button" data-prefix="{prefix}" aria-pressed="false">{prefix_labels.get(prefix, prefix)}</button>')
    other = [p for p in prefixes if p not in {"m", "t", "u", "c", "e", "p", "r"}]
    if other:
        chips.append('<button class="chip" type="button" data-prefix="' + e(other[0]) + '" aria-pressed="false">otros</button>')
    body = f"""
<section class="page-hero" data-od-id="page-head">
  <div class="wrap">
    <p class="hero-kicker">Borrador abierto</p>
    <h1>Guion traducido.</h1>
    <p class="page-lead">Todo lo que ya tiene borrador en español, ordenado por archivo. Podés buscar por texto, archivo o zona, abrir un script y reportar una línea concreta. Son <strong>{progress["translated_scripts"]} scripts</strong> y <strong>{fmt_int(progress["translated_strings"])} cadenas</strong> al {e(progress["updated_display"])}.</p>
    <p class="dark-note"><strong>Importante:</strong> estos textos son borradores de IA pendientes de revisión humana. Los códigos de control se muestran atenuados; <code>&#92;x01</code> se representa como salto de línea. No hay texto japonés ni archivos del juego en este visor.</p>
  </div>
</section>
<section class="section section-ice" data-od-id="viewer">
  <div class="wrap">
    <div class="viewer-tools">
      <label class="visually-hidden" for="script-search">Buscar en el guion</label>
      <input class="search" id="script-search" type="search" placeholder="Buscar archivo, zona o texto en español…" autocomplete="off">
      <div class="chips" id="script-chips" aria-label="Filtrar por tipo de script">{''.join(chips)}</div>
    </div>
    <p class="results-count" id="results-count" aria-live="polite">Cargando guiones…</p>
    <div class="script-grid" id="script-grid"></div>
    <noscript><p class="note">El visor necesita JavaScript para cargar el índice de guiones. También podés revisar los JSON directamente en <a href="{REPO_URL}/tree/main/translation/es/scripts">translation/es/scripts</a>.</p></noscript>
  </div>
</section>
<dialog class="script-dialog" id="script-dialog" aria-labelledby="dialog-title">
  <div class="dialog-head">
    <div><h2 id="dialog-title">Guion</h2><p id="dialog-meta"></p></div>
    <button class="dialog-close" id="dialog-close" type="button" aria-label="Cerrar visor">×</button>
  </div>
  <div class="dialog-body" id="dialog-body"></div>
</dialog>"""
    return page("Guion — Trails 3rd ES", "guion.html", body, "Visor del borrador de traducción al español de Trails in the Sky the 3rd.")


def render_colaborar(progress: dict) -> str:
    body = f"""
<section class="page-hero" data-od-id="page-head">
  <div class="wrap">
    <p class="hero-kicker">Revisión humana</p>
    <h1>Tu mirada también traduce.</h1>
    <p class="page-lead">La traducción está en borrador y necesita hablantes nativos de español que lean, marquen dudas y propongan mejores formas de decir las cosas. No hace falta saber programar ni conocer el juego de memoria.</p>
    <p class="dark-note"><strong>Estado actual:</strong> {fmt_int(progress["translated_strings"])} cadenas en {progress["translated_scripts"]} scripts, todas pendientes de revisión humana ({progress["pct_spans"]:.1f}% del corpus).</p>
  </div>
</section>
<section class="section section-ice" data-od-id="colaborar">
  <div class="wrap two-col">
    <div class="prose info-card">
      <h2>Cómo reportar una errata</h2>
      <p>La forma más rápida es abrir el <a href="guion.html">visor de guion</a>, buscar el archivo o la frase y usar <strong>“Reportar esta línea”</strong>. Eso abre un issue de GitHub con el archivo, la clave y el texto actual ya cargados.</p>
      <p>Si preferís escribirlo acá, completá el formulario de la derecha: se arma un issue nuevo con el formato de errata. Podés adjuntar una captura en el mismo issue si hace falta.</p>
      <h3>Qué conviene incluir</h3>
      <ul>
        <li>Archivo y clave de la línea (por ejemplo, <code>m5513.bin:2913</code>).</li>
        <li>Texto actual y corrección propuesta.</li>
        <li>Si es un problema de tono, nombres o naturalidad, una frase breve explicando por qué.</li>
        <li>Captura solo si aporta contexto visual; evitá subir material del juego que no haga falta.</li>
      </ul>
      <h3>Otras formas de ayudar</h3>
      <ul>
        <li><strong>Revisión de lotes:</strong> leer un script completo y dejar comentarios por issue o PR.</li>
        <li><strong>Glosario y estilo:</strong> proponer ajustes en <a href="{REPO_URL}/blob/main/docs/glossary.md">docs/glossary.md</a> o <a href="{REPO_URL}/blob/main/docs/style-guide.md">docs/style-guide.md</a>.</li>
        <li><strong>QA en emulador/PSP:</strong> reportar textos cortados, códigos visibles o errores de pantalla.</li>
        <li><strong>Herramientas:</strong> mejorar validadores, fuente o builder; ver <a href="{REPO_URL}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>.</li>
      </ul>
      <p class="note"><strong>Regla del proyecto:</strong> no subas ISO, ROM, ejecutables, assets originales ni el corpus japonés completo. Solo documentación, herramientas y texto traducido propio.</p>
    </div>
    <div class="report-sheet">
      <h2>Preparar reporte</h2>
      <p class="form-note">Se abre GitHub con el título y el cuerpo del issue ya escritos. Vas a poder revisarlos antes de enviarlos.</p>
      <form id="report-form">
        <div class="field"><label for="report-file">Archivo</label><input id="report-file" name="report-file" type="text" placeholder="m5513.bin" autocomplete="off"></div>
        <div class="field"><label for="report-key">Clave / línea</label><input id="report-key" name="report-key" type="text" placeholder="m5513.bin:2913 (opcional)" autocomplete="off"></div>
        <div class="field"><label for="report-current">Texto actual</label><textarea id="report-current" name="report-current" placeholder="Pegá la línea que querés corregir"></textarea></div>
        <div class="field"><label for="report-proposal">Corrección propuesta</label><textarea id="report-proposal" name="report-proposal" placeholder="Escribí tu propuesta o describí el problema"></textarea></div>
        <div class="form-actions">
          <button class="btn btn-primary" type="submit">Abrir issue en GitHub ↗</button>
          <a class="link-arrow" href="{REPO_URL}/issues" target="_blank" rel="noopener noreferrer">Ver issues existentes ↗</a>
        </div>
        <p class="form-note form-note-end">¿Preferís GitHub directamente? <a href="{REPO_URL}/issues/new/choose" target="_blank" rel="noopener noreferrer">Crear issue en blanco ↗</a></p>
      </form>
    </div>
  </div>
</section>"""
    return page("Colaborar — Trails 3rd ES", "colaborar.html", body, "Cómo revisar y reportar erratas de la traducción al español de Trails in the Sky the 3rd.")


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    scripts, progress = load_translations()
    progress["tables"] = load_tables()
    progress["battle"] = load_battle()
    progress["ui_native"] = load_ui_native()
    progress["plain"] = load_plain()
    posts = load_blog_posts()

    (DATA_DIR / "progress.json").write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "scripts.json").write_text(json.dumps(scripts, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (DATA_DIR / "blog.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (DOCS / "index.html").write_text(render_index(progress, posts), encoding="utf-8")
    (DOCS / "bitacora.html").write_text(render_bitacora(posts), encoding="utf-8")
    (DOCS / "guion.html").write_text(render_guion(scripts, progress), encoding="utf-8")
    (DOCS / "colaborar.html").write_text(render_colaborar(progress), encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")

    print(f"Sitio generado en {DOCS}")
    print(f"  scripts: {progress['translated_scripts']} | cadenas: {progress['translated_strings']} | avance: {progress['pct_spans']}%")
    tables = progress["tables"]
    print(f"  tablas: {tables['translated_strings']} cadenas | {tables['started_tables']}/{tables['total_tables']} iniciadas | {tables['completed_tables']} completas")
    battle = progress["battle"]
    print(f"  batalla: {battle['translated_strings']} cadenas ({battle['unique_strings']} únicas) en {len(battle['files'])} archivos")
    ui_native = progress["ui_native"]
    print(f"  UI nativa: {ui_native['translated_fields']}/{ui_native['total_fields']} ranuras (+{ui_native['extra_slots']} extra)")
    plain = progress["plain"]
    print(f"  textos sueltos: psele {plain['psele_lines']} líneas | minijuegos {plain['minigame_files']} archivos/{plain['minigame_pages']} páginas | casino {plain['casino_records']} registros | XMB {plain['xmb_files']}")
    print(f"  entradas de bitácora: {len(posts)}")
    print(f"  scripts.json: {(DATA_DIR / 'scripts.json').stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
