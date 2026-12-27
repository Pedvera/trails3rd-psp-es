# Hoja de ruta

## Alcance de la fase 1: solo texto

- Guiones (diálogo, opciones, Puertas, historia principal).
- Tablas de texto (`data_3rd/text/*._dt`): objetos, artes, cuarzos, enemigos, tiendas, misiones, libros, cuaderno, pesca, etc.
- Texto de batalla (nombres, descripciones, gritos, frases).
- Cadenas de menú que sean texto plano.

**Fase 2 (postergado):** imágenes/menús con texto, gráficos, cadenas incrustadas en `BOOT.BIN`/UI nativa, arte XMB, vídeos. No se descartan: se hacen después de que la fase 1 sea jugable.

## Hitos

### M0 — Base técnica (en curso)
- [x] Fork de `stepigor` (MIT) y estructura del proyecto.
- [x] Verificación de la ISO japonesa (`tools/iso_verify.py`).
- [x] Extracción del guion japonés a JSONL local (`tools/extract_jp_scripts.py`): 23.628 spans en `work/corpus/jp_scripts.jsonl`.
- [ ] Herramienta de fuente española (`tools/psp_font_es.py`) + prueba en PPSSPP.
- [ ] Extracción de tablas de texto y batalla.
- [ ] Documentación de contribución, glosario y guía de estilo.

### M1 — Prueba de punta a punta
- ISO de prueba (`work/`) con fuente con tildes y un texto de menú/diálogo en español visible en PPSSPP.
- Validar que los códigos de control (`#..`, `\x..`, `<1>`, etc.) y los anchos no se rompen.

### M2 — Traducción por lotes
- Prólogo y primeros mapas.
- Tablas principales (objetos, artes, cuarzos, enemigos, tiendas).
- Puertas (Mono/Estrella/Sol) y texto de batalla.
- Validadores automáticos: etiquetas, longitud, glifos, cobertura.

### M3 — Integración completa de texto
- Builder en español que reemplace todas las cadenas de la fase 1.
- QA de longitudes/overflow y revisión de estilo.

### M4 — Beta y fase 2
- Beta pública con parche `.xdelta` + instalador.
- Imágenes/menús, UI nativa/EBOOT, XMB y vídeos (si se puede).
- Convocatoria a revisores y testers.
