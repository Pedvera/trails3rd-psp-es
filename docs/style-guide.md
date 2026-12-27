# Guía de estilo (borrador)

## Variante

- **Español neutro**: sin voseo, sin "vosotros/vuestro"; singular con "tú", plural con "ustedes".
- Evitar modismos regionales fuertes; naturalidad por encima de literalidad.
- Los nombres propios y términos del glosario se mantienen tal cual (ver `docs/glossary.md`).

## Tono y personajes

- **Kevin Graham**: relajado, sarcástico, algo cínico; trata de ocultar su pasado. No vulgar, pero informal.
- **Ries Argent**: formal, directa, leal; mezcla de novata y voz de conciencia.
- **Estelle**: enérgica, impulsiva, espontánea; **Joshua**: calmado, irónico, protector.
- **Olivier**: teatral, grandilocuente; **Scherazard**: segura y algo burlona; **Kloe**: educada y reservada; **Agate**: seco; **Tita**: entusiasta; **Zin**: pausado y sabio; **Anelace**: alegre y algo ingenua.
- **Renne**: dual: infantil/educada y cortante cuando aparece su lado oscuro.

## Honoríficos japoneses

- Por defecto se omiten (`-san`, `-kun`, `-chan`, `-sama`) y se adaptan al español ("señor", "señorita", "hermano mayor", etc.).
- Excepciones: si un honorífico caracteriza a un personaje o una escena (p. ej. una broma o un cambio de trato), se conserva y se anota en `docs/research/terminology.md`.
- Tratamientos religiosos: "Padre" y "Hermana" para Kevin y Ries.

## Marcas y control

- Copiar verbatim los códigos de control del original (`\x07`, `\x1F`, `#0W`, `#16C`, `<...>`, etc.); no traducir su contenido.
- Respetar saltos de línea (`\x01`), cambios de página/caja (`\x02`, `\x03`) y el orden de las etiquetas del motor.
- No cambiar el número de líneas ni el ancho de columnas sin verificar; si el texto no entra, acortar o reformular (no reducir fuente ni tocar layout).

## Nombres de artes, técnicas y objetos

- Traducir los nombres descriptivos; mantener los términos del glosario y los nombres propios.
- Documentar en `docs/research/terminology.md` cada nombre que se traduzca o se conserve, con el original japonés/inglés al lado.

## Uso de IA (transparencia)

- En este proyecto la IA se usa como apoyo de traducción (borradores) cuando no hay copia PC en inglés; **todo texto debe quedar marcado como borrador IA hasta que una persona lo revise**.
- No presentar como "final" una línea sin revisión humana.
- Se aceptan y agradecen revisiones de hablantes nativos de cualquier variante del español; los cambios se discuten en issues/PR.
