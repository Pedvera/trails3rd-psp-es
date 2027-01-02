# Tablas de texto (`data_3rd/text/*._dt`)

Inventario local: `work/text_tables_inventory.json` (generado con `tools/text_tables.py extract` y análisis CP932).

## Inventario inicial (59 archivos)

- **41** tienen cadenas japonesas legibles directamente en CP932/Shift-JIS (libros `t_book*`, misiones `t_quest`, magia `t_magic`, textos de objetos `t_ittxt*`, pesca `t_fish`, cocina `t_cook2`, quiz `t_quiz*`, ciudad `t_town`, etc.).
- **18** no muestran texto japonés legible directo (`t_bgmtbl`, `t_book00`, `t_btrev`, `t_btset2`, `t_chrpos`, `t_crfget`, `t_dropit`, `t_face`, `t_kage`, `t_magqrt`, `t_mg0500`, `t_mmt`, `t_msas`, `t_orb`, `t_quartz`, `t_se`, `t_sltget`, `t_world`). Pueden ser tablas numéricas, tablas con texto referenciado desde otro archivo o formatos pendientes de descifrar.

## `t_fish._dt` — formato descifrado (`t_fish-v1`)

Tamaño original: **9.499 bytes**. Todas las cadenas son CP932 terminadas en NUL y los punteros son **u16 little-endian absolutos** desde el inicio del archivo.

Layout:

1. `0x0000..0x0F66`: **26 registros de pez** de `0x3C` bytes. Cada registro tiene un puntero u16 a su descripción en el offset `+0x0C`.
2. `0x0F66..0x1E28`: **26 descripciones de pez**, cada una terminada en un único NUL.
3. `0x1E28..0x1EC8`: bloque binario de punteros:
   - `+0x00` (`0x1E28`): u16 al texto de selección de caña (`0x1EC8`).
   - `+0x02` (`0x1E2A`): **79 punteros u16** a las 51 cadenas de frases/prompt de pesca (con repeticiones).
4. `0x1EC8..0x1EF2`: **1 prompt** (texto de selección de caña) seguido de NUL y dos bytes de relleno cero.
5. `0x1EF2..0x251B` (EOF): **51 frases** de la pesca (incluye 4 cadenas marcador `\u3000\x02` para ranuras sin usar). Cada cadena lleva NUL + dos bytes de relleno cero (`\0\0\0` en total), incluida la última.

Total de entradas extraídas: **78** (26 descripciones + 1 prompt + 47 frases traducibles + 4 marcadores).

Reempaquetado (`tools/text_tables.py`):

- Reemplaza solo las cadenas indicadas en el JSON de traducción; conserva el bloque de registros y los bytes binarios.
- Recalcula todos los punteros u16 (descripciones, prompt y 79 entradas de la tabla de frases) y comprueba que no superen `0xFFFF`.
- Las traducciones se codifican con el mismo plegado ASCII/placeholders de la fuente española que los scripts (`tools/text_tables.py: encode_es_text`), dejando los caracteres de control como bytes reales.
- `roundtrip` con traducciones vacías reconstruye el archivo **byte a byte idéntico** al original.

Estado de traducción: `translation/es/tables/t_fish.json` con **74 cadenas** (prompt + 47 frases + 26 descripciones de peces), `ai_draft_pending_human_review`, validado con `tools/check_es_tables.py` (0 problemas). Quedan solo los 4 marcadores `\\u3000\\x02` no traducibles de ranuras vacías.

Pendiente de verificación en PPSSPP: confirmar que las tablas usan la misma fuente `sfont_es.itp` y que el texto en español entra en los cuadros de diálogo; todavía no se insertó `t_fish._dt` en una ISO.

## Comandos

```powershell
python tools/text_tables.py roundtrip --iso "<ISO>" --table t_fish._dt
python tools/text_tables.py extract  --iso "<ISO>" --table t_fish._dt --out work/t_fish_entries.json
python tools/text_tables.py repack   --iso "<ISO>" --table t_fish._dt --json translation/es/tables/t_fish.json --out work/t_fish_es._dt
python tools/check_es_tables.py --iso "<ISO>" translation/es/tables/t_fish.json
```


