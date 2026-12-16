# Declaración de uso de IA

Herramienta: Claude, a través de Claude Code.

## 2026-12-15

Para qué se usó:

- Confirmar los puntos delicados del enunciado: comparaciones estrictas en los umbrales, formato chileno de números, tildes sin `unicodedata` y fecha de ejecución en modo offline.

Preguntas principales:

- Qué partes del enunciado conviene revisar con más cuidado antes de partir.

## 2026-12-16

Para qué se usó:

- Consultar cómo escribir un lookbehind para no partir a la mitad los números en formato chileno.

Preguntas principales:

- Cómo detectar "1.234,5" sin que el patrón corte el número en trozos.

## 2026-12-16 (revisión)

Para qué se usó:

- Consultar cómo probar el programa sin ensuciar `resultados/`, antes de escribir `verificar.py`.

Preguntas principales:

- Cómo crear una carpeta temporal para correr el modo offline sin tocar los resultados ya generados.
