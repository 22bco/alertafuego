# AlertaFuego

Monitor de riesgo de incendios forestales 2026-2027. Tarea de HDSW, USM.

> Estado: en desarrollo. Hay errores pendientes, marcados con `CORREGIR` en el código, y falta completar el RUT y las comunas en `config.json`.

## Instalación

Requiere Python 3.8 o superior.

```
python -m pip install -r requirements.txt
```

## Ejecución

Comandos disponibles:

```
python RUT_alertafuego.py
python RUT_alertafuego.py --offline snapshots/AAAAMMDD-HHMM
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
- Incendios: búsqueda de Google News en RSS sobre incendios forestales en Chile, definida en `fuentes.incendios`.

## Limitaciones conocidas

- La configuración viene sin RUT y comunas reales, por lo que no puede ejecutarse hasta completarla.
- Los datos de incendios dependen de los titulares disponibles en las fuentes RSS y pueden contener información incompleta.
- `extraer_incendios` usa expresiones regulares sobre texto; no tiene acceso a una base estructurada de superficie o estado.
- Si una fuente falla, el programa informa el problema y continúa con las fuentes disponibles.
