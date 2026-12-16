# AlertaFuego

Monitor de riesgo de incendios forestales 2026-2027. Tarea de HDSW, USM.

> Estado: implementación completa. El programa requiere completar `config.json` con un RUT válido y las tres comunas asignadas.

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

## Configuración

`config.json` contiene el RUT, las 3 comunas con sus coordenadas y las URL de las fuentes. La región y los umbrales `T`, `H` y `V` se derivan del RUT mediante `calcular_parametros`.

## Fuentes usadas

- Pronóstico diario: `https://api.open-meteo.com/v1/forecast`, con temperatura máxima, humedad mínima y viento máximo.
- Incendios: una o varias URL RSS/XML configuradas bajo `fuentes.incendios`.
- El archivo debe definir sus URLs antes de ejecutar el modo normal.

## Limitaciones conocidas

- La configuración viene sin RUT y comunas reales, por lo que no puede ejecutarse hasta completarla.
- Los datos de incendios dependen de los titulares disponibles en las fuentes RSS y pueden contener información incompleta.
- `extraer_incendios` usa expresiones regulares sobre texto; no tiene acceso a una base estructurada de superficie o estado.
- Si una fuente falla, el programa informa el problema y continúa con las fuentes disponibles.
