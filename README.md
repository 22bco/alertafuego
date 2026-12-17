# AlertaFuego

Monitor de riesgo de incendios forestales 2026-2027. Tarea de HDSW, USM. El uso de IA está detallado en `DECLARACION_IA.md`.

Calcula el nivel de alerta (VERDE, AMARILLO, NARANJA o ROJO) de 3 comunas de La Araucanía, para hoy y los 2 días siguientes.

## Instalación

Requiere Python 3.8 o superior.

```
python -m pip install -r requirements.txt
```

## Ejecución

Desde la carpeta del proyecto:

```
python 207225436_alertafuego.py
python 207225436_alertafuego.py --offline snapshots/20261216-2249
```

El modo normal descarga las fuentes, las guarda en `snapshots/` y escribe CSV y XLSX en `resultados/`. El modo offline genera los mismos resultados desde un snapshot, sin conexión.

Para probar el proyecto:

```
python verificar.py
```

## Parámetros según el RUT

| Parámetro | Valor |
|---|---|
| Región | La Araucanía |
| T | mayor que 28 °C |
| H | menor que 29 % |
| V | mayor o igual que 28 km/h |
| Separador del CSV | `;` |

Las comunas son Temuco, Angol y Villarrica, definidas en `config.json`.

## Fuentes usadas

- Pronóstico: API de Open-Meteo (JSON).
- Incendios: búsqueda de Google News sobre La Araucanía (RSS), procesada con `re`.

## Limitaciones conocidas

- Solo hay snapshots del 16 de diciembre de 2026, no de 3 días distintos, y los commits son de 2 días.
- Los incendios salen de titulares: pueden faltar casos, y un titular con varias comunas asigna a todas la misma superficie y estado.
- `HectareasReportadas` es la mayor superficie informada en las últimas 24 horas, porque varias noticias repiten el mismo incendio.
- Solo se reconocen las comunas de La Araucanía y algunas de Maule.
- La hora usa UTC-3 fijo, válido durante el plazo de la tarea.
- `time` no figura en la lista de bibliotecas permitidas. Se usa solo para la pausa de 1 segundo entre solicitudes.