## `t_cook2._dt` — formato descifrado (`t_cook2-v1`)

Tamaño original: **9.181 bytes**. Cabecera de **100 punteros u16** little-endian (200 bytes) a registros de longitud variable; cada registro termina en `nombre\0descripción\0` y puede incluir bytes de icono/control antes del nombre visible. El tool separa esos bytes de prefijo, traduce solo el texto visible y recalcula la tabla de punteros. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **123** (61 nombres + 62 descripciones, incluidas recetas dummy 077–097 y la etiqueta `説明`).

Estado: `translation/es/tables/t_cook2.json` con **123 cadenas** (todas las entradas de la tabla, recetas 0–97), `ai_draft_pending_human_review`, 0 problemas. Tabla completa.


## `t_ittxt2._dt` — formato de registros (`records-v1`)

Tamaño original: **37.036 bytes**. Cabecera de **651 punteros u16** (1.302 bytes) a registros de longitud variable. Cada registro tiene una **cabecera fija de 8 bytes** formada por 4 bytes de ID de objeto + 4 bytes de prefijo de icono/control (que pueden contener bytes NUL) y a continuación `nombre\0descripción\0` en CP932. El parser/repacker propio `t_ittxt2-v2` conserva la cabecera de 8 bytes cruda y recalcula solo los punteros superiores; `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **388** (189 nombres con texto japonés + 199 descripciones; el resto son registros dummy `NON_ITEM`/`NO_ITEM`). Nota: la versión anterior del parser localizaba el prefijo con `rfind` de NUL y fallaba con prefijos que contenían NUL (`r142:name`, `r328:name`); el parser v2 usa la cabecera fija de 8 bytes.

Estado: `translation/es/tables/t_ittxt2.json` con **388 cadenas** (lotes 1-8: tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 37.036 -> 41.378 bytes.

## `t_ittxt._dt` — formato de registros con punteros internos (`t_ittxt-v1`)

Tamaño original: **47.046 bytes**. Cabecera de **783 punteros u16** little-endian (1.566 bytes) a registros de longitud variable. Cada registro se almacena como `prefijo/ID de 4 bytes crudos + u16 offset_nombre + u16 offset_descripción + nombre\0 + descripción\0`; todos los offsets son absolutos u16 desde el inicio del archivo. Los registros están almacenados en orden físico distinto al índice de la tabla superior (por eso la lista de punteros no es monótona), pero cada uno es contiguo y termina en NUL. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **992** (523 nombres + 469 descripciones con texto japonés; el resto son registros dummy/sin japonés como `--`).

Estado: `translation/es/tables/t_ittxt.json` con **992 cadenas** (lotes 1-18: tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 47.046 -> 61.998 bytes, dentro del rango de punteros u16 (`0xFFFF`).

Nota: los 34 marcadores de desarrollo/dummy (`■ボツ`, nombres con `▼` y descripciones `番号移動`) se normalizaron a texto legible en español (`Descartado`, nombres descriptivos, `Remisión de número`) sin los símbolos iniciales, para evitar caracteres no codificables por la fuente española; no son texto visible normal del juego.

## `t_magic._dt` — artes y magias (`t_magic-v1`)

Tamaño original: **37.409 bytes**. Cabecera de **405 punteros u16** little-endian (810 bytes) a registros de longitud variable. Cada registro tiene una cabecera binaria de **0x20 bytes**; en `+0x1c` y `+0x1e` lleva dos punteros u16 absolutos al nombre y la descripción, que comienzan en `+0x20` y terminan en NUL (`nombre\0descripción\0`). El resto de la cabecera se conserva crudo (datos de coste, elemento, potencia, etc.). Los registros están almacenados en orden físico distinto al índice de la tabla superior, pero cada uno es contiguo y no tiene relleno al final. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **505** con texto japonés (254 nombres + 251 descripciones; el resto son etiquetas de sistema/ranuras de reserva como `予約` o espacios).

Estado: `translation/es/tables/t_magic.json` con **505 cadenas** (lotes 1-9: tabla completa), `ai_draft_pending_human_review`, 0 problemas; 0 entradas JP restantes. Repack de prueba: 37.409 -> 49.108 bytes, dentro del rango u16 (`0xFFFF`).

## `t_name._dt` — nombres de personajes (`t_name-v1`)

Tamaño original: **5.320 bytes**. Cabecera de **116 punteros u16** little-endian; el primer puntero coincide con el tamaño de cabecera (`0xE8`). El bloque 0 (`0xE8..0xEA`) es un alias u16 de 2 bytes que apunta a un subregistro (el nombre en blanco). Los bloques 1-115 contienen uno o varios subregistros: cabecera binaria cruda de **0x20 bytes** + **ID de nombre de 2 bytes** (puede contener un byte NUL, por lo que no se puede buscar el NUL del nombre desde el inicio) + nombre visible CP932 terminado en NUL. La mayoría de bloques tiene un subregistro; el bloque 114 contiene dos (`姫クローゼ` y `ヨシュア`) y el 115 dos nombres en blanco. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **96** nombres con texto japonés (71 textos únicos); 19 marcadores `--------` y 2 espacios se conservan crudos. El repack recalcula los punteros superiores, el alias del bloque 0 y respeta cabeceras e IDs.

Estado: `translation/es/tables/t_name.json` con **96 cadenas** (tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 5.320 -> 5.239 bytes; 0 nombres japoneses restantes.

## `t_world2._dt` — lugares del mapa (`t_world2-v1`)

Tamaño original: **1.500 bytes**. Cabecera de **65 punteros u16** little-endian (el primero coincide con el tamaño de cabecera, `0x82`) a registros contiguos. Cada registro consta de **8 bytes crudos** (ID + coordenadas/indicadores del mapa) + nombre CP932 terminado en NUL + **1 byte NUL de relleno**. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **65** nombres de lugares; el repack recalcula los punteros superiores y conserva la cabecera de cada registro.

Estado: `translation/es/tables/t_world2.json` con **65 cadenas** (tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 1.500 -> 1.800 bytes; 0 nombres japoneses restantes.

## `t_quest._dt` — misiones y puertas (`t_quest-v1`)

Tamaño original: **34.929 bytes**. Cabecera de **67 punteros u16** little-endian a registros. Cada registro tiene una **cabecera cruda de 0x12 bytes**, seguida de **18 punteros u16 internos** a textos situados tras la tabla. La mayoría de destinos son cadenas CP932 terminadas en NUL; otros son **fragmentos crudos sin NUL** (por ejemplo un espacio inicial) que se comparten como prefijo con la cadena siguiente (`ptr` al espacio y `ptr+1` a la cadena). El handler `t_quest-v1` modela los destinos únicos como átomos ordenados, conserva los fragmentos crudos y recalcula todos los punteros internos y superiores; `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **547** cadenas con texto japonés.

