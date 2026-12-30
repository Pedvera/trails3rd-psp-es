# trails3rd-psp-es

Traducción fan al **español** de **The Legend of Heroes: Trails in the Sky the 3rd** para **PSP** (Japón, `ULJM05353` v1.01).

Proyecto abierto y sin fines de lucro. No distribuye ni aloja el juego: solo herramientas, datos de traducción propios y, cuando esté listo, un parche para aplicar sobre tu propia copia.

> **Estado:** M0 - base técnica y extracción del texto japonés en curso. Todavía no hay parche público.

**Sitio del proyecto:** [pedvera.github.io/trails3rd-psp-es](https://pedvera.github.io/trails3rd-psp-es/) — tablero de avance, bitácora con capturas y visor del borrador del guion para revisión.

## Objetivo

Llevar el tercer capítulo de la trilogía de Liberl al español (neutro), empezando por **todos los textos**:

1. Diálogos, historia y Puertas (Mono, Estrella, Sol).
2. Tablas de texto: objetos, artes, cuarzos, enemigos, tiendas, misiones, libros, cuadernos, etc.
3. Texto de batalla (descripciones, nombres, gritos) y cadenas del sistema.

**Fase 2 (más adelante):** menús/imágenes con texto, cadenas incrustadas en el ejecutable (UI nativa), vídeos y arte XMB. No se descartan: se postergan.

## Cómo se construye

Este repo es un **fork del toolkit MIT de [`stepigor/trails_in_the_sky_3rd_psp_english_patcher`](https://github.com/stepigor/trails_in_the_sky_3rd_psp_english_patcher)**, que ya resuelve la parte más difícil: leer la ISO japonesa, parsear los scripts de Falcom, reinsertar texto, reconstruir contenedores comprimidos, partir bancos de guion cuando hace falta y actualizar copias cacheadas. Ver [`README-UPSTREAM.MD`](README-UPSTREAM.MD) y [`docs/UPSTREAM.md`](docs/UPSTREAM.md).

Nuestra capa propia (`tools/`, `translation/`, `docs/`) agrega:

- extracción del corpus japonés desde la ISO;
- flujo de traducción japonés → español con glosario y guía de estilo;
- fuente PSP con glifos españoles (`á é í ó ú ü ñ ¿ ¡` y mayúsculas) en los huecos libres de `pspfont.dat`;
- validadores de etiquetas, longitudes y cobertura;
- un builder en español (en construcción; ver [`docs/ROADMAP.md`](docs/ROADMAP.md)).

## Requisitos para compilar/probar localmente

- **ISO japonesa** de *Eiyuu Densetsu: Sora no Kiseki the 3rd* `ULJM05353` v1.01  
  SHA-256: `6e839745322286a4587767a260cb86cbd2bf8d77baaec272c73780c600b939e8`
- **PPSSPP** para probar (y opcionalmente una PSP con CFW).
- **Opcional pero muy recomendable:** copia legal de PC en inglés (GOG/Steam) del juego. El toolkit upstream usa el guion inglés oficial como donante de texto; sin ella, la traducción se hace directamente desde el japonés.
- Python 3 y `Pillow` (`pip install -r requirements.txt`).

Ninguno de esos archivos se guarda en el repo. El directorio `work/` (ignorado por Git) es para ISO, corpus extraído y builds locales.

## Estructura

```
patcher/            Toolkit upstream (MIT) — parsing de ISO, scripts, tablas, compresión, formato
patch.py            Builder upstream
tools/              Herramientas propias del proyecto (verificación, extracción, fuente, corpus)
translation/        Traducción española (archivos de texto propios; sin guion original)
docs/               Estado, hoja de ruta, investigación, glosario, guía de estilo
tests/              Pruebas sin datos del juego
```

## Colaborar

Se necesita ayuda de todo tipo:

- **Traducción y revisión** japonés → español (o inglés → español si se consigue la copia PC legal).
- **Hablantes nativos** de español para pulir tono, nombres y naturalidad.
- **QA en PPSSPP/PSP**: textos cortados, etiquetas visibles, crashes.
- **Herramientas**: Python, fuentes, tablas, imágenes.
- **Difusión y contacto** con comunidades de fantraducción y de la saga.

Leé [`CONTRIBUTING.md`](CONTRIBUTING.md) antes de abrir un issue o PR. No subas archivos del juego (ISO, ROM, ejecutables, assets, corpus original completo).

## Créditos y licencias

- Toolkit base: [`stepigor/trails_in_the_sky_3rd_psp_english_patcher`](https://github.com/stepigor/trails_in_the_sky_3rd_psp_english_patcher), licencia MIT (ver `LICENSE` y `third-party/`).
- Referencias técnicas de otros proyectos de la comunidad: ver [`docs/research/prior-art.md`](docs/research/prior-art.md).
- Código y documentación propios: MIT.
- Traducción española propia: **CC BY-SA 4.0** (ver [`translation/LICENSE`](translation/LICENSE)).
- *The Legend of Heroes: Trails in the Sky the 3rd* © Nihon Falcom / XSEED Games. Proyecto no oficial, sin afiliación ni respaldo.
