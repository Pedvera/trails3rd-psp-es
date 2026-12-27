# Cómo colaborar

¡Gracias por sumarte! Este es un proyecto fan, abierto y sin fines de lucro.

## Formas de ayudar

- **Traducción japonés → español** (o inglés → español si aparece una copia PC legal): lotes de diálogos, tablas, batalla.
- **Revisión de estilo y terminología**: hablantes nativos de cualquier variante del español; seguimos `docs/glossary.md` y `docs/style-guide.md`.
- **Japonés**: resolver dudas puntuales de matices, honoríficos o referencias culturales.
- **QA**: probar builds en PPSSPP/PSP y reportar textos cortados, etiquetas visibles o crashes.
- **Herramientas**: Python, fuentes PSP, tablas, imágenes.
- **Copia PC legal**: si tenés el juego en GOG/Steam, podés correr nuestro extractor sobre tu copia para comparar el guion oficial. No compartas archivos del juego.
- **Difusión**: ver `docs/OUTREACH.md`.

## Qué NO hacer

- No subir ISOs, juegos, ejecutables, assets ni el corpus original completo (japonés/inglés) al repo o a issues/PRs.
- No pedir ni pasar enlaces de descargas piratas.
- No presentar traducciones generadas por IA como finales sin revisión humana.

## Issues y PRs

- Antes de abrir un issue grande, revisá `docs/STATUS.md` y `docs/ROADMAP.md`.
- En bugs de QA: indicar escena/mapa, versión del parche, emulador/PSP, captura y qué se esperaba.
- En propuestas de traducción: citar ID de cadena (cuando exista) + original + propuesta ES + fuente si hay duda de contexto.
- En código: mantener el estilo del repo, correr `python -m unittest discover -s tests -v` y describir qué se probó.
- Licencias: código MIT; traducciones CC BY-SA 4.0 (ver `translation/LICENSE`).