Estado: `translation/es/tables/t_quest.json` con **547 cadenas** (lotes 1-10: tabla completa), `ai_draft_pending_human_review`, 0 problemas; 0 entradas JP restantes. Repack de prueba: 34.929 -> 43.635 bytes.

## `t_memo._dt` — historial y etiquetas de menú (`t_memo-v1`)

Tamaño original: **1.858 bytes**. Cabecera de **93 punteros u16** little-endian a registros contiguos. Cada registro tiene una **cabecera cruda de 6 bytes** + etiqueta CP932 terminada en NUL. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **68** etiquetas con texto japonés (historial, orbment, técnicas, cadenas, orden de acción, estados, cocina, nombres de menús, preceptos, artes y circuitos); 25 registros en blanco/espacios se conservan crudos. El repack recalcula los punteros superiores y conserva las cabeceras.

Estado: `translation/es/tables/t_memo.json` con **68 cadenas** (tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 1.858 -> 2.295 bytes; 0 etiquetas japonesas restantes.

## `t_chain._dt` — frases de combate/cadena (`t_chain-v1`)

Tamaño original: **1.667 bytes**. Cabecera de **0x38 bytes**; le sigue una tabla de **40 punteros u64** (u32 + 4 bytes en cero) en `0x38..0x178` y **40 registros** contiguos de `cabecera cruda de 8 bytes + frase CP932 terminada en NUL`. La cabecera contiene en `+6` un u16 con la dirección de una segunda tabla de **20 punteros u16**, seguida de **20 registros** más con el mismo formato. El orden de los punteros no coincide con el orden físico de los registros. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **59** frases japonesas (un registro `ＯＫ！` se mantiene crudo). El repack recalcula ambas tablas, el puntero de cabecera `+6` y conserva las cabeceras de 8 bytes.

Estado: `translation/es/tables/t_chain.json` con **59 cadenas** (tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 1.667 -> 1.653 bytes; 0 frases japonesas restantes.

## `t_town._dt` — lugares y tiendas (`t_town-v1`)

Tamaño original: **8.971 bytes**. Cabecera con tabla superior de **225 punteros u16** (el primero apunta a la subtabla); a continuación una **subtabla de 226 punteros u16** (`0x1C2..0x386`) y dos bloques de cadenas CP932 terminadas en NUL: el bloque 1 (224 destinos de la tabla superior) desde `0x386` y el bloque 2 (226 destinos de la subtabla) desde `0x12F1`. Cada cadena va seguida de NUL y de **bytes crudos de separación/relleno** hasta el siguiente destino; el handler los conserva verbatim y recalcula ambas tablas de punteros. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **414** etiquetas con texto japonés (223 del bloque 1 + 191 del bloque 2).

Estado: `translation/es/tables/t_town.json` con **414 cadenas** (lotes 1-7: tabla completa), `ai_draft_pending_human_review`, 0 problemas; 0 etiquetas JP restantes. Repack de prueba: 8.971 -> 12.865 bytes.

## `t_title._dt` — títulos y capítulos (`t_title-v1`)

Tamaño original: **884 bytes**. Cabecera de **8 bytes** con cuatro offsets u16 a cuatro secciones. Cada sección contiene una tabla de punteros u16 seguida de cadenas CP932 contiguas terminadas en NUL (punteros absolutos): sección 1 con 11 capítulos/etiquetas, sección 2 con 9 tarjetas de título con relleno de espacios, sección 3 con 35 títulos de puertas/escenas y sección 4 con 9 etiquetas de capa/prólogo. `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **53** cadenas japonesas (más ranuras `---`/`Episode` sin tocar). El repack recalcula los cuatro offsets de cabecera y todas las tablas de punteros.

Estado: `translation/es/tables/t_title.json` con **53 cadenas** (tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 884 -> 1.406 bytes; 0 textos japoneses restantes.

## `psele.txt` — selección de personajes (`psele-v1`)

Tamaño original: **1.312 bytes**. Texto plano CP932 con **16 líneas** separadas por CRLF (con CRLF final). Cada línea describe a un personaje de la formación e incluye un separador `/` seguido de espacios ideográficos de relleno. El handler `psele-v1` traduce línea a línea conservando CRLF y el relleno; `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **16** descripciones.

Estado: `translation/es/tables/psele.json` con **16 cadenas** (tabla completa), `ai_draft_pending_human_review`, 0 problemas. Repack de prueba: 1.312 -> 1.660 bytes; 0 textos japoneses restantes.

## `t_quiz01..04._dt` — concursos de preguntas (`t_quiz-v1`)

Los cuatro archivos (`t_quiz01..04._dt`, ~5,7-6,6 KB cada uno) comparten formato: cabecera de **32 punteros u16** little-endian a registros. Cada registro ocupa una cabecera cruda de **4 bytes** + **6 punteros u16 internos** + 6 cadenas CP932 contiguas terminadas en NUL: pregunta, 4 opciones de respuesta y explicación. `roundtrip` sin traducciones es byte-idéntico en los cuatro archivos. Entradas extraídas: 192 ranuras por archivo, con 190/162/186/154 cadenas japonesas respectivamente (692 en total).

Estado: `translation/es/tables/t_quiz01.json` con **190 cadenas** (lotes 1-3: tabla completa), `ai_draft_pending_human_review`, 0 problemas; 0 textos JP restantes. Repack de prueba: 5.702 -> 7.287 bytes.


Estado `t_quiz02._dt`: `translation/es/tables/t_quiz02.json` con **162 cadenas** (lotes 1-3: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 5.924 -> 7.376 bytes.

Estado `t_quiz03._dt`: `translation/es/tables/t_quiz03.json` con **186 cadenas** (lotes 1-3: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 5.828 -> 7.643 bytes.

Estado `t_quiz04._dt`: `translation/es/tables/t_quiz04.json` con **154 cadenas** (lotes 1-3: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 6.597 -> 8.186 bytes.


## `t_book01..16._dt` — libros y novelas (`t_book-v1`)

Tamaño original: **5,8-16,0 KB** por libro. `t_book00._dt` (972 bytes) es una tabla binaria de 24 bytes por entrada sin texto japonés legible (se documenta como binaria, sin traducir). Los 16 libros con texto comparten formato: cabecera de **20 bytes** con **5 pares u16** `(inicio_título, inicio_cuerpo)`. Cada una de las 5 entradas tiene un título CP932 terminado en NUL y un cuerpo CP932 terminado en NUL. El cuerpo se divide en páginas de juego mediante el separador `0x02 0x03`; cada página tiene 12 líneas de contenido separadas por `0x01` más una línea final de numeración. Se conservan verbatim los controles de maquetación (`0x07 0x10`, `0x07 0x09`, `#12x`, `#1S`, `#2S`, `#F`, etc.); las anotaciones ruby `#<n>R<lectura>#` se eliminan del texto traducible (los bytes crudos se mantienen para entradas sin traducir). `roundtrip` sin traducciones es byte-idéntico en los 16 archivos. Entradas extraídas por libro: 5 títulos + páginas (total **489** cadenas: 80 títulos + 409 páginas; `t_book13` tiene 22).

Estado `t_book13._dt`: `translation/es/tables/t_book13.json` con **22 cadenas** (títulos y 17 páginas de los vol. 3-7), 0 problemas; 0 textos JP restantes. Repack de prueba: 5.809 -> 5.850 bytes.

Estado `t_book15._dt`: `translation/es/tables/t_book15.json` con **23 cadenas** (títulos y 18 páginas de los vol. 13-17), 0 problemas; 0 textos JP restantes. Repack de prueba: 6.149 -> 6.100 bytes.

Estado `t_book14._dt`: `translation/es/tables/t_book14.json` con **25 cadenas** (títulos y 20 páginas de los vol. 8-12), 0 problemas; 0 textos JP restantes. Repack de prueba: 6.716 -> 6.503 bytes.

Estado `t_book16._dt`: `translation/es/tables/t_book16.json` con **26 cadenas** (títulos y 21 páginas de los vol. 18-21 y final), 0 problemas; 0 textos JP restantes. Repack de prueba: 7.128 -> 7.221 bytes.

Estado `t_book12._dt`: `translation/es/tables/t_book12.json` con **34 cadenas** (lotes 1-4: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 10.142 -> 9.528 bytes.

Estado `t_book04._dt`: `translation/es/tables/t_book04.json` con **27 cadenas** (lotes 1-3: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 11.223 -> 10.564 bytes.

Estado `t_book10._dt`: `translation/es/tables/t_book10.json` con **36 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 10.159 -> 10.106 bytes.

Estado `t_book11._dt`: `translation/es/tables/t_book11.json` con **41 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 12.334 -> 12.767 bytes.

Estado `t_book05._dt`: `translation/es/tables/t_book05.json` con **33 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 13.243 -> 12.544 bytes.

Estado `t_book06._dt`: `translation/es/tables/t_book06.json` con **35 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 16.027 -> 15.469 bytes.

Estado `t_book07._dt`: `translation/es/tables/t_book07.json` con **32 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 14.929 -> 14.644 bytes.

Estado `t_book08._dt`: `translation/es/tables/t_book08.json` con **30 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 13.670 -> 13.362 bytes.

Estado `t_book09._dt`: `translation/es/tables/t_book09.json` con **34 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 14.254 -> 14.059 bytes.

Estado `t_book03._dt`: `translation/es/tables/t_book03.json` con **27 cadenas** (lotes 1-4: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 11.456 -> 11.409 bytes.

Estado `t_book02._dt`: `translation/es/tables/t_book02.json` con **31 cadenas** (lotes 1-5: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 13.652 -> 12.728 bytes.

Estado `t_book01._dt`: `translation/es/tables/t_book01.json` con **33 cadenas** (lotes 1-6: tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 14.490 -> 14.134 bytes.


## `t_shop._dt` — nombres de tiendas y lugares (`t_shop-v1`)

Tamaño original: **2.872 bytes**. Cabecera con **52 punteros u16** little-endian (el primero marca el tamaño de cabecera, 0x68; tres ranuras sin uso valen 0). Cada registro apunta a un bloque con **14 bytes de cabecera cruda**, puntero u16 `data_ptr`, puntero u16 `name_ptr`, nombre CP932 terminado en NUL y una matriz opcional de tokens u16 crudos. Los punteros de registro no están ordenados por ID; el repacker reconstruye el cuerpo en orden de offset y recalcula todos los punteros u16 (límite 65.535 bytes). `roundtrip` sin traducciones es byte-idéntico. Entradas extraídas: **48** nombres.

Estado `t_shop._dt`: `translation/es/tables/t_shop.json` con **48 cadenas** (tabla completa), 0 problemas; 0 textos JP restantes. Repack de prueba: 2.872 -> 2.988 bytes.


## Tablas restantes de `data_3rd/text/` — binarias o sin texto visible (25)

Se inspeccionaron las 25 tablas restantes con lectura directa de la ISO y escaneo CP932/UTF-16 en busca de secuencias japonés legibles o cadenas NUL. **Ninguna contiene texto visible traducible**: no hay cadenas de diálogo, nombres ni etiquetas de interfaz; las pocas secuencias kanji detectadas son coincidencias accidentales en datos binarios compactos. Se documentan sin modificar:

- **Datos numéricos, stats, coordenadas o índices:** `t_bmap._dt` (1.962 B, coordenadas float), `t_btrev._dt` (4.752 B), `t_chrpos._dt` (816 B), `t_crfget._dt` (892 B), `t_dropit._dt` (6.188 B), `t_face._dt` (8.000 B), `t_item._dt` (29.754 B, tabla de parámetros de objetos; los nombres/descripciones visibles viven en `t_ittxt._dt`, ya traducida), `t_item2._dt` (24.738 B, parámetros de equipo; nombres/descripciones en `t_ittxt2._dt`, ya traducida), `t_kage._dt` (1.268 B), `t_magqrt._dt` (2.718 B), `t_mmt._dt` (472 B), `t_msas._dt` (2.368 B), `t_orb._dt` (522 B), `t_quartz._dt` (6.800 B, parámetros de cuarzos; textos en `t_ittxt._dt`), `t_se._dt` (23.304 B), `t_sltget._dt` (5.858 B), `t_status._dt` (61.902 B, tablas de crecimiento), `t_world._dt` (7.380 B, datos de mapa; los nombres visibles están en `t_world2._dt`, ya traducida).
- **Solo rutas/IDs ASCII internos:** `t_bgmtbl._dt` (2.544 B; IDs `ED60xx`), `t_btset1._dt` (46.322 B; rutas `battle\BTTESTxx.x`), `t_btset1.dt2` (10.336 B), `t_btset2._dt` (13.042 B; rutas `battle\BTTESTxx.x`), `t_btset2.dt2` (3.689 B), `t_mg0500._dt` (5.599 B; rutas `minigame\Mg05_Exx`). Son datos de batalla/minijuego, no texto mostrado al jugador.
- **`t_book00._dt`** (972 B): ya documentada antes; tabla binaria de 24 bytes por entrada sin japonés legible.

Con esto quedan **34 tablas con texto visible, todas completas** (4.629 cadenas) y **25 tablas binarias documentadas**; no queda texto visible abordable en `data_3rd/text/`.
