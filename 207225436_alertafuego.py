# AlertaFuego: monitor de riesgo de incendios forestales
# Uso normal:  python 207225436_alertafuego.py
# Sin conexion: python 207225436_alertafuego.py --offline snapshots/AAAAMMDD-HHMM

import argparse
import csv
import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from openpyxl import Workbook


# El orden importa: la posicion en la lista es el valor R del enunciado.
REGIONES = [
    "Arica y Parinacota", "Tarapacá", "Antofagasta", "Atacama",
    "Coquimbo", "Valparaíso", "Metropolitana", "O'Higgins", "Maule",
    "Ñuble", "Biobío", "La Araucanía", "Los Ríos", "Los Lagos",
    "Aysén", "Magallanes",
]

# La Araucania es la region asignada. Maule se usa para el ejemplo del enunciado.
COMUNAS_POR_REGION = {
    "Maule": ["Curicó", "Talca", "Linares", "Cauquenes", "San Javier",
              "Parral", "Maule", "Teno", "Romeral", "Pelarco", "Constitución"],
    "La Araucanía": [
        "Angol", "Carahue", "Cholchol", "Collipulli", "Cunco", "Curacautín",
        "Curarrehue", "Ercilla", "Freire", "Galvarino", "Gorbea", "Lautaro",
        "Loncoche", "Lonquimay", "Los Sauces", "Lumaco", "Melipeuco",
        "Nueva Imperial", "Padre Las Casas", "Perquenco", "Pitrufquén",
        "Pucón", "Purén", "Renaico", "Saavedra", "Temuco",
        "Teodoro Schmidt", "Toltén", "Traiguén", "Victoria", "Vilcún",
        "Villarrica"],
}

USER_AGENT = "AlertaFuego-HDSW-USM/2026 (tarea universitaria)"
PAUSA_SEGUNDOS = 1
HORA_CHILE = timezone(timedelta(hours=-3))
NIVELES = ["VERDE", "AMARILLO", "NARANJA", "ROJO"]
COLUMNAS = [
    "FechaEjecucion", "Region", "Comuna", "FechaPronostico", "TempMax",
    "HumMin", "VientoMax", "Condiciones", "IncendiosEnCombate",
    "HectareasReportadas", "Nivel", "Fuentes",
]

# Expresiones regulares. Cada una esta explicada en REGEX.md.
RE_HECTAREAS = re.compile(
    r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
    r"\s*(mil\s+)?(?:has?|hect[aá]reas?)\b", re.IGNORECASE)
RE_NEGACION = re.compile(
    r"\bno\s+(?:\w+\s+){0,2}(?:extinguid[oa]s?|en\s+combate)", re.IGNORECASE)
RE_EN_COMBATE = re.compile(
    r"en\s+combate|\bcombat(?:en|iendo|id[oa]s?)\b|fuera\s+de\s+control"
    r"|sin\s+control|\bno\s+(?:\w+\s+){0,2}controlad[oa]s?"
    r"|(?:incendios?|focos?)\s+(?:forestal(?:es)?\s+)?activos?\b",
    re.IGNORECASE)
RE_EXTINGUIDO = re.compile(
    r"\bextingu(?:id[oa]s?|en|ió|ieron)\b|\bapagad[oa]s?\b", re.IGNORECASE)
RE_CONTROLADO = re.compile(
    r"\bcontrolad[oa]s?\b|\bcontrol(?:an|aron)\b", re.IGNORECASE)
RE_REGION = re.compile(r"regi[oó]n\s+del?\s+(?:la\s+)?\w+", re.IGNORECASE)
RE_ITEM = re.compile(r"<item\b[^>]*>(.*?)</item>", re.IGNORECASE | re.DOTALL)
RE_FUENTE = re.compile(r"<source\b[^>]*>(.*?)</source>",
                       re.IGNORECASE | re.DOTALL)
RE_FECHA = re.compile(
    r"<pubDate>\s*\w+,\s*(\d{1,2})\s+(\w{3})\s+(\d{4})\s+"
    r"(\d{2}):(\d{2}):(\d{2})\s*(GMT|[+-]\d{4})", re.IGNORECASE)
MESES = ["jan", "feb", "mar", "apr", "may", "jun",
         "jul", "aug", "sep", "oct", "nov", "dec"]


# /******** Funcion: limpiar_rut ********************
# Descripcion: quita puntos, guion y espacios, y deja la K en mayuscula
# Parametros:
# rut texto con el RUT
# Retorno: RUT limpio, por ejemplo 174362246
# ***************************************************/
def limpiar_rut(rut):
    return rut.strip().replace(".", "").replace("-", "").upper()


