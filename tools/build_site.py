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
CHARACTERS = [
    {
        "id": "kevin",
        "img": "kevin.jpg",
        "name": "Kevin Graham",
        "role": "Sacerdote · protagonista",
        "desc": "Sacerdote de la Iglesia Septiana y eje de esta historia. Su mirada tranquila esconde más de una capa.",
    },
    {
        "id": "ries",
        "img": "ries.jpg",
        "name": "Ries Argent",
        "role": "Escudera de los Gralsritter",
        "desc": "Directa, leal y con un fuerte sentido del deber. Acompaña a Kevin con una determinación serena.",
    },
    {
        "id": "estelle",
        "img": "estelle.jpg",
        "name": "Estelle Bright",
        "role": "Bracer oficial de Liberl",
        "desc": "Energía, honestidad y una determinación que no se apaga. Una de las caras más reconocibles de la saga.",
    },
    {
        "id": "joshua",
        "img": "joshua.jpg",
        "name": "Joshua Bright",
        "role": "Bracer y espadachín",
        "desc": "Sereno, observador y protector con quienes aprecia. Su calma contrasta con su precisión en combate.",
    },
    {
        "id": "kloe",
        "img": "kloe.jpg",
        "name": "Kloe Rinz",
        "role": "Princesa de Liberl · estudiante",
        "desc": "Cortesía y firmeza en partes iguales. Estudia en la Academia Real Jenis y representa a la corona liberliana.",
    },
    {
        "id": "agate",
        "img": "agate.jpg",
        "name": "Agate Crosner",
        "role": "Bracer oficial · «Espada Pesada»",
        "desc": "Directo, seco y confiable en combate. Su apodo no es casualidad: cuando empuña la espada, no hay vuelta atrás.",
    },
]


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
        ("personajes.html", "Personajes"),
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
    return f"""<a class="skip-link" href="#contenido">Saltar al contenido</a>
<header class="site-header">
  <div class="wrap nav">
    <a class="brand" href="index.html" aria-label="Trails 3rd ES, inicio">
      <span class="brand-mark" aria-hidden="true">T3</span>
      <span class="brand-text"><strong>Trails 3rd ES</strong><span>Traducción fan · PSP</span></span>
    </a>
    <nav class="nav-links" aria-label="Navegación principal">{nav(current)}</nav>
  </div>
</header>"""


def footer() -> str:
    return f"""<footer class="site-footer">
  <div class="wrap footer-grid">
    <div>
      <p><strong style="color:var(--cream)">Trails 3rd ES</strong> · Traducción fan al español de <em>The Legend of Heroes: Trails in the Sky the 3rd</em> (PSP, ULJM05353 v1.01).</p>
      <p>Proyecto abierto y sin fines de lucro. No se distribuye el juego: solo herramientas, documentación y traducción propia. Textos en <strong>CC BY-SA 4.0</strong>; código del toolkit base bajo MIT.</p>
      <p>Obra original © Nihon Falcom / XSEED Games. Proyecto no oficial, sin afiliación ni respaldo.</p>
    </div>
    <div>
      <p><a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">Repositorio en GitHub ↗</a></p>
      <p><a href="{REPO_URL}/issues" target="_blank" rel="noopener noreferrer">Issues / erratas ↗</a></p>
      <p><a href="colaborar.html">Cómo colaborar</a></p>
      <p><small>Actualizado: {e(datetime.now().astimezone().strftime("%d/%m/%Y %H:%M"))}</small></p>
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
  <meta name="theme-color" content="#100d15">
  <script>document.documentElement.classList.add("js");</script>
  <link rel="stylesheet" href="assets/style.css">
</head>
<body>
<div class="read-progress" id="read-progress" aria-hidden="true"></div>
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
    cover = ""
    if p["image"]:
        cover = f'<img src="{e(p["image"])}" alt="{e(p["image_alt"] or p["title"])}" loading="lazy">'
    return f"""<a class="panel post-card" href="bitacora.html#{e(p["slug"])}">
  {cover}
  <div class="post-card-body">
    <div class="post-meta"><span class="tag">{e(p["tag"])}</span><time datetime="{e(p["date"])}">{e(p["date_display"])}</time></div>
    <h3>{e(p["title"])}</h3>
    <p>{e(p["excerpt"])}</p>
  </div>
