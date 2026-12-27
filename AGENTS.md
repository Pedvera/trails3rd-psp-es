# AGENTS.md — Guía para agentes y colaboradores técnicos

Proyecto: traducción fan al español de *The Legend of Heroes: Trails in the Sky the 3rd* (PSP, `ULJM05353` v1.01).

## Reglas no negociables

- **Nunca** commitear datos del juego: ISO, ROM, ejecutables, assets, `pspfont.dat`, corpus original completo (japonés o inglés), scripts extraídos, capturas con texto original masivo. Todo lo local va en `work/` (ignorado por Git).
- El repo solo contiene: herramientas propias, documentación, nuestras traducciones españolas y tests sin datos del juego.
- El parche final se distribuye como `.xdelta`/instalador; nunca una ISO.
- No copiar código de repos sin licencia compatible (`Jcgarval/traduccion-trails-sc-psp` es solo referencia; `stepigor` es MIT y se mantiene su aviso).
- Traducción: **español neutro**, respetando `docs/glossary.md` y `docs/style-guide.md`. Borradores de IA deben quedar marcados como tales hasta revisión humana.

## Estado verificado (2026-12-27)

- ISO local: `E:\proyectos\Trails_in_the_sky_3\Eiyuu Densetsu - Sora no Kiseki the 3rd (Japan).iso`; SHA-256 `6e839745…b939e8` = `BASE_HASH` de `patcher/builder.py`.
- 395/395 scripts y 5/5 plain-text coinciden con las recetas de `patcher/recipes/`. Ver `tools/iso_verify.py`.
- `patcher/scena.py` parsea los 395 scripts japoneses sin fallos: 23.628 spans (19.935 `text` + 3.693 `string`), 1.364.669 bytes.
- `data_3rd/system/pspfont.dat`: 81.077 entradas × 8 bytes; 18 huecos en índices 2-7, 10-15, 18-23; ver `tools/psp_font_es.py`.
- PPSSPP: `E:\Games\Emuladores\PPSSPP\PPSSPPWindows64.exe`.

## Herramientas

```
python tools/iso_verify.py --iso "<ruta ISO>"          # verifica hash y recetas
python tools/extract_jp_scripts.py --iso "<ruta ISO>"  # escribe work/corpus/jp_scripts.jsonl + resumen
python tools/psp_font_es.py --check                    # prueba unitaria del mapeo de glifos
python tools/psp_font_es.py --iso "<ISO>" --output work/test_font.iso   # ISO de prueba con fuente ES
python -m unittest discover -s tests -v
```

## Estructura

- `patcher/`, `patch.py`: toolkit upstream MIT (no tocar recetas; cambios compatibles).
- `tools/`: utilidades propias.
- `docs/`: estado, roadmap, glosario, estilo, investigación, difusión.
- `translation/`: datos de traducción propios (aún vacío en M0).
- `tests/`: pruebas sin datos del juego.
- `work/`: local, ignorado por Git.

## Flujo de trabajo

1. Leer `docs/STATUS.md`, `docs/ROADMAP.md` y `docs/research/prior-art.md`.
2. Un cambio por PR/issue; describir qué se probó y con qué evidencia.
3. Si se agrega una verdad técnica (formato, offset, capacidad), documentarla en `docs/` y dejar el comando que la demuestra.
4. Para difusión/colaboración, usar `docs/OUTREACH.md`; nunca pedir archivos del juego.