# /******** Funcion: validar_rut ********************
# Descripcion: valida un RUT con el algoritmo de modulo 11
# Parametros:
# rut texto con o sin puntos y guion
# Retorno: True si el digito verificador corresponde, False si no
# ***************************************************/
def validar_rut(rut: str) -> bool:
    if not isinstance(rut, str):
        return False
    limpio = limpiar_rut(rut)
    if not re.fullmatch(r"[0-9]{1,8}[0-9K]", limpio):
        return False
    cuerpo = limpio[:-1]
    dv = limpio[-1]

    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma = suma + int(digito) * factor
        factor = factor + 1
        if factor > 7:
            factor = 2

    resultado = 11 - suma % 11
    if resultado == 11:
        esperado = "0"
    elif resultado == 10:
        esperado = "K"
    else:
        esperado = str(resultado)
    return dv == esperado


# /******** Funcion: calcular_parametros ********************
# Descripcion: calcula region, umbrales y separador a partir del RUT
# Parametros:
# rut texto con el RUT
# Retorno: diccionario con region, T, H, V y separador; {} si es invalido
# ***************************************************/
def calcular_parametros(rut: str) -> dict:
    if not validar_rut(rut):
        return {}
    limpio = limpiar_rut(rut)
    cuerpo = limpio[:-1].zfill(3)
    dv = limpio[-1]

    u = int(cuerpo[-1])
    d = int(cuerpo[-2])
    c = int(cuerpo[-3])
    r = (10 * d + u) % 16

    if dv == "K":
        separador = "\t"
    elif int(dv) % 2 == 0:
        separador = ";"
    else:
        separador = "|"

    return {
        "region": REGIONES[r],
        "T": 28 + c % 5,
        "H": 25 + d % 6,
        "V": 25 + u % 6,
        "separador": separador,
    }


# /******** Funcion: parsear_hectareas ********************
# Descripcion: busca la primera superficie en hectareas de un texto
# Parametros:
# texto texto con formato numerico chileno
# Retorno: superficie como float, o None si no hay
# ***************************************************/
def parsear_hectareas(texto: str):
    # El enunciado anota "float | None", pero eso falla en Python 3.8 y 3.9.
    if not isinstance(texto, str):
        return None
    encontrado = RE_HECTAREAS.search(texto)
    if encontrado is None:
        return None
    numero = encontrado.group(1)
    # Un punto seguido de 3 digitos separa miles; en otro caso es decimal.
    if re.match(r"\d{1,3}\.\d{3}", numero):
        numero = numero.replace(".", "")
    valor = float(numero.replace(",", "."))
    if encontrado.group(2):
        valor = valor * 1000
    return valor


# /******** Funcion: patron_comuna ********************
# Descripcion: arma una expresion que acepta el nombre con o sin tildes
# Parametros:
# nombre nombre de la comuna
# Retorno: expresion regular compilada, sin distinguir mayusculas
# ***************************************************/
def patron_comuna(nombre):
    grupos = ["aá", "eé", "ií", "oó", "uúü", "nñ"]
    patron = ""
    for letra in nombre.lower():
        parte = re.escape(letra)
        for grupo in grupos:
            if letra in grupo:
                parte = "[" + grupo + "]"
        patron = patron + parte
    return re.compile(r"\b" + patron + r"\b", re.IGNORECASE)


# /******** Funcion: buscar_comunas ********************
# Descripcion: busca que comunas conocidas aparecen en un texto
# Parametros:
# texto texto de un reporte
# Retorno: lista con los nombres encontrados
# ***************************************************/
def buscar_comunas(texto):
    # "Region del Maule" no debe contar como la comuna Maule.
    texto = RE_REGION.sub(" ", texto)
    encontradas = []
    for lista in COMUNAS_POR_REGION.values():
        for comuna in lista:
            if patron_comuna(comuna).search(texto):
                encontradas.append(comuna)
    return encontradas


# /******** Funcion: detectar_estado ********************
# Descripcion: detecta el estado del incendio en un reporte
# Parametros:
# texto texto de un reporte
# Retorno: "en combate", "controlado", "extinguido" o "desconocido"
# ***************************************************/
def detectar_estado(texto):
    texto = RE_NEGACION.sub(" ", texto)
    if RE_EN_COMBATE.search(texto):
        return "en combate"
    if RE_EXTINGUIDO.search(texto):
        return "extinguido"
    if RE_CONTROLADO.search(texto):
        return "controlado"
    return "desconocido"