</a>"""


def character_card(c: dict, compact: bool = False) -> str:
    cls = "character-card compact" if compact else "character-card"
    return f"""<article class="{cls}" id="{e(c["id"])}">
  <div class="character-art"><img src="assets/personajes/{e(c["img"])}" alt="Fan art de {e(c["name"])} en estilo anime" loading="lazy"></div>
  <div class="character-copy">
    <h3>{e(c["name"])}</h3>
    <p class="character-role">{e(c["role"])}</p>
    <p class="character-desc">{e(c["desc"])}</p>
  </div>
</article>"""


def render_personajes(progress: dict) -> str:
    cards = "\n".join(character_card(c) for c in CHARACTERS)
    body = f"""
<section class="page-head">
  <div class="wrap reveal">
    <span class="eyebrow">Galería de personajes</span>
    <h1>Caras de la historia.</h1>
    <p>Una primera tanda de retratos en estilo anime de los personajes principales de <em>Trails in the Sky the 3rd</em>. Son fan art original generada con Gemini para el sitio, no arte oficial del juego; se irán sumando más caras a medida que avance el proyecto.</p>
    <div class="notice"><span class="notice-dot" aria-hidden="true"></span><span>Retratos ilustrativos para acompañar la traducción. Los nombres y roles se mantienen según el glosario del proyecto; el arte oficial pertenece a Nihon Falcom / XSEED Games.</span></div>
  </div>
</section>
<section class="section" style="padding-top:.8rem">
  <div class="wrap">
    <div class="character-grid reveal">{cards}</div>
    <p class="muted" style="margin-top:1.4rem;font-size:.84rem">¿Falta tu personaje favorito? Se puede ampliar la galería con Tita, Olivier, Scherazard, Zin, Anelace, Julia y el resto del elenco.</p>
  </div>
</section>"""
    return page("Personajes — Trails 3rd ES", "personajes.html", body, "Fan art en estilo anime de los personajes principales de Trails in the Sky the 3rd.")


def render_index(progress: dict, posts: list[dict]) -> str:
    p = progress
    circle_r = 104
    circumference = 2 * 3.141592653589793 * circle_r
    offset = circumference * (1 - p["pct_spans"] / 100)
    latest = "\n".join(post_card(post) for post in posts[:3])
    bars = []
    for idx, item in enumerate(p["by_prefix"]):
        bars.append(f"""<div class="bar-row">
  <span class="bar-name">{e(item["prefix"])}</span>
  <div class="bar-track" title="{e(item["label"])}: {fmt_int(item["strings"])} de {fmt_int(item["corpus_spans"])} spans"><div class="bar-fill" style="--bar-scale:{max(item["pct"] / 100, 0.012):.4f};--bar-delay:{idx * 70}ms"></div></div>
  <span class="bar-val">{fmt_int(item["strings"])} · {item["pct"]:.1f}%</span>
</div>""")
    body = f"""
