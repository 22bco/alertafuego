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

## Cambios en el HTML de las fuentes

- No se realizó una captura real en esta sesión porque `config.json` no contiene la URL final ni se dispone de un RUT/comunas asignados.
- La implementación no depende de HTML: los incendios se leen desde XML RSS mediante expresiones regulares y el pronóstico se recibe como JSON.