# /******** Funcion: limpiar_item ********************
# Descripcion: deja un <item> de RSS como texto, sin etiquetas ni medio
# Parametros:
# item contenido de la etiqueta item
# Retorno: texto plano
# ***************************************************/
def limpiar_item(item):
    item = re.sub(r"<!\[CDATA\[|\]\]>", "", item)
    # Un medio llamado "Noticias Temuco" no significa incendio en Temuco.
    fuente = RE_FUENTE.search(item)
    medio = ""
    if fuente:
        medio = BeautifulSoup(fuente.group(1), "html.parser").get_text().strip()
    item = re.sub(r"<(link|guid)\b.*?</\1>", " ", item, flags=re.DOTALL)
    texto = BeautifulSoup(item, "html.parser").get_text(" ")
    # La descripcion trae HTML escapado, por eso se quitan etiquetas otra vez.
    texto = re.sub(r"<[^>]+>", " ", texto)
    if medio:
        texto = texto.replace(medio, " ")
    return texto


# /******** Funcion: separar_reportes ********************
# Descripcion: divide un RSS, HTML o texto plano en reportes
# Parametros:
# texto contenido completo
# Retorno: lista de textos, uno por reporte
# ***************************************************/
def separar_reportes(texto):
    reportes = []
    items = RE_ITEM.findall(texto)
    if items:
        for item in items:
            reportes.append(limpiar_item(item))
        return reportes

    texto = re.sub(r"<(script|style)\b.*?</\1>", " ", texto,
                   flags=re.DOTALL | re.IGNORECASE)
    texto = re.sub(r"<[^>]+>", "\n", texto)
    # Una frase que nombra otra comuna empieza un reporte nuevo; las demas
    # frases completan el reporte anterior.
    actual = ""
    comunas_actuales = []
    for frase in re.split(r"[\r\n]+|(?<=[.;])\s+", texto):
        comunas = buscar_comunas(frase)
        if comunas and comunas_actuales and comunas != comunas_actuales:
            reportes.append(actual)
            actual = ""
        if comunas:
            comunas_actuales = comunas
        actual = actual + " " + frase
    reportes.append(actual)
    return reportes


# /******** Funcion: extraer_incendios ********************
# Descripcion: extrae los incendios informados en un RSS, HTML o texto
# Parametros:
# texto contenido completo de la fuente
# Retorno: lista de diccionarios con comuna, hectareas y estado
# ***************************************************/
def extraer_incendios(texto: str) -> list:
    if not isinstance(texto, str):
        return []
    incendios = []
    for reporte in separar_reportes(texto):
        hectareas = parsear_hectareas(reporte)
        estado = detectar_estado(reporte)
        # Sin superficie ni estado es una noticia general, no un incendio.
        if hectareas is None and estado == "desconocido":
            continue
        for comuna in buscar_comunas(reporte):
            incendio = {"comuna": comuna, "hectareas": hectareas,
                        "estado": estado}
            if incendio not in incendios:
                incendios.append(incendio)
    return incendios


# /******** Funcion: es_numero ********************
# Descripcion: indica si un valor sirve para comparar con un umbral
# Parametros:
# valor dato de cualquier tipo
# Retorno: True si es int o float
# ***************************************************/
def es_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


# /******** Funcion: evaluar_condiciones ********************
# Descripcion: compara el pronostico con los umbrales personales
# Parametros:
# temp temperatura maxima en grados Celsius
# hum humedad relativa minima en porcentaje
# viento viento maximo en km/h
# params diccionario de calcular_parametros
# Retorno: lista con las condiciones cumplidas, en orden T, H, V
# ***************************************************/
def evaluar_condiciones(temp, hum, viento, params: dict) -> list:
    if not isinstance(params, dict):
        return []
    t = params.get("T")
    h = params.get("H")
    v = params.get("V")
    condiciones = []
    if es_numero(temp) and es_numero(t) and temp > t:
        condiciones.append("T")
    if es_numero(hum) and es_numero(h) and hum < h:
        condiciones.append("H")
    if es_numero(viento) and es_numero(v) and viento >= v:
        condiciones.append("V")
    return condiciones


