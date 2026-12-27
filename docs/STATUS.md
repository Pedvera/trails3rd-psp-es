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
- **Fuente**: `PSP_GAME/USRDIR/data_3rd/system/pspfont.dat` = 648.616 bytes.
  - La hipótesis de "81.077 entradas de 8 bytes con 18 huecos" **no se sostiene** al inspeccionar el archivo: arranca con una cabecera de `0xC0` bytes y un bloque con cabecera `count=15240` + tabla de offsets/longitudes empaquetados (24 bits offset / 8 bits longitud) + datos comprimidos; no hay una tabla simple de mapeo de códigos.
  - `sfont.itp` (128×256, textura indexada) contiene glifos latinos ASCII y filas inferiores vacías; `ascii.itp` (128×128) y `black/white.itp` (16×16) también se decodifican con `patcher/itp.py`.
  - `tools/psp_font_es.py` es solo una propuesta tentativa; **los glifos acentuados todavía no están resueltos ni verificados en PPSSPP**.
- **Traducción (borradores IA, sin revisión humana)** (`python tools/check_es_batch.py translation/es/scripts/*.json` → 0 problemas):
  - `translation/es/scripts/e1100.json`: **22/22 spans** (diálogos secundarios de la nave). Completo.
  - `translation/es/scripts/e1110.json`: **392/426 spans** (secuencia del banquete). Pendientes: 9 líneas con ruby (`9089`, `10362`, `17875`, `22836`, `25436`, `32749`, `32823`, `36585`, `37202`), 12 líneas de cofres con placeholders `\x1f` y 13 cadenas vacías.
  - `translation/es/scripts/e1111.json`: **109/126 spans** (secuencia de la sala privada). Pendientes: 2 líneas con ruby (`13117`, `15200`), 2 menús de contraseña con letras fullwidth (`6640`, `7369`) y 13 cadenas vacías.
  - `translation/es/scripts/e1210.json`: **117/121 spans** (escena de Kevin y Ries en la Merkava). Pendientes: 3 líneas con ruby (`5134`, `7170`, `8305`) y 1 cadena vacía (`10741`).
  - Total: **640 cadenas** traducidas JP→ES neutro con códigos de control preservados; la POC aún no se reconstruyó con este lote ampliado (pendiente de PC libre para PPSSPP).
- **Pistas de fuente (experimentos locales, no commiteados)**:
  - `sfont.itp` es un atlas indexado 128×256 con glifos ASCII 8×16 (filas 4–9) y filas vacías; se pudo decodificar/modificar/reencodear (tipo 1005, `encode_falcom3`) y dibujar los 16 glifos `áéíóúüñÁÉÍÓÚÜÑ¿¡`, pero **los diálogos no usan `sfont.itp`** (al probar placeholders ASCII en diálogo se mostró el carácter ASCII original), por lo que parece destinado a menús/guardado u otra UI.
  - `ucs2jis.bin` mapea Latin-1 (`á`→JIS `0x2957`→SJIS `0x8576`, etc.), pero al insertar esos bytes en el diálogo el juego muestra un punto `•`: **`pspfont.dat` no trae esos glifos**.
  - El renderizado de diálogos depende de `pspfont.dat`; su formato sigue sin descifrarse.
- **Entorno local**: PPSSPP en `E:\Games\Emuladores\PPSSPP\PPSSPPWindows64.exe`; ISO en `E:\proyectos\Trails_in_the_sky_3\`.

- **Prueba de concepto verificada en PPSSPP (2026-12-27)**:
  - `work/prueba_prologo.iso` generada con `python tools/build_test_iso.py --iso <ISO original> --batch translation/es/scripts/e1110.json translation/es/scripts/e1210.json --output work/prueba_prologo.iso`.
  - Verificada con 2 scripts reinsertados: `e1110.bin` (apertura del prólogo: discurso del anfitrión y primera conversación con el caballero enmascarado, entonces 17 cadenas) y `e1210.bin` (escena de Kevin y Ries, 26 cadenas). Total 43 cadenas; validación de códigos de control con `tools/check_es_batch.py`: 0 problemas.
  - Verificado en PPSSPP v1.20.4 (partida nueva → Normal → sin datos de SC → narración → salón del banquete): se ven en pantalla los diálogos en español (p. ej. «Anfitrion / Gracias por acompanarnos hoy / a la fiesta de nuestra empresa, / Conrad. Muchisimas gracias.», «Caballero enmascarado / Hermann Conrad.», «Un mercader de la muerte que hizo / fortuna en la Guerra de los Cien / Dias; pese a ser advenedizo,», etc.). Capturas locales en `work/screens/` (no se commitean).
  - Limitación conocida de esta POC: los acentos y signos españoles se pliegan a ASCII (`á→a`, `ñ→n`, `¿→?`, `¡→!`, `…→...`, `─→-`) porque el renderizado de glifos acentuados aún no está implementado; las líneas se ajustan a 3 líneas por página.
  - Para automatizar las pruebas se cambió temporalmente `controls.ini` de PPSSPP y se restauró el original al terminar.

## Todavía no

- Copia legal de PC en inglés (GOG build `50438031059769469` o Steam) para usar el guion oficial como donante. **No bloquea** la extracción japonesa ni la parte técnica; sí afecta la calidad/velocidad de la traducción.
- Glifos españoles acentuados (`á é í ó ú ñ ü ¿ ¡ ü « »`) renderizados desde la fuente del juego (la POC actual usa plegado ASCII).
- Verificación en PPSSPP de la escena `e1210.bin` (Kevin y Ries): está reinsertada y validada en la ISO, pero todavía no se llegó jugando hasta ella; sí se verificaron en pantalla las cadenas de `e1110.bin`.
- Corpus de tablas de texto, batalla, UI nativa, XMB y vídeos.
- Builder en español (capa de overrides sobre `patcher/`).
- Revisión humana de los borradores de traducción.

## Próximos pasos

1. Investigar el formato real de `pspfont.dat` / `sfont.itp` para añadir glifos acentuados y signos españoles sin plegar a ASCII.
2. Extraer las tablas de texto (`data_3rd/text/*._dt`) y seguir ampliando lotes de traducción con revisión humana.
3. Llegar a `e1210.bin` dentro de PPSSPP (o con avance rápido) para verificar esa escena en pantalla.
4. Publicar el proyecto y buscar colaboradores (ver `docs/OUTREACH.md`).
5. Definir el flujo de traducción JP→ES (glosario, guía de estilo, lotes) y avanzar prólogo + menús.
