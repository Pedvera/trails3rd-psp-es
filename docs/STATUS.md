# Estado del proyecto

Actualizado: 2026-12-29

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
- **Traducción (borradores IA, sin revisión humana)** (validado con `python tools/check_es_batch.py` → 0 problemas):
  - `e0110.json`: 204/211 (1 cofre, 6 vacías).
  - `e0610.json`: 40/40. `e0700.json`: 39/39. `e1100.json`: 22/22.
  - `e0710.json`: 116/117 (pendiente: 1 línea ruby).
  - `e0810.json`: 65/77 (1 ruby, 3 cofres, 8 vacías).
  - `e0811.json`: 17/24 (1 ruby, 1 cofre, 5 vacías).
  - `e0900.json`: 48/53 (3 ruby, 1 vacía, 1 nota de desarrollo).
  - `e1110.json`: 392/426 (9 ruby, 12 cofres, 13 vacías).
  - `e1111.json`: 109/126 (2 ruby, 2 menús fullwidth, 13 vacías).
  - `e1210.json`: 117/121 (3 ruby, 1 vacía).
  - `m3201.json`: 53/56 (1 cofre, 2 vacías).
  - `m3101.json`: 58/69 (3 cofres, 1 ruby, 7 vacías).
  - `m3112.json`: 47/49 (1 cofre, 1 vacía).
  - `m3100.json`: 23/25 (1 menú fullwidth, 1 vacía).
  - `m3102.json`: 33/45 (6 cofres, 6 vacías).
  - `m4110.json`: 55/67 (3 cofres, 9 vacías).
  - `m4112.json`: 71/97 (6 ruby, 3 cofres, 17 vacías).
  - `m5505.json`: 67/88 (6 cofres, 15 vacías).
  - `m7005.json`: 56/61 (3 ruby, 1 menú fullwidth, 1 vacía).
  - `m7107.json`: 72/86 (7 ruby, 3 cofres, 3 vacías, 1 menú fullwidth).
  - `m7100.json`: 83/88 (3 vacías, 2 menús fullwidth).
  - `m7200.json`: 62/98 (16 cofres, 18 vacías, 1 ruby, 1 menú fullwidth).
  - `m7400.json`: 57/62 (1 ruby, 4 vacías).
  - `m7407.json`: 49/52 (2 ruby, 1 vacía).
  - `m5615.json`: 43/47 (2 ruby, 1 cofre, 1 vacía).
  - `m5503.json`: 50/63 (4 cofres, 8 vacías, 1 menú fullwidth).
  - `t1101.json`: 65/69 (4 vacías).
  - `p7012.json`: 58/59 (1 vacía).
  - `m7202.json`: 43/65 (10 cofres, 10 vacías, 2 ruby).
  - `t2402.json`: 52/55 (1 cofre, 2 vacías).
  - `t4404.json`: 72/77 (5 ruby).
  - `t4145.json`: 54/54 (sin pendientes).
  - `t4152.json`: 73/73 (sin pendientes).
  - `t4221.json`: 46/49 (3 ruby).
  - `t4122.json`: 59/60 (1 ruby).
  - `t4130.json`: 58/62 (4 vacías).
  - `t4131.json`: 57/63 (6 ruby).
  - `t4104.json`: 47/48 (1 ruby).
  - `t4110.json`: 46/46 (sin pendientes).
  - `t4143.json`: 46/52 (6 vacías).
  - `t4135.json`: 53/69 (2 ruby, 14 vacías).
  - `t4111.json`: 38/39 (1 ruby).
  - `t1500.json`: 43/55 (3 ruby, 9 vacías).
  - `t3201.json`: 48/48 (sin pendientes).
  - `t3200.json`: 49/54 (1 ruby, 1 cofre, 3 vacías).
  - `t3100.json`: 57/58 (1 vacía).
  - `t3119.json`: 59/60 (1 ruby).
  - `t3133.json`: 56/58 (2 vacías).
  - `t2600.json`: 58/59 (1 vacía).
  - `t2800.json`: 41/50 (3 ruby, 6 vacías).
  - `t2400.json`: 40/63 (1 cofre, 22 vacías).
  - `t2330.json`: 40/40 (sin pendientes).
  - `t4132.json`: 25/26 (1 vacía).
  - `t4120.json`: 34/34 (sin pendientes).
  - `t4138.json`: 21/22 (1 vacía).
  - `t4151.json`: 17/17 (sin pendientes).
  - `t2812.json`: 78/78 (sin pendientes).
  - `t4105.json`: 85/86 (1 vacía).
  - `t4142.json`: 77/95 (2 ruby, 1 cofre, 15 vacías).
  - `t3130.json`: 42/43 (1 vacía).
  - `u2610.json`: 61/62 (1 cofre).
  - `t3116.json`: 37/38 (1 ruby).
  - `t3115.json`: 36/37 (1 ruby).
  - `t3111.json`: 35/37 (1 ruby, 1 vacía).
  - `m7106.json`: 37/39 (1 cofre, 1 vacía).
  - `m7105.json`: 38/40 (1 cofre, 1 vacía).
  - `u7002.json`: 50/61 (4 cofres, 7 vacías).
  - `c1600.json`: 57/57 (sin pendientes).
  - `c1400.json`: 50/50 (sin pendientes).
  - `c3101.json`: 79/81 (1 cofre, 1 vacía).
  - `u7003.json`: 57/63 (1 ruby, 2 cofres, 3 vacías).
  - `u4204.json`: 48/62 (7 cofres, 7 vacías).
  - `u2501.json`: 76/76 (sin pendientes).
  - `c4203.json`: 45/64 (2 ruby, 4 cofres, 13 vacías).
  - `c4201.json`: 50/115 (3 ruby, 12 cofres, 50 vacías).
  - `c3110.json`: 34/39 (1 ruby, 4 notas de desarrollo).
  - `m7300.json`: 39/40 (1 vacía).
  - `c1602.json`: 38/62 (12 cofres, 12 vacías).
  - `r2201.json`: 40/48 (1 cofre, 7 vacías).
  - `r2202.json`: 35/40 (5 vacías).
  - `c0302.json`: 40/47 (7 vacías).
  - `m7002.json`: 40/80 (1 ruby, 18 cofres, 21 vacías).
  - `m5513.json`: 36/46 (4 cofres, 6 vacías).
  - `c1601.json`: 39/81 (21 cofres, 21 vacías).
  - `u4163.json`: 72/92 (4 ruby, 6 cofres, 10 vacías).
  - `m5507.json`: 32/37 (5 vacías).
  - `t3223.json`: 33/34 (1 ruby).
  - `t3102.json`: 30/32 (2 vacías).
  - `u4166.json`: 32/34 (1 cofre, 1 vacía).
  - `m7406.json`: 81/82 (1 vacía).
  - `m7402.json`: 83/85 (1 ruby, 1 vacía).
  - `m7404.json`: 83/85 (1 ruby, 1 vacía).
  - `t2512.json`: 84/86 (2 vacías).
  - `c4202.json`: 31/53 (3 ruby, 9 cofres, 10 vacías).
  - `m5406.json`: 90/90 (sin pendientes).
  - `t4144.json`: 90/95 (5 ruby).
  - `t4201.json`: 91/102 (1 ruby, 1 cofre, 9 vacías).
  - `t4210.json`: 94/96 (2 ruby).
  - `t2410.json`: 97/115 (18 vacías).
  - `t1111.json`: 95/102 (2 ruby, 2 cofres, 3 vacías).
  - Total: **6000 cadenas** traducidas JP→ES neutro (101 scripts).
  - **Sesión silenciosa 2026-12-27/28**: archivos nuevos `e0110`, `e0710`, `e0810`, `e0900`, `m3201` y ampliación de `e0710`; continuación 2026-12-28: `m3101` (58 cadenas), `m3112` (47), `m3100` (23), `m3102` (33), `m4110` (55), `m4112` (71), `m5505` (67), `m7005` (56), `m7107` (72), `m7100` (83), `m7200` (62), `m7400` (57), `m7407` (49), `m5615` (43), `m5503` (50), `t1101` (65), `p7012` (58), `m7202` (43), `t2402` (52), `t4404` (72), `t4145` (54), `t4152` (73), `t4221` (46), `t4122` (59), `t4130` (58), `t4131` (57), `t4104` (47), `t4110` (46), `t4143` (46), `t4135` (53), `t4111` (38), `t1500` (43), `t3201` (48), `t3200` (49), `t3100` (57), `t3119` (59), `t3133` (56), `t2600` (58), `t2800` (41), `t2400` (40), `t2330` (40), `t4132` (25), `t4120` (34), `t4138` (21), `t4151` (17), `t2812` (78), `t4105` (85), `t4142` (77), `t3130` (42), `u2610` (61), `t3116` (37), `t3115` (36), `t3111` (35), `m7106` (37), `m7105` (38), `u7002` (50), `c1600` (57), `c1400` (50), `c3101` (79), `u7003` (57), `u4204` (48), `u2501` (76), `c4203` (45), `c4201` (50), `c3110` (34), `m7300` (39), `c1602` (38), `r2201` (40), `r2202` (35), `c0302` (40), `m7002` (40) y `m5513` (36). Todos los borradores quedan pendientes de revisión humana.
  - **Sesión silenciosa 2026-12-29 (extendida hasta 06:00 -03) — cierre final (05:43 -03)**: 84 scripts y 4.843 cadenas en borrador JP→ES neutro, todos validados con `tools/check_es_batch.py` (0 problemas de códigos de control). Pendientes para revisión humana: ruby, cofres, cadenas vacías y elementos de UI/gráficos fuera de alcance.
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 18:20 -03**: nuevo `c1601.json` (39 cadenas; 21 cofres y 21 vacías pendientes); total 85 scripts y 4.882 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 18:30 -03**: nuevo `u4163.json` (72 cadenas; 4 ruby, 6 cofres y 10 vacías pendientes); total 86 scripts y 4.954 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 18:40 -03**: nuevo `m5507.json` (32 cadenas; 5 vacías pendientes); total 87 scripts y 4.986 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 18:50 -03**: nuevo `t3223.json` (33 cadenas; 1 ruby pendiente); total 88 scripts y 5.019 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 19:00 -03**: nuevo `t3102.json` (30 cadenas; 2 vacías pendientes); total 89 scripts y 5.049 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 19:10 -03**: nuevo `u4166.json` (32 cadenas; 1 cofre y 1 vacía pendientes); total 90 scripts y 5.081 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 19:20 -03**: nuevo `m7406.json` (81 cadenas; 1 vacía pendiente); total 91 scripts y 5.162 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 19:30 -03**: nuevo `m7402.json` (83 cadenas; 1 ruby y 1 vacía pendientes); total 92 scripts y 5.245 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 19:40 -03**: nuevo `m7404.json` (83 cadenas; 1 ruby y 1 vacía pendientes); total 93 scripts y 5.328 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 19:50 -03**: nuevo `t2512.json` (84 cadenas; 2 vacías pendientes); total 94 scripts y 5.412 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 20:00 -03**: nuevo `c4202.json` (31 cadenas; 3 ruby, 9 cofres y 10 vacías pendientes); total 95 scripts y 5.443 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 20:10 -03**: nuevo `m5406.json` (90 cadenas; sin pendientes); total 96 scripts y 5.533 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 20:20 -03**: nuevo `t4144.json` (90 cadenas; 5 ruby pendientes); total 97 scripts y 5.623 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 20:30 -03**: nuevo `t4201.json` (91 cadenas; 1 ruby, 1 cofre y 9 vacías pendientes); total 98 scripts y 5.714 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 20:40 -03**: nuevo `t4210.json` (94 cadenas; 2 ruby pendientes); total 99 scripts y 5.808 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 20:50 -03**: nuevo `t2410.json` (97 cadenas; 18 vacías pendientes); total 100 scripts y 5.905 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **Sesión silenciosa 2026-12-29 (continuación hasta 00:00 -03) — tanda 21:10 -03**: nuevo `t1111.json` (95 cadenas; 2 ruby, 2 cofres y 3 vacías pendientes); total 101 scripts y 6.000 cadenas en borrador, validado con `tools/check_es_batch.py` (0 problemas).
  - **ISO de prueba generada (2026-12-29 05:43 -03)**: `python work\build_revision_iso.py` reconstruyó `work\prueba_revision.iso` con los 84 JSON de `translation/es/scripts`, la fuente española inyectada en `start.dat`/`sfont.itp` y verificación de lectura (`verified start.dat in ISO; sfont len 10170`). Tamaño: **1.666.207.744 bytes** (~1,66 GB, >1 GB). Se amplió el mapa de plegado local de `work\build_revision_iso.py` para símbolos decorativos (`♪`, `■`, `【】`, `○`, etc.) usados en los diálogos. La ISO es local y **no se commitea** (`work/` está ignorado por Git); no se tocó la ISO original.