<section class="hero">
  <div class="hero-bg" aria-hidden="true"><img src="assets/arte/taller-gemini.jpg" alt=""></div>
  <div class="wrap hero-grid">
    <div class="hero-enter">
      <span class="eyebrow">Fan translation · japonés → español</span>
      <h1>Trails in the Sky the 3rd,<br>en español.</h1>
      <p class="hero-lead">Un proyecto abierto para traducir al español neutro el tercer capítulo de la trilogía de Liberl en PSP. Acá podés seguir el avance, leer la bitácora y revisar el borrador completo del guion.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="guion.html">Explorar el guion →</a>
        <a class="btn" href="colaborar.html">Reportar una errata</a>
      </div>
      <div class="notice"><span class="notice-dot" aria-hidden="true"></span><span><strong>Borrador abierto:</strong> todos los textos son borradores asistidos por IA y quedan pendientes de revisión humana. Tu ojo crítico es parte del proceso.</span></div>
    </div>
    <aside class="panel progress-card" aria-label="Progreso global">
      <div class="ring" role="img" aria-label="Avance global: {p["pct_spans"]}%">
        <svg viewBox="0 0 240 240" aria-hidden="true">
          <circle class="ring-track" cx="120" cy="120" r="{circle_r}"></circle>
          <circle class="ring-fill" cx="120" cy="120" r="{circle_r}" stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{offset:.2f}" style="--ring-circ:{circumference:.2f};--target-offset:{offset:.2f}"></circle>
        </svg>
        <div class="ring-label"><span class="ring-pct">{p["pct_spans"]:.1f}%</span><span class="ring-sub">del corpus</span></div>
      </div>
      <div class="progress-meta">
        <div><strong>{fmt_int(p["translated_strings"])}</strong>cadenas traducidas</div>
        <div><strong>{p["translated_scripts"]} / {p["total_files"]}</strong>scripts iniciados</div>
      </div>
      <p class="muted" style="margin:0;font-size:.76rem">Actualizado: {e(p["updated_display"])}</p>
    </aside>
  </div>
  <div class="wrap">
    <div class="stat-grid reveal" aria-label="Resumen de avance">
      <div class="panel stat"><span class="stat-value">{fmt_int(p["translated_strings"])}</span><span class="stat-label">Cadenas en borrador</span><span class="stat-note">100% pendiente de revisión humana</span></div>
      <div class="panel stat"><span class="stat-value">{p["translated_scripts"]} <small style="font-size:.55em;color:var(--muted)">de {p["total_files"]}</small></span><span class="stat-label">Scripts iniciados</span><span class="stat-note">{p["pct_scripts"]:.1f}% del total de archivos</span></div>
      <div class="panel stat"><span class="stat-value">{fmt_int(p["remaining_spans"])}</span><span class="stat-label">Spans restantes</span><span class="stat-note">sobre {fmt_int(p["total_spans"])} del corpus</span></div>
      <div class="panel stat"><span class="stat-value">{p["pct_spans"]:.1f}%</span><span class="stat-label">Avance global</span><span class="stat-note">medido sobre spans del guion</span></div>
    </div>
  </div>
</section>

