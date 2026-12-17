# Declaración de uso de IA

Usé Claude, a través de Claude Code, solo para consultas puntuales. El programa completo, incluidas las funciones obligatorias, y toda la documentación los escribí yo.

## 2026-12-15

Leí el enunciado, lo separé en partes y creé el repositorio privado con la estructura base: carpetas, archivos de configuración y plantillas de la documentación. Dejé el esqueleto del programa con las firmas de las funciones del enunciado, sin implementar.

Antes de partir le pregunté por los puntos delicados del enunciado, para confirmar los que ya había marcado: las comparaciones estrictas en los umbrales, el formato chileno de números, las tildes sin `unicodedata` y la fecha de ejecución en modo offline.

## 2026-12-16

Implementé la validación del RUT, el cálculo de parámetros, la extracción de incendios, la descarga de fuentes, los pronósticos, la salida en CSV y XLSX y los modos normal y `--offline`, compatible con Python 3.8. Probé qué fuentes públicas respondían y cuáles traían texto útil sobre incendios.

Durante el día le consulté cómo escribir un lookbehind para no partir los números en formato chileno. De noche le pregunté por qué la API del pronóstico respondía 400 aunque la dirección existiera (faltaban los parámetros en la petición) y le pedí una opinión sobre la expresión regular de "fuera de control", que tomaba "controlado" como combate.

### Revisión

Escribí `verificar.py`, que prueba el programa con los casos del enunciado y no forma parte de él. Completé `config.json` (comunas, coordenadas y URL), la lista de comunas de La Araucanía y el nombre del archivo principal. Actualicé el estado en `README.md`, ejecuté el programa para guardar el snapshot del 16 de diciembre, hice los commits y subí todo a GitHub.