- **Fuente y atlas (verificado en PPSSPP)**:
  - `data_3rd/start.dat` es un paquete precargado con 144 entradas; el juego carga desde ahí `sfont.itp` (crudo) y `pspfont.dat` (comprimido con FALCOM3; descomprime idéntico a `system/pspfont.dat`). Editar solo `system/sfont.itp` no surte efecto.
  - `tools/sfont_es.py` decodifica `sfont.itp` (ITP 1005, 128×256, celdas ASCII 8×16), dibuja 16 glifos españoles en huecos de símbolos ASCII no usados y reencoda (AFastMode2 + FALCOM3). Mapeo: `~ á`, `` ` é ``, `| í`, `{ ó`, `} ú`, `\ ü`, `^ ñ`, `& Á`, `+ É`, `< Í`, `> Ó`, `@ Ú`, `$ Ü`, `= Ñ`, `% ¿`, `* ¡`.
  - `work/prueba_sfont_start.iso`: `start.dat` reconstruido con el atlas modificado + scripts con esos códigos de un byte. Verificado en PPSSPP: «Anfitrión», «¡Exacto!», «años», «¿verdad?» se ven con tildes, eñe y signos ¿¡ correctos (estos últimos rotados 180°).
  - Pantalla de título: usa `c_title0.it3` (escena) y `c_title1.itp` cargados desde `start.dat`; probar de editar `c_title0/5/6.itp` de `visual/` no mostró cambios. Crédito en title screen pendiente.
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
