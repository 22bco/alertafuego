# Expresiones regulares

Sección por expresión regular utilizada en el código.

## Superficie en hectáreas

- Expresión: `(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)\s*(?:ha\b|hect[aá]reas?\b)`
- Qué busca, con mis palabras: busca un número con formato chileno, opcionalmente seguido de una unidad `ha` o `hectárea/hectáreas`, con o sin tilde.
- Texto real que calza (1): `Se quemaron 1.234,5 hectáreas`
- Texto real que calza (2): `Incendio controlado, 35 ha`
- Texto que no calza y por qué: `35 habitantes`; contiene el número, pero `ha` no aparece como palabra completa.

## Comuna con acento opcional

- Expresión: patrón generado carácter por carácter, por ejemplo `[cC][uU][rR][iIÍí][cC][oOÓó]`
- Qué busca, con mis palabras: reconoce nombres de comunas con mayúsculas, minúsculas y vocales con o sin tilde.
- Texto real que calza (1): `Incendio forestal en Curicó`
- Texto real que calza (2): `INCENDIO FORESTAL EN CURICO`
- Texto que no calza y por qué: `Un caso en Curicóv viejo`; la coincidencia no termina en el límite completo de una palabra.