# /******** Funcion: nivel_alerta ********************
# Descripcion: convierte las condiciones en un nivel de alerta
# Parametros:
# condiciones lista de condiciones cumplidas
# incendios_en_combate cantidad de incendios en combate en la comuna
# Retorno: "VERDE", "AMARILLO", "NARANJA" o "ROJO"
# ***************************************************/
def nivel_alerta(condiciones: list, incendios_en_combate: int) -> str:
    posicion = 0
    if isinstance(condiciones, list):
        posicion = len(condiciones)
    # Sube un solo grado, sin importar cuantos incendios haya.
    if es_numero(incendios_en_combate) and incendios_en_combate >= 1:
        posicion = posicion + 1
    if posicion > 3:
        posicion = 3
    return NIVELES[posicion]


# /******** Funcion: leer_json ********************
# Descripcion: lee un archivo JSON sin que el script se caiga
# Parametros:
# ruta ruta del archivo
# Retorno: diccionario, o {} si falta o esta mal escrito
# ***************************************************/
def leer_json(ruta):
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print("Aviso: no se pudo leer {}: {}".format(ruta, error))
        return {}
    if not isinstance(datos, dict):
        return {}
    return datos


# /******** Funcion: revisar_config ********************
# Descripcion: valida el RUT y que las 3 comunas sean de la region
# Parametros:
# config diccionario leido de config.json
# Retorno: mensaje de error, o texto vacio si todo esta bien
# ***************************************************/
def revisar_config(config):
    if not config:
        return "config.json falta o está mal escrito."
    if not validar_rut(config.get("rut")):
        return "el RUT de config.json no es válido."
    region = calcular_parametros(config["rut"])["region"]
    comunas = config.get("comunas")
    if not isinstance(comunas, list) or len(comunas) != 3:
        return "config.json debe tener 3 comunas."
    for comuna in comunas:
        if not isinstance(comuna, dict):
            return "cada comuna debe tener nombre, latitud y longitud."
        if not (es_numero(comuna.get("latitud"))
                and es_numero(comuna.get("longitud"))):
            return "cada comuna debe tener latitud y longitud."
        pertenece = False
        for valida in COMUNAS_POR_REGION.get(region, []):
            if patron_comuna(valida).fullmatch(str(comuna.get("nombre"))):
                pertenece = True
        if not pertenece:
            return "la comuna {} no pertenece a la región {}.".format(
                comuna.get("nombre"), region)
    fuentes = config.get("fuentes")
    if not isinstance(fuentes, dict) or not fuentes.get("pronostico") \
            or not fuentes.get("incendios"):
        return "faltan las URL de las fuentes."
    return ""


# /******** Funcion: descargar ********************
# Descripcion: descarga una URL y guarda la respuesta sin modificar
# Parametros:
# url direccion a consultar
# parametros diccionario con los parametros de la consulta, o None
# destino archivo donde se guarda
# Retorno: True si se pudo descargar, False si no
# ***************************************************/
def descargar(url, parametros, destino):
    print("Consultando:", url)
    correcto = False
    try:
        respuesta = requests.get(url, params=parametros, timeout=20,
                                 headers={"User-Agent": USER_AGENT})
        respuesta.raise_for_status()
        destino.write_bytes(respuesta.content)
        correcto = True
    except requests.RequestException as error:
        print("Aviso: falló {}: {}".format(url, error))
    time.sleep(PAUSA_SEGUNDOS)
    return correcto


# /******** Funcion: descargar_fuentes ********************
# Descripcion: descarga todas las fuentes en una carpeta de snapshot
# Parametros:
# config diccionario de configuracion
# Retorno: ruta de la carpeta creada
# ***************************************************/
def descargar_fuentes(config):
    ahora = datetime.now(HORA_CHILE)
    carpeta = Path("snapshots") / ahora.strftime("%Y%m%d-%H%M")
    carpeta.mkdir(parents=True, exist_ok=True)
    numero = 1
    for comuna in config["comunas"]:
        parametros = {
            "latitude": comuna["latitud"],
            "longitude": comuna["longitud"],
            "daily": "temperature_2m_max,relative_humidity_2m_min,"
                     "wind_speed_10m_max",
            "timezone": "America/Santiago",
            "forecast_days": 3,
        }
        descargar(config["fuentes"]["pronostico"], parametros,
                  carpeta / "pronostico{}.json".format(numero))
        numero = numero + 1
    descargar(config["fuentes"]["incendios"], None, carpeta / "incendios1.xml")
    return carpeta


