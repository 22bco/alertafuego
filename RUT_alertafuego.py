# AlertaFuego: monitor de riesgo de incendios forestales
# TODO: renombrar este archivo reemplazando RUT por el RUT del autor.
#
# Esqueleto: solo contiene las firmas que exige el enunciado.
# La lógica y las descripciones las escribe el autor.


# /******** Funcion: validar_rut ********************
# Descripcion: TODO
# Parametros:
# rut TODO
# Retorno: TODO
# ***************************************************/
def validar_rut(rut: str) -> bool:
    pass  # TODO


# /******** Funcion: calcular_parametros ********************
# Descripcion: TODO
# Parametros:
# rut TODO
# Retorno: TODO
# ***************************************************/
def calcular_parametros(rut: str) -> dict:
    pass  # TODO


# /******** Funcion: parsear_hectareas ********************
# Descripcion: TODO
# Parametros:
# texto TODO
# Retorno: TODO
# ***************************************************/
# El enunciado anota el retorno como "float | None", pero esa sintaxis falla
# al importar en Python 3.8 y 3.9, por eso la firma no lleva esa anotación.
def parsear_hectareas(texto: str):
    pass  # TODO


# /******** Funcion: extraer_incendios ********************
# Descripcion: TODO
# Parametros:
# texto TODO
# Retorno: TODO
# ***************************************************/
def extraer_incendios(texto: str) -> list:
    pass  # TODO


# /******** Funcion: evaluar_condiciones ********************
# Descripcion: TODO
# Parametros:
# temp TODO
# hum TODO
# viento TODO
# params TODO
# Retorno: TODO
# ***************************************************/
def evaluar_condiciones(temp, hum, viento, params: dict) -> list:
    pass  # TODO


# /******** Funcion: nivel_alerta ********************
# Descripcion: TODO
# Parametros:
# condiciones TODO
# incendios_en_combate TODO
# Retorno: TODO
# ***************************************************/
def nivel_alerta(condiciones: list, incendios_en_combate: int) -> str:
    pass  # TODO


if __name__ == "__main__":
    pass  # TODO: flujo principal (modo normal y --offline)
