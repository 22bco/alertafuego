# Expresiones regulares

Los textos reales son titulares de `snapshots/20261216-2249/incendios1.xml`. Cuando el snapshot no trae dos ejemplos, se indica.

## RE_HECTAREAS

- Expresión: `(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)\s*(mil\s+)?(?:has?|hect[aá]reas?)\b`
- Qué busca: un número con formato chileno, la palabra "mil" si aparece, y la unidad (ha, has, hectárea, hectáreas). `(?<![\d.,])` evita partir en la mitad de un número y `\b` evita que "35 habitantes" cuente.
- Calza (1): "Tres incendios forestales se mantienen en combate en La Araucanía con 33,8 hectáreas afectadas"
- Calza (2): "Ocho incendios forestales se mantienen en combate en La Araucanía con casi 5 mil hectáreas afectadas"
- No calza: "La Araucanía lleva un 56% de avance en cortafuegos de cara a temporada alta de incendios forestales". Hay un número, pero lo sigue "%" y no una unidad de superficie.

## RE_EN_COMBATE

- Expresión: `en\s+combate|\bcombat(?:en|iendo|id[oa]s?)\b|fuera\s+de\s+control|sin\s+control|\bno\s+(?:\w+\s+){0,2}controlad[oa]s?|(?:incendios?|focos?)\s+(?:forestal(?:es)?\s+)?activos?\b`
- Qué busca: las formas en que una noticia dice que el incendio sigue activo.
- Calza (1): "Cinco incendios forestales son combatidos en La Araucanía"
- Calza (2): "Declaran alerta roja en Collipulli por incendio forestal fuera de control"
- No calza: "CONAF abre postulaciones para labores de combate de incendios forestales 2026-2027". Dice "de combate", no "en combate": es un llamado laboral.

## RE_EXTINGUIDO

- Expresión: `\bextingu(?:id[oa]s?|en|ió|ieron)\b|\bapagad[oa]s?\b`
- Qué busca: que el incendio ya se apagó.
- Calza (1): "Pese a simultaneidad: CONAF ha extinguido y controlado 135 incendios forestales a nivel nacional"
- Calza (2): el snapshot no trae otro titular que calce.
- No calza: "Conaf combate 13 incendios forestales en el país y ha logrado extinguir otros 11". El infinitivo "extinguir" no está en la expresión, porque suele indicar un intento.

## RE_CONTROLADO

- Expresión: `\bcontrolad[oa]s?\b|\bcontrol(?:an|aron)\b`
- Qué busca: que el incendio está controlado.
- Calza (1): "Pese a simultaneidad: CONAF ha extinguido y controlado 135 incendios forestales a nivel nacional"
- Calza (2): el snapshot no trae otro titular que calce.
- No calza: "Declaran alerta roja en Collipulli por incendio forestal fuera de control". "control" solo no basta, y aquí significa lo contrario.

## RE_NEGACION

- Expresión: `\bno\s+(?:\w+\s+){0,2}(?:extinguid[oa]s?|en\s+combate)`
- Qué busca: negaciones como "aún no extinguido", para borrarlas antes de detectar el estado.
- Calza: el snapshot no trae ejemplos. Se probó con un texto inventado: "Incendio en Temuco controlado, aún no extinguido".
- No calza: "Pese a simultaneidad: CONAF ha extinguido y controlado 135 incendios forestales a nivel nacional". No hay un "no" antes.

## Comunas (función `patron_comuna`)

- Expresión: se arma por nombre. Para Temuco es `\bt[eé]m[uúü]c[oó]\b`.
- Qué busca: el nombre completo de la comuna, con o sin tildes y en mayúsculas o minúsculas.
- Calza (1): "Temuco: Rayo provocó incendio forestal a metros del Cerro Ñielol"
- Calza (2): "CONAF fortalece prevención de incendios forestales en comunidades de Temuco y Galvarino"
- No calza: "Cinco incendios forestales son combatidos en La Araucanía". Nombra la región, no la comuna.

## RE_REGION

- Expresión: `regi[oó]n\s+del?\s+(?:la\s+)?\w+`
- Qué busca: el nombre de una región, para borrarlo y que "Región del Maule" no cuente como la comuna Maule.
- Calza (1): "Declaran alerta roja en la región de La Araucanía por incendios forestales"
- Calza (2): "Incendio forestal Penco-Lirquén Región del Biobío, Chile 17-19 de enero de 2026"
- No calza: "Cinco incendios forestales son combatidos en La Araucanía". No aparece la palabra "región".

## RE_ITEM, RE_FUENTE y RE_FECHA

Leen la estructura del RSS.

- `<item\b[^>]*>(.*?)</item>`: cada noticia. `.*?` se detiene en el primer cierre, para no juntar varias.
- `<source\b[^>]*>(.*?)</source>`: el nombre del medio, que se borra del texto.
  - Calza: `<source url="https://araucanianoticias.cl">Araucanía Noticias Temuco</source>`
  - Calza: `<source url="https://www.biobiochile.cl">BioBioChile</source>`
- `<pubDate>\s*\w+,\s*(\d{1,2})\s+(\w{3})\s+(\d{4})\s+(\d{2}):(\d{2}):(\d{2})\s*(GMT|[+-]\d{4})`: la fecha, para filtrar las últimas 24 horas.
  - Calza: `<pubDate>Tue, 15 Dec 2026 19:35:23 GMT</pubDate>`
  - Calza: `<pubDate>Thu, 10 Dec 2026 13:24:04 GMT</pubDate>`
- Ninguna calza con un `<title>`, porque buscan otra etiqueta.

## Expresiones auxiliares

- `[0-9]{1,8}[0-9K]`: RUT sin puntos ni guion. Acepta `174362246` y rechaza `abc`.
- `\d{1,3}\.\d{3}`: indica si el punto separa miles. Calza con `1.127` y no con `35.5`.
- `<!\[CDATA\[|\]\]>`, `<(link|guid)\b.*?</\1>`, `<(script|style)\b.*?</\1>` y `<[^>]+>`: borran marcas, enlaces y etiquetas.
- `[\r\n]+|(?<=[.;])\s+`: separa frases por salto de línea, o por espacio después de un punto o punto y coma. No corta `1.127`, porque ahí no hay espacio.