# /******** Funcion: leer_pronostico ********************
# Descripcion: convierte el JSON de Open-Meteo en una lista por dia
# Parametros:
# datos diccionario con la respuesta
# Retorno: lista de diccionarios con fecha, temp, hum y viento
# ***************************************************/
def leer_pronostico(datos):
    dias = []
    try:
        diario = datos["daily"]
        for i in range(len(diario["time"])):
            dias.append({
                "fecha": diario["time"][i],
                "temp": diario["temperature_2m_max"][i],
                "hum": diario["relative_humidity_2m_min"][i],
                "viento": diario["wind_speed_10m_max"][i],
            })
    except (KeyError, IndexError, TypeError):
        print("Aviso: el pronóstico no tiene el formato esperado.")
        return []
    return dias


# /******** Funcion: leer_fecha ********************
# Descripcion: obtiene la fecha de publicacion de un item RSS
# Parametros:
# item contenido de la etiqueta item
# Retorno: fecha con zona horaria, o None si no aparece
# ***************************************************/
def leer_fecha(item):
    partes = RE_FECHA.search(item)
    if partes is None or partes.group(2).lower() not in MESES:
        return None
    zona = partes.group(7).upper()
    minutos = 0
    if zona != "GMT":
        minutos = int(zona[1:3]) * 60 + int(zona[3:5])
        if zona[0] == "-":
            minutos = -minutos
    try:
        return datetime(int(partes.group(3)),
                        MESES.index(partes.group(2).lower()) + 1,
                        int(partes.group(1)), int(partes.group(4)),
                        int(partes.group(5)), int(partes.group(6)),
                        tzinfo=timezone(timedelta(minutes=minutos)))
    except ValueError:
        return None


# /******** Funcion: leer_incendios ********************
# Descripcion: lee el RSS guardado y deja solo las ultimas 24 horas
# Parametros:
# ruta archivo del snapshot
# momento fecha y hora de la ejecucion
# Retorno: lista de incendios, igual que extraer_incendios
# ***************************************************/
def leer_incendios(ruta, momento):
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    items = RE_ITEM.findall(texto)
    if not items:
        print("Aviso: {} no trae reportes reconocibles.".format(ruta.name))
        return []
    recientes = ""
    cantidad = 0
    for item in items:
        fecha = leer_fecha(item)
        if fecha and momento - timedelta(hours=24) <= fecha <= momento:
            recientes = recientes + "<item>" + item + "</item>"
            cantidad = cantidad + 1
    print("Reportes leídos: {}, de las últimas 24 horas: {}".format(
        len(items), cantidad))
    return extraer_incendios(recientes)


# /******** Funcion: calcular_filas ********************
# Descripcion: cruza pronostico e incendios y calcula los niveles
# Parametros:
# config diccionario de configuracion
# carpeta carpeta del snapshot
# momento fecha y hora de la ejecucion
# Retorno: lista de diccionarios, uno por comuna y dia
# ***************************************************/
def calcular_filas(config, carpeta, momento):
    params = calcular_parametros(config["rut"])
    incendios = []
    hay_incendios = (carpeta / "incendios1.xml").exists()
    if hay_incendios:
        incendios = leer_incendios(carpeta / "incendios1.xml", momento)
    else:
        print("Aviso: no hay datos de incendios en este snapshot.")

    filas = []
    numero = 0
    for comuna in config["comunas"]:
        numero = numero + 1
        en_combate = 0
        hectareas = 0.0
        for incendio in incendios:
            if not patron_comuna(incendio["comuna"]).fullmatch(comuna["nombre"]):
                continue
            print("Incendio en {}: {}, {} ha".format(
                comuna["nombre"], incendio["estado"], incendio["hectareas"]))
            if incendio["estado"] == "en combate":
                en_combate = en_combate + 1
            # Varias noticias repiten el mismo incendio: se usa la mayor.
            if incendio["hectareas"] and incendio["hectareas"] > hectareas:
                hectareas = incendio["hectareas"]

        datos = leer_json(carpeta / "pronostico{}.json".format(numero))
        dias = leer_pronostico(datos)
        if not dias:
            print("Aviso: {} queda sin pronóstico.".format(comuna["nombre"]))
        fuentes = "open-meteo"
        if hay_incendios:
            fuentes = "open-meteo|google-news"
        for dia in dias:
            condiciones = evaluar_condiciones(
                dia["temp"], dia["hum"], dia["viento"], params)
            filas.append({
                "FechaEjecucion": momento.strftime("%Y-%m-%d %H:%M"),
                "Region": params["region"],
                "Comuna": comuna["nombre"],
                "FechaPronostico": dia["fecha"],
                "TempMax": dia["temp"],
                "HumMin": dia["hum"],
                "VientoMax": dia["viento"],
                "Condiciones": ",".join(condiciones),
                "IncendiosEnCombate": en_combate,
                "HectareasReportadas": hectareas,
                "Nivel": nivel_alerta(condiciones, en_combate),
                "Fuentes": fuentes,
            })
    return filas


