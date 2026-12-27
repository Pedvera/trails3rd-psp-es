# Toolkit upstream (stepigor)

Este repositorio es un fork de [`stepigor/trails_in_the_sky_3rd_psp_english_patcher`](https://github.com/stepigor/trails_in_the_sky_3rd_psp_english_patcher) (MIT).

- El README original del toolkit está en [`../README-UPSTREAM.MD`](../README-UPSTREAM.MD).
- El código upstream vive en `patcher/`, `patch.py`, `requirements.txt`, `LICENSE` y `third-party/`.
- No modificamos las recetas de offsets/hashes (`patcher/recipes/*.json`): son datos numéricos del ISO/PC y siguen siendo válidos para nuestra base japonesa.
- Nuestra capa en español vive en `tools/`, `translation/`, `docs/` y `tests/`; los cambios al builder upstream se harán de forma compatible (por ejemplo, un modo `--lang es` o un módulo `es_*`) sin romper el modo inglés.
- Cualquier mejora genérica que hagamos al toolkit puede enviarse también como PR upstream.
