# Estado del proyecto

Actualizado: 2026-12-27

## Verificado (con comandos y evidencia)

- **ISO de trabajo**: `Eiyuu Densetsu - Sora no Kiseki the 3rd (Japan).iso` (ULJM05353 v1.01), 1582,3 MB.
  - SHA-256: `6e839745322286a4587767a260cb86cbd2bf8d77baaec272c73780c600b939e8` (= `BASE_HASH` del toolkit upstream).
  - 12.359 entradas ISO; 12.305 bajo `PSP_GAME/USRDIR/data_3rd/`.
  - **395/395** scripts `.mc1/*.bin` coinciden con `patcher/recipes/scripts.json` (SHA-256).
  - **5/5** archivos de `plain-text-recipe.json` coinciden.
  - Verificación reproducible: `python tools/iso_verify.py --iso <ruta>`.
- **Guion japonés**:
  - 395 scripts parseados con `patcher/scena.py`: 0 fallos.
  - 23.628 spans de texto: 19.935 `text` (diálogo/opciones) y 3.693 `string` (cadenas/menús).
  - 1.364.669 bytes de texto japonés (Shift-JIS/cp932) en guiones.
  - Ver `tools/extract_jp_scripts.py`.
- **Fuente**: `PSP_GAME/USRDIR/data_3rd/system/pspfont.dat` = 648.616 bytes = 81.077 entradas de 8 bytes.
  - 18 entradas vacías (`0xCCCCCCCC`): índices 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 23.
  - Misma estructura que SC (ver `docs/research/prior-art.md`, repo de Jcgarval): los índices de entrada sirven como código de byte para glifos extra.
  - Propuesta inicial de mapeo en `tools/psp_font_es.py`; **pendiente verificar en PPSSPP**.
- **Entorno local**: PPSSPP en `E:\Games\Emuladores\PPSSPP\PPSSPPWindows64.exe`; ISO en `E:\proyectos\Trails_in_the_sky_3\`.

- **Primer lote de traducción (borrador IA, sin revisión humana)**: `translation/es/scripts/e1210.json` — apertura del prólogo (`e1210.bin`), 26 cadenas traducidas JP→ES neutro conservando códigos de control; validado con `tools/check_es_batch.py` (0 problemas). Pendiente: revisión humana y prueba en ISO/PPSSPP.

## Todavía no

- Copia legal de PC en inglés (GOG build `50438031059769469` o Steam) para usar el guion oficial como donante. **No bloquea** la extracción japonesa ni la parte técnica; sí afecta la calidad/velocidad de la traducción.
- Prueba de fuente con tildes en PPSSPP (requiere construir una ISO de prueba en `work/`).
- Corpus de tablas de texto, batalla, UI nativa, XMB y vídeos.
- Builder en español (capa de overrides sobre `patcher/`).

## Próximos pasos

1. Extraer el corpus japonés local (`work/corpus/jp_scripts.jsonl`) y las tablas de texto (`data_3rd/text/*._dt`).
2. Construir una ISO de prueba con `pspfont.dat` modificado + una cadena española de prueba; validar tildes en PPSSPP.
3. Publicar el proyecto y buscar colaboradores (ver `docs/OUTREACH.md`).
4. Definir el flujo de traducción JP→ES (glosario, guía de estilo, lotes) y empezar por prólogo + menús.