# /******** Funcion: guardar_csv ********************
# Descripcion: guarda una fila por comuna y dia
# Parametros:
# filas lista de resultados
# ruta archivo de destino
# separador separador asignado por el RUT
# Retorno: nada
# ***************************************************/
def guardar_csv(filas, ruta, separador):
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS,
                                  delimiter=separador)
        escritor.writeheader()
        escritor.writerows(filas)
    print("Generado:", ruta)


# /******** Funcion: guardar_xlsx ********************
# Descripcion: guarda las hojas Detalle y Resumen
# Parametros:
# filas lista de resultados
# ruta archivo de destino
# Retorno: nada
# ***************************************************/
def guardar_xlsx(filas, ruta):
    libro = Workbook()
    detalle = libro.active
    detalle.title = "Detalle"
    detalle.append(COLUMNAS)
    maximos = {}
    for fila in filas:
        valores = []
        for columna in COLUMNAS:
            valores.append(fila[columna])
        detalle.append(valores)
        # Si hay empate se conserva el primer dia.
        anterior = maximos.get(fila["Comuna"])
        if anterior is None or posicion_nivel(fila) > posicion_nivel(anterior):
            maximos[fila["Comuna"]] = fila

    resumen = libro.create_sheet("Resumen")
    resumen.append(["Comuna", "NivelMaximo", "Dia"])
    for comuna in maximos:
        fila = maximos[comuna]
        resumen.append([comuna, fila["Nivel"], fila["FechaPronostico"]])
    libro.save(str(ruta))
    print("Generado:", ruta)


# /******** Funcion: posicion_nivel ********************
# Descripcion: entrega la gravedad del nivel de una fila, para ordenar
# Parametros:
# fila diccionario de resultados
# Retorno: entero de 0 (VERDE) a 3 (ROJO)
# ***************************************************/
def posicion_nivel(fila):
    return NIVELES.index(fila["Nivel"])


# /******** Funcion: ejecutar ********************
# Descripcion: flujo principal, en modo normal u offline
# Parametros:
# offline carpeta del snapshot, o None para descargar
# Retorno: 0 si termino bien, 1 si hubo un error
# ***************************************************/
def ejecutar(offline):
    config = leer_json("config.json")
    error = revisar_config(config)
    if error:
        print("Error:", error)
        return 1

    params = calcular_parametros(config["rut"])
    print("RUT:", config["rut"])
    print("Región:", params["region"])
    print("Umbrales: T > {} °C, H < {} %, V >= {} km/h".format(
        params["T"], params["H"], params["V"]))

    if offline:
        carpeta = Path(offline)
        print("Modo offline:", carpeta)
        if not carpeta.is_dir():
            print("Error: no existe la carpeta", carpeta)
            return 1
    else:
        carpeta = descargar_fuentes(config)

    # En ambos modos la hora sale del nombre de la carpeta, para que el modo
    # offline entregue exactamente lo mismo.
    try:
        momento = datetime.strptime(carpeta.name, "%Y%m%d-%H%M")
    except ValueError:
        print("Error: la carpeta debe llamarse AAAAMMDD-HHMM.")
        return 1
    momento = momento.replace(tzinfo=HORA_CHILE)

    filas = calcular_filas(config, carpeta, momento)
    if not filas:
        print("Error: no hay pronóstico para ninguna comuna.")
        return 1

    resultados = Path("resultados")
    resultados.mkdir(exist_ok=True)
    nombre = "AlertaFuego" + carpeta.name
    guardar_csv(filas, resultados / (nombre + ".csv"), params["separador"])
    guardar_xlsx(filas, resultados / (nombre + ".xlsx"))

    print("\nResumen, de mayor a menor nivel:")
    for fila in sorted(filas, key=posicion_nivel, reverse=True):
        print("{:9} {} {} [{}]".format(
            fila["Nivel"], fila["FechaPronostico"], fila["Comuna"],
            fila["Condiciones"]))
    return 0


if __name__ == "__main__":
    lector = argparse.ArgumentParser(description="Monitor AlertaFuego")
    lector.add_argument("--offline", metavar="CARPETA",
                        help="usa un snapshot guardado, sin internet")
    raise SystemExit(ejecutar(lector.parse_args().offline))
