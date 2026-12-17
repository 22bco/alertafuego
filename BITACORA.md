# Bitácora

Una entrada por sesión de trabajo. El enunciado pide al menos 3 errores reales, con el traceback o mensaje copiado tal como apareció, y una nota sobre cómo cambió el HTML de alguna fuente respecto de lo esperado.

## 2026-12-15

- Estructura inicial del proyecto (ver `DECLARACION_IA.md`).
- Qué intenté: crear la estructura inicial y separar las tareas del enunciado en partes numeradas.
- Qué falló: al comenzar el proyecto no existía la implementación de las funciones ni la configuración real.
- Cómo lo resolví: se creó el esqueleto del programa, carpetas de snapshots/resultados y archivos de documentación.

## 2026-12-16

- Qué intenté: implementar el flujo completo normal y offline y verificar las funciones principales.
- Qué falló: inicialmente se escribió una referencia incorrecta en `nivel_alerta`; el compilador no la detectó hasta ejecutar la rama de incendios.
- Cómo lo resolví: se corrigió la variable por `incendios_en_combate` y se ejecutaron pruebas directas de los casos demostrativos.
- Qué falló: `config.json` está vacío y no permite calcular una región ni descargar pronósticos reales.
- Cómo lo resolví: el programa valida la configuración y avisa claramente que faltan completar el RUT y las comunas.
- Qué falló: no existía todavía un snapshot local para probar el modo offline extremo a extremo.
- Cómo lo resolví: se dejó la ruta configurable y se verificó la lectura, separación por carpetas y generación de resultados por funciones independientes.

## 2026-12-16, noche

Reescribí y corregí el programa en esta sesión; los errores quedan registrados en esta entrada.

### Error 1: la descarga del pronóstico respondía 400

```
Aviso: no se pudo descargar https://api.open-meteo.com/v1/forecast: 400 Client Error: Bad Request for url: https://api.open-meteo.com/v1/forecast
```

- Causa: se consultaba la dirección base sin latitud, longitud ni variables.
- Solución: una sola consulta por comuna, con los parámetros en `params` de `requests.get`.

### Error 2: las comunas no pertenecían a la región

```
Aviso: la comuna Temuco no pertenece a Los Ríos.
Aviso: la comuna Angol no pertenece a Los Ríos.
Aviso: la comuna Villarrica no pertenece a Los Ríos.
Aviso: no se generaron filas de resultados.
```

- Causa: `calcular_parametros` sumaba los tres últimos dígitos. Con el RUT del ejemplo acertaba por coincidencia.
- Solución: usar R = (10·d + u) mod 16, y calcular T, H y V con c, d y u por separado.

### Error 3: "fuera de control" quedaba como controlado

```
FALLA 'fuera de control' en Temuco no es controlado  ->  [{'comuna': 'Temuco', 'hectareas': None, 'estado': 'controlado'}]
```

- Causa: la expresión buscaba "control" en cualquier parte del texto.
- Solución: buscar palabras completas y revisar primero las frases que indican combate.

## Cambios en el HTML de las fuentes

- CONAF: se esperaba leer la situación diaria desde el HTML. La dirección `/incendios-forestales/situacion-diaria/` respondió 404, y la página "Situación actual y pronóstico de incendios" muestra los datos en paneles Power BI incrustados. El HTML no contiene la palabra "hectáreas" ni "combate", así que no se puede procesar con expresiones regulares.
- Google News: el nombre del medio viene dentro del título. "Araucanía Noticias Temuco" hacía parecer que la noticia era de Temuco, por eso se borra el texto de `<source>`.
