# AlertaFuego

Monitor de riesgo de incendios forestales 2026-2027. Tarea de HDSW, USM.

> Estado: en desarrollo. Hay errores pendientes, marcados con `CORREGIR` en el código, y todavía no hay resultados generados.

## Instalación

Requiere Python 3.8 o superior.

```
python -m pip install -r requirements.txt
```

## Ejecución

Comandos disponibles:

```
python 207225436_alertafuego.py
python 207225436_alertafuego.py --offline snapshots/AAAAMMDD-HHMM
```

## Verificación

```
python verificar.py
```

Prueba las funciones, la configuración, los archivos de salida y el modo offline.

## Configuración

`config.json` contiene el RUT, las 3 comunas con sus coordenadas y las URL de las fuentes. La región y los umbrales `T`, `H` y `V` se derivan del RUT mediante `calcular_parametros`.

## Fuentes usadas

- Pronóstico diario: `https://api.open-meteo.com/v1/forecast`, con temperatura máxima, humedad mínima y viento máximo.
- Incendios: búsqueda de Google News en RSS sobre incendios forestales en La Araucanía, definida en `fuentes.incendios`.

## Limitaciones conocidas

- Solo hay snapshots del 16 de diciembre de 2026, no de 3 días distintos.
- Los datos de incendios dependen de los titulares disponibles en las fuentes RSS y pueden contener información incompleta.
- `extraer_incendios` usa expresiones regulares sobre texto; no tiene acceso a una base estructurada de superficie o estado.
- Si una fuente falla, el programa informa el problema y continúa con las fuentes disponibles.