<section class="section" style="padding-top:2.4rem">
  <div class="wrap">
    <div class="atelier reveal">
      <figure class="atelier-figure">
        <img src="assets/arte/mapa-gemini.jpg" alt="Mapa antiguo dibujado a mano con brújula de latón, sello de lacre, pluma y tintero sobre terciopelo borgoña" loading="lazy">
        <figcaption>El taller de traducción: mapa de trabajo generado con Gemini para el sitio; no es una captura del juego.</figcaption>
      </figure>
      <div class="atelier-side">
        <blockquote class="pull-quote">«Cada tanda elige un script, traduce sus cadenas, valida los códigos de control y deja el borrador listo para que alguien lo revise.»<footer>El proceso detrás del contador</footer></blockquote>
        <figure class="atelier-mini">
          <img src="assets/arte/taller-gemini.jpg" alt="Escritorio nocturno con monitor CRT retro mostrando código, consola portátil, libros y una lámpara cálida" loading="lazy">
          <figcaption>Del texto extraído al borrador revisable. Imagen generada con Gemini para el sitio.</figcaption>
        </figure>
        <div class="panel">
          <h3>Un guion, tres capas</h3>
          <p><strong>Extracción y corpus:</strong> los spans del guion japonés marcan el total. <strong>Traducción:</strong> las cadenas en español viven en archivos JSON versionados. <strong>Revisión:</strong> cada línea se puede abrir, leer y reportar desde el visor.</p>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head reveal">
      <div><p class="section-kicker">Panorama</p><h2>Avance por tipo de script</h2></div>
      <p>El contador global suma todas las cadenas traducidas y las compara con los {fmt_int(CORPUS_TOTAL_SPANS)} spans extraídos del guion japonés. Las barras muestran cuánto se avanzó en cada prefijo de archivo.</p>
    </div>
    <div class="two-col">
      <div class="panel prefix-bars reveal" aria-label="Avance por prefijo de archivo">
        {''.join(bars)}
      </div>
      <div class="stack">
        <div class="panel highlight reveal" style="--delay:80ms">
          <span class="num">01</span>
          <h3>Tablero transparente</h3>
          <p>Los números salen directo de <code>translation/es/scripts/*.json</code>: qué scripts existen, cuántas cadenas tienen y qué porcentaje representan. Nada de capturas de pantalla estáticas como única fuente.</p>
        </div>
        <div class="panel highlight reveal" style="--delay:160ms">
          <span class="num">02</span>
          <h3>Guion abierto a revisión</h3>
          <p>El <a href="guion.html">visor de guion</a> permite leer todos los borradores, buscar por texto o archivo y abrir un issue de GitHub desde una línea concreta.</p>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head reveal">
      <div><p class="section-kicker">Personajes</p><h2>Caras de la historia</h2></div>
      <a class="btn btn-ghost" href="personajes.html">Ver los seis personajes →</a>
    </div>
    <div class="character-strip reveal">
      {''.join(character_card(c, compact=True) for c in CHARACTERS[:3])}
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head reveal">
      <div><p class="section-kicker">Bitácora</p><h2>Últimos avances</h2></div>
      <a class="btn btn-ghost" href="bitacora.html">Ver toda la bitácora →</a>
    </div>
    <div class="post-list reveal">{latest}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="panel" style="padding:clamp(1.3rem,3vw,2rem);display:flex;gap:1.2rem;align-items:center;justify-content:space-between;flex-wrap:wrap">
      <div style="max-width:44rem"><p class="section-kicker" style="margin-top:0">Colaborar</p><h2 style="margin-bottom:.25rem">¿Encontraste algo raro o una mejor forma de decirlo?</h2><p class="muted" style="margin:0">Podés reportar una errata desde el visor o abrir un issue general. No hace falta saber programar; alcanza con indicar archivo, línea y una propuesta.</p></div>
      <a class="btn btn-primary" href="colaborar.html">Cómo ayudar →</a>
    </div>
  </div>
</section>"""
    return page("Trails 3rd ES — Traducción al español", "index.html", body)


def render_bitacora(posts: list[dict]) -> str:
    articles = []
    for post in posts:
        cover = ""
        if post["image"]:
            cover = f"""<figure class="blog-cover" style="margin-left:0;margin-right:0">
  <img src="{e(post["image"])}" alt="{e(post["image_alt"] or post["title"])}" loading="lazy">
  <figcaption class="figcaption">{e(post["image_alt"])}</figcaption>
</figure>"""
        articles.append(f"""<article class="panel blog-post reveal" id="{e(post["slug"])}">
  <header>
    <div class="post-meta"><span class="tag">{e(post["tag"])}</span><time datetime="{e(post["date"])}">{e(post["date_display"])}</time></div>
    <h2>{e(post["title"])}</h2>
  </header>
  {cover}
  <div class="blog-body">{post["html"]}</div>
</article>""")
    body = f"""
<section class="page-head">
  <div class="wrap reveal">
    <span class="eyebrow">Bitácora del proyecto</span>
    <h1>Avances, sin spoilers pesados.</h1>
    <p>Entradas breves sobre hitos de traducción, zonas del juego que se van cubriendo y capturas de cómo se ve el texto en pantalla. La bitácora se actualiza por día, no por cada tanda automática.</p>
    <div class="notice"><span class="notice-dot" aria-hidden="true"></span><span>Las capturas corresponden a pruebas locales con una ISO propia; el repositorio no incluye archivos del juego.</span></div>
  </div>
</section>
<section class="section" style="padding-top:1rem">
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
<section class="page-head">
  <div class="wrap reveal">
    <span class="eyebrow">Borrador abierto</span>
    <h1>Guion traducido.</h1>
    <p>Todo lo que ya tiene borrador en español, ordenado por archivo. Podés buscar por texto, archivo o zona, abrir un script y reportar una línea concreta. Son <strong>{progress["translated_scripts"]} scripts</strong> y <strong>{fmt_int(progress["translated_strings"])} cadenas</strong> al {e(progress["updated_display"])}.</p>
    <div class="notice"><span class="notice-dot" aria-hidden="true"></span><span><strong>Importante:</strong> estos textos son borradores de IA pendientes de revisión humana. Los códigos de control se muestran atenuados; <code>\x01</code> se representa como salto de línea. No hay texto japonés ni archivos del juego en este visor.</span></div>
  </div>
</section>
<section class="section" style="padding-top:.8rem">
  <div class="wrap">
    <div class="viewer-tools">
      <label class="skip-link" for="script-search">Buscar en el guion</label>
      <input class="search" id="script-search" type="search" placeholder="Buscar archivo, zona o texto en español…" autocomplete="off">
      <div class="chips" id="script-chips" aria-label="Filtrar por tipo de script">{''.join(chips)}</div>
    </div>
    <p class="results-count" id="results-count" aria-live="polite">Cargando guiones…</p>
    <div class="script-grid" id="script-grid"></div>
    <noscript><p class="notice">El visor necesita JavaScript para cargar el índice de guiones. También podés revisar los JSON directamente en <a href="{REPO_URL}/tree/main/translation/es/scripts">translation/es/scripts</a>.</p></noscript>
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
<section class="page-head">
  <div class="wrap reveal">
    <span class="eyebrow">Revisión humana</span>
    <h1>Tu mirada también traduce.</h1>
    <p>La traducción está en borrador y necesita hablantes nativos de español que lean, marquen dudas y propongan mejores formas de decir las cosas. No hace falta saber programar ni conocer el juego de memoria.</p>
    <div class="notice"><span class="notice-dot" aria-hidden="true"></span><span>Estado actual: <strong>{fmt_int(progress["translated_strings"])} cadenas</strong> en {progress["translated_scripts"]} scripts, todas pendientes de revisión humana ({progress["pct_spans"]:.1f}% del corpus).</span></div>
  </div>
</section>
<section class="section" style="padding-top:1rem">
  <div class="wrap two-col prose">
    <div>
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
      <div class="notice"><span class="notice-dot" aria-hidden="true"></span><span><strong>Regla del proyecto:</strong> no subas ISO, ROM, ejecutables, assets originales ni el corpus japonés completo. Solo documentación, herramientas y texto traducido propio.</span></div>
    </div>
    <div class="panel report-form">
      <h2 style="margin:0 0 .2rem">Preparar reporte</h2>
      <p class="form-note">Se abre GitHub con el título y el cuerpo del issue ya escritos. Vas a poder revisarlos antes de enviarlos.</p>
      <form id="report-form">
        <div class="field"><label for="report-file">Archivo</label><input id="report-file" name="report-file" type="text" placeholder="m5513.bin" autocomplete="off"></div>
        <div class="field"><label for="report-key">Clave / línea</label><input id="report-key" name="report-key" type="text" placeholder="m5513.bin:2913 (opcional)" autocomplete="off"></div>
        <div class="field"><label for="report-current">Texto actual</label><textarea id="report-current" name="report-current" placeholder="Pegá la línea que querés corregir"></textarea></div>
        <div class="field"><label for="report-proposal">Corrección propuesta</label><textarea id="report-proposal" name="report-proposal" placeholder="Escribí tu propuesta o describí el problema"></textarea></div>
        <div style="display:flex;gap:.6rem;flex-wrap:wrap;align-items:center">
          <button class="btn btn-primary" type="submit">Abrir issue en GitHub ↗</button>
          <a class="btn btn-ghost" href="{REPO_URL}/issues" target="_blank" rel="noopener noreferrer">Ver issues existentes ↗</a>
        </div>
        <p class="form-note">¿Preferís GitHub directamente? <a href="{REPO_URL}/issues/new/choose" target="_blank" rel="noopener noreferrer">Crear issue en blanco ↗</a></p>
      </form>
    </div>
  </div>
</section>"""
    return page("Colaborar — Trails 3rd ES", "colaborar.html", body, "Cómo revisar y reportar erratas de la traducción al español de Trails in the Sky the 3rd.")


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    scripts, progress = load_translations()
    posts = load_blog_posts()

    (DATA_DIR / "progress.json").write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "scripts.json").write_text(json.dumps(scripts, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (DATA_DIR / "blog.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (DOCS / "index.html").write_text(render_index(progress, posts), encoding="utf-8")
    (DOCS / "bitacora.html").write_text(render_bitacora(posts), encoding="utf-8")
    (DOCS / "guion.html").write_text(render_guion(scripts, progress), encoding="utf-8")
    (DOCS / "colaborar.html").write_text(render_colaborar(progress), encoding="utf-8")
    (DOCS / "personajes.html").write_text(render_personajes(progress), encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")

    print(f"Sitio generado en {DOCS}")
    print(f"  scripts: {progress['translated_scripts']} | cadenas: {progress['translated_strings']} | avance: {progress['pct_spans']}%")
    print(f"  entradas de bitácora: {len(posts)}")
    print(f"  scripts.json: {(DATA_DIR / 'scripts.json').stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
