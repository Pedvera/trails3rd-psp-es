# UI de combate y textos nativos (hallazgos 2027-01-02)

Investigación a partir de capturas de la UI de combate. Todo se verificó con lectura directa de la ISO original y los módulos de `patcher/`; no se modificó la ISO.

## 1. Botones radiales de combate (攻撃 / 移動 / アーツ / クラフト / 道具 / 退却)

- Las etiquetas están **horneadas como imagen** en `PSP_GAME/USRDIR/data_3rd/battle2/systex.pkc`, miembro **`btlmenu.itp`** (256×256, CCPI/ITP 1006). El atlas tiene 12 botones (6 acciones × estado normal/seleccionado) y el marco circular.
- `systex.pkc` es un contenedor simple: secuencia de entradas `[u32 tamaño][32 bytes nombre][datos]` + 4 bytes cero finales. Está también embebido y comprimido en `start.dat` (entrada 142). El formato está implementado en `patcher/battle_packs.py` (`pkc_members`/`repack_pkc`).
- Además, `PSP_GAME/SYSDIR/BOOT.BIN` (.rodata) contiene los rótulos textuales usados como título/ventana: campos delimitados en `patcher/recipes/native-ui-recipe.json`:
  - `0x25c510` `"   アーツ   "` (slot 13 B) → cabe `   ARTES   `.
  - `0x25c520` `"  クラフト  "` → `  CRAFT   `.
  - `0x25c530` `"   道  具   "` → `  OBJETOS ` (o `  ITEMS   `).
  - `0x25c568` `"   移  動   "` → `   MOVER   `.
  - `0x25c594` `"　 攻　撃 　"` → `  ATACAR  `.
  - `0x25c3fc` `退却しますか？`, `0x25c40c` `はい`, `0x25c414` `いいえ`, `0x25c41c` `#5Cパーティは退却しました…`, `0x25c438` `チェインクラフト`, `0x25c44c` `□ボタン：詳細情報`.
- `BOOT.BIN` es un ELF MIPS con `.rodata` en archivo offset `0x2587c0`; `patcher/native_ui.py` documenta el parcheo in-place por ranuras fijas. El builder upstream escribe el mismo ELF parcheado en `BOOT.BIN` y `EBOOT.BIN`.

## 2. Título de la ventana de Artes y nombre del elemento junto al icono

- El texto `水` de `【💧水】×15】...` sale de tablas de etiquetas de elemento en `BOOT.BIN`:
  - `0x260b98..0x260bb0` (7 entradas de 4 bytes con relleno: 地 水 火 風 時 空 幻).
  - `0x263534..` (las mismas 7 etiquetas en ranuras contiguas de 3 bytes).
  - Ambas son campos de `native-ui-recipe.json`; con 3 bytes por ranura solo caben abreviaturas de 2 letras + NUL (`Ag`, `Ti`, `Fu`, `Vi`, `Tm`, `Es`, `Il`) o hay que reubicar/parchear código. El parche inglés reutiliza etiquetas inglesas de 8 bytes y modifica instrucciones (`apply_shop_element_labels` en `patcher/native_ui.py`).
- El prefijo `【💧...】×N】` y el resto del recuadro los compone la UI nativa; el texto de la descripción viene de `t_magic._dt`.

## 3. Descripciones de artes que se cortan

- Las descripciones están en `translation/es/tables/t_magic.json` (251 descripciones, formato `t_magic-v1`).
- El recuadro de batalla admite **64 caracteres por línea** (texto ASCII de ancho fijo en la UI nativa, 2 líneas). El prefijo de elemento/cantidad ocupa espacio en la línea 1 (~10-12 caracteres).
- Mediciones actuales: **193 descripciones** tienen la línea 2 con más de 64 caracteres; **94** tienen la línea 1 con más de 45. Hay que condensar las descripciones (y la línea 1 a ≤~45-48 caracteres) para que entren completas. El validador actual `check_es_tables.py` no mide longitudes de línea; conviene agregar un chequeo específico para `t_magic`.

## 4. Acento de «máximo» que se ve como tilde

- Los scripts de diálogo usan `sfont.itp` (parcheado en `start.dat` con los glifos españoles `~ ` | { } \ ^ & + < > @ $ = % *`).
- La UI de batalla/menús nativos usa la fuente del ejecutable (`libfont.prx` / `pspfont.dat`), que no fue parcheada. Por eso los placeholders de `encode_es_text` (`á→~`, `é→\``, etc.) se dibujan como símbolos literales (`m~ximo`).
- Opciones: (a) hasta parchear `pspfont.dat`, plegar a ASCII los textos que renderiza la UI nativa (p. ej. `t_magic`), manteniendo las tildes en los JSON para el futuro; o (b) investigar/parchear `pspfont.dat` (formato complejo, cabecera `0xC0`, 15.240 glifos empaquetados; `tools/psp_font_es.py` es tentativo y no verificado).

## 5. Textos de combate (nombres de enemigos, ataques, frases)

- `重甲弾` y `おらぁっ！` están en los archivos de batalla `PSP_GAME/USRDIR/data_3rd/battle/dat/dt*. _dt` (p. ej. `dt3000f4._dt`, `dt300542._dt`) y duplicados en el paquete de runtime `battle2/dtpack.da2` (FALCOM3 comprimido; al descomprimir son registros `[u32 fid][u32 tamaño][datos]`, mismo formato que `patcher/battle_packs.py:repack_records`).
- `start.dat` entry 141 embebe una copia comprimida de `dtpack.da2`; hay que actualizar ambas copias.
- El registro de combate incluye campos de texto (nombre de enemigo/ataque, descripción, frases) y punteros u16 que deben reubicarse si cambia la longitud. Los recetas `patcher/recipes/battle-text-recipe.json` (170 KB) y `battle-quotes-recipe.json` (45 KB) listan offsets de campos/punteros por archivo; las funciones de formato están en `patcher/battle_text.py` (`parse_tail`) y `patcher/battle_quotes.py` (`transplant`/relocalización u16). También existe `monsnote/monsnote.dt2` para la ficha de bestiario.
- `battle2/dtpack.da2` contiene copias de los `dt*. _dt` (p. ej. `dt3000f4._dt` en offset 147198) además de otros datos; conviene localizar cada registro por `fid` y reempacar con `repack_records` en vez de tocar bytes a ciegas.

## Próximos pasos concretos

1. Herramienta para aplicar traducciones españolas a campos de `BOOT.BIN` usando las ranuras de `native-ui-recipe.json` (empezar por combate: rótulos, mensajes de retirada, etiquetas de elemento) y escribir el ELF parcheado en `BOOT.BIN`/`EBOOT.BIN`.
2. Editar `btlmenu.itp` (CCPI 1006) y reempacar `systex.pkc` + `start.dat`.
3. Agregar validador de ancho (64/45) para `t_magic` y condensar las 193 descripciones largas; plegar placeholders a ASCII en textos de UI nativa.
4. Extraer y traducir los campos de texto de `battle/dat/dt*. _dt` + `dtpack.da2` + `monsnote.dt2` con los parser/repackers existentes.

## Actualización 2027-01-02: UI nativa integrada

Las 489 ranuras de `patcher/recipes/native-ui-recipe.json` quedaron traducidas en `tools/native_ui_es.py` (más 9 ranuras auxiliares), validadas contra el tamaño de ranura, printf y etiquetas de control. El builder las aplica en `BOOT.BIN` y `EBOOT.BIN`. Siguen pendientes las texturas con texto (`btlmenu.itp`, `c_icon1.itp`, pestañas y pantalla de título) y los minijuegos/textos sueltos.
