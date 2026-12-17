# AlertaFuego: monitor de riesgo de incendios forestales

import argparse
import csv
import json
import re
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from openpyxl import Workbook


REGIONES = [
    "Arica y Parinacota", "Tarapacá", "Antofagasta", "Atacama",
    "Coquimbo", "Valparaíso", "Metropolitana", "O'Higgins", "Maule",
    "Ñuble", "Biobío", "La Araucanía", "Los Ríos", "Los Lagos",
    "Aysén", "Magallanes",
]

COMUNAS_POR_REGION = {
    "Maule": ["Curico", "Talca", "Linares", "Cauquenes", "San Javier",
              "Parral", "Maule", "Teno", "Romeral", "Pelarco", "Constitucion"],
    "La Araucanía": [
        "Angol", "Carahue", "Cholchol", "Collipulli", "Cunco", "Curacautín",
        "Curarrehue", "Ercilla", "Freire", "Galvarino", "Gorbea", "Lautaro",
        "Loncoche", "Lonquimay", "Los Sauces", "Lumaco", "Melipeuco",
        "Nueva Imperial", "Padre Las Casas", "Perquenco", "Pitrufquén",
        "Pucón", "Purén", "Renaico", "Saavedra", "Temuco",
        "Teodoro Schmidt", "Toltén", "Traiguén", "Victoria", "Vilcún",
        "Villarrica"],
}

USER_AGENT = "AlertaFuego-USM/2026 (Python)"
NIVELES = ["VERDE", "AMARILLO", "NARANJA", "ROJO"]
# CORREGIR 6: deben ser las 12 columnas del enunciado, en el mismo orden.
CSV_COLUMNS = [
    "comuna", "fecha", "temp_max_c", "humedad_min_pct",
    "viento_max_kmh", "condiciones", "nivel",
]


# /******** Funcion: validar_rut ********************
# Descripcion: valida un RUT chileno mediante modulo 11.
# Parametros:
# rut: RUT con o sin formato.
# Retorno: True si el RUT y su digito verificador son validos.
# ***************************************************/
def validar_rut(rut: str) -> bool:
    if not isinstance(rut, str):
        return False
    limpio = rut.strip().replace(".", "").replace("-", "").upper()
    if not re.fullmatch(r"[0-9]+[0-9K]", limpio):
        return False
    cuerpo, dv = limpio[:-1], limpio[-1]
    if not cuerpo or not cuerpo.isdigit():
        return False

    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - (suma % 11)
    calculado = "0" if resto == 11 else "K" if resto == 10 else str(resto)
    return dv == calculado


# /******** Funcion: calcular_parametros ********************
# Descripcion: calcula region y umbrales desde el cuerpo del RUT.
# Parametros:
# rut: RUT chileno.
# Retorno: diccionario con region, T, H, V y separador, o {} si es invalido.
# ***************************************************/
def calcular_parametros(rut: str) -> dict:
    if not validar_rut(rut):
        return {}
    limpio = rut.strip().replace(".", "").replace("-", "").upper()
    cuerpo = limpio[:-1]
    dv = limpio[-1]

    # CORREGIR 1: reescribir hasta el return con el enunciado al lado.
    # u es el último dígito y c el antepenúltimo: aquí están al revés.
    # R usa los dos últimos dígitos como número, no la suma de los tres.
    # T, H y V salen de c, d y u por separado, no de r.
    u = int(cuerpo[-3]) if len(cuerpo) >= 3 else int(cuerpo[-1])
    d = int(cuerpo[-2]) if len(cuerpo) >= 2 else 0
    c = int(cuerpo[-1])
    r = (u + d + c) % 16
    # CORREGIR 2: el separador de un DV impar es otro.
    separador = ";" if dv.isdigit() and int(dv) % 2 == 0 else "," if dv.isdigit() else "\t"

    return {
        "region": REGIONES[r],
        "T": 22 + r,
        "H": 19 + r,
        "V": 21 + r,
        "separador": separador,
    }


# /******** Funcion: parsear_hectareas ********************
# Descripcion: extrae una superficie en hectareas de texto libre.
# Parametros:
# texto: texto que puede contener una superficie.
# Retorno: float o None.
# ***************************************************/
def parsear_hectareas(texto: str):
    if not isinstance(texto, str) or not texto.strip():
        return None
    numero = r"\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?"
    unidad = r"(?:ha\b|hect[aá]reas?\b)"
    patron = re.compile(r"(" + numero + r")\s*" + unidad, re.IGNORECASE)
    coincidencia = patron.search(texto)
    if not coincidencia:
        return None
    valor = coincidencia.group(1).replace(".", "").replace(",", ".")
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _nombre_comuna_patron(nombre: str) -> str:
    pares = {"a": "[aAÁá]", "e": "[eEÉé]", "i": "[iIÍí]",
             "o": "[oOÓó]", "u": "[uUÚú]"}
    return "".join(pares.get(letra.lower(), re.escape(letra)) for letra in nombre)


# /******** Funcion: extraer_incendios ********************
# Descripcion: extrae incendios por comuna y estado desde texto o RSS.
# Parametros:
# texto: XML RSS o texto plano.
# Retorno: lista de diccionarios con comuna, hectareas y estado.
# ***************************************************/
def extraer_incendios(texto: str) -> list:
    if not isinstance(texto, str) or not texto.strip():
        return []

    items = re.findall(r"<item\b[^>]*>(.*?)</item>", texto, re.IGNORECASE | re.DOTALL)
    reportes = items if items else re.split(r"[\r\n]+|(?=</?item>)", texto)

    comunas = []
    for lista in COMUNAS_POR_REGION.values():
        for comuna in lista:
            if comuna not in comunas:
                comunas.append(comuna)

    resultados = []
    vistos = set()
    for reporte in reportes:
        if "<![CDATA[" in reporte:
            reporte = re.sub(r"<!\[CDATA\[|\]\]>", "", reporte)
        for comuna in comunas:
            patron_comuna = re.compile(r"\b" + _nombre_comuna_patron(comuna) + r"\b",
                                       re.IGNORECASE)
            if not patron_comuna.search(reporte):
                continue
            reporte_min = reporte.lower()
            # CORREGIR 5: "activo|activa" calza con "activan alerta", y "control"
            # calza con "fuera de control". Piensa en palabras completas y en el orden.
            # Además, "Región del Maule" calza como la comuna Maule.
            if re.search(r"en\s+combate|combatiendo|activo|activa", reporte_min):
                estado = "en combate"
            elif re.search(r"controlad[oa]s?|control", reporte_min):
                estado = "controlado"
            elif re.search(r"extingu(id[oa]s?|en)|apagado|apagada", reporte_min):
                estado = "extinguido"
            else:
                estado = "desconocido"
            hectareas = parsear_hectareas(reporte)
            clave = (comuna.lower(), hectareas, estado)
            if clave not in vistos:
                vistos.add(clave)
                resultados.append({"comuna": comuna, "hectareas": hectareas,
                                   "estado": estado})
    return resultados


# /******** Funcion: evaluar_condiciones ********************
# Descripcion: compara temperatura, humedad y viento con los umbrales.
# Parametros:
# temp: temperatura maxima; hum: humedad minima; viento: viento maximo.
# params: diccionario obtenido con calcular_parametros.
# Retorno: lista ordenada de condiciones activadas.
# ***************************************************/
def evaluar_condiciones(temp, hum, viento, params: dict) -> list:
    if not isinstance(params, dict):
        return []
    condiciones = []
    try:
        if temp is not None and not isinstance(temp, bool):
            if float(temp) > float(params["T"]):
                condiciones.append("T")
    except (TypeError, ValueError, KeyError):
        pass
    try:
        if hum is not None and not isinstance(hum, bool):
            if float(hum) < float(params["H"]):
                condiciones.append("H")
    except (TypeError, ValueError, KeyError):
        pass
    try:
        if viento is not None and not isinstance(viento, bool):
            if float(viento) >= float(params["V"]):
                condiciones.append("V")
    except (TypeError, ValueError, KeyError):
        pass
    return condiciones


# /******** Funcion: nivel_alerta ********************
# Descripcion: convierte condiciones e incendios en nivel de alerta.
# Parametros:
# condiciones: lista T/H/V; incendios_en_combate: cantidad.
# Retorno: uno de VERDE, AMARILLO, NARANJA o ROJO.
# ***************************************************/
def nivel_alerta(condiciones: list, incendios_en_combate: int) -> str:
    indice = len(condiciones) if isinstance(condiciones, list) else 0
    try:
        if incendios_en_combate is not None and int(incendios_en_combate) >= 1:
            indice += 1
    except (TypeError, ValueError, NameError):
        pass
    return NIVELES[min(indice, len(NIVELES) - 1)]


# /******** Funcion: leer_config ********************
# Descripcion: carga la configuracion JSON.
# Parametros:
# ruta: ruta al archivo config.json.
# Retorno: diccionario o {} ante un error; imprime un mensaje claro.
# ***************************************************/
def leer_config(ruta="config.json"):
    ruta = Path(ruta)
    try:
        with ruta.open("r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except FileNotFoundError:
        print("Error: no se encontro el archivo de configuracion: {}".format(ruta))
    except json.JSONDecodeError as error:
        print("Error: config.json esta mal escrito (linea {}, columna {})."
              .format(error.lineno, error.colno))
    except OSError as error:
        print("Error al leer config.json: {}".format(error))
    return {}


# /******** Funcion: descargar_fuentes ********************
# Descripcion: descarga pronosticos e incendios y guarda snapshots.
# Parametros:
# config: configuracion; directorio_base: raiz snapshots.
# Retorno: ruta de la carpeta creada.
# ***************************************************/
def descargar_fuentes(config: dict, directorio_base="snapshots"):
    base = Path(directorio_base)
    carpeta = base / datetime.now().strftime("%Y%m%d-%H%M")
    carpeta.mkdir(parents=True, exist_ok=True)
    fuentes = config.get("fuentes", {}) if isinstance(config, dict) else {}
    headers = {"User-Agent": USER_AGENT}
    pronostico = fuentes.get("pronostico", "")
    if pronostico:
        # CORREGIR 8: descarga la URL base sin parámetros y siempre da error 400.
        descargar_url(pronostico, carpeta / "pronostico.json", headers=headers)
    else:
        print("Aviso: no hay URL de pronostico configurada.")

    incendio_urls = []
    if isinstance(fuentes.get("incendios"), list):
        incendio_urls = fuentes["incendios"]
    elif fuentes.get("incendios"):
        incendio_urls = [fuentes["incendios"]]
    for indice, url in enumerate(incendio_urls, start=1):
        nombre = "incendios{}.xml".format(indice)
        descargar_url(url, carpeta / nombre, headers=headers)
        time.sleep(1)

    for indice, comuna in enumerate(config.get("comunas", []), start=1):
        if not isinstance(comuna, dict):
            continue
        lat = comuna.get("latitud")
        lon = comuna.get("longitud")
        if lat is None or lon is None:
            continue
        url = ("{}?latitude={}&longitude={}&timezone=America/Santiago"
               "&forecast_days=3&daily=temperature_2m_max,"
               "relative_humidity_2m_min,wind_speed_10m_max").format(
                   pronostico, lat, lon)
        descargar_url(url, carpeta / "pronostico{}.json".format(indice),
                      headers=headers)
        time.sleep(1)
    return carpeta


def descargar_url(url: str, destino: Path, headers=None):
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        respuesta = requests.get(url, headers=headers, timeout=20)
        respuesta.raise_for_status()
        destino.write_bytes(respuesta.content)
        print("Descargado: {}".format(url))
        return True
    except requests.RequestException as error:
        print("Aviso: no se pudo descargar {}: {}".format(url, error))
        return False


# /******** Funcion: leer_pronostico ********************
# Descripcion: convierte el JSON diario en filas por fecha.
# Parametros:
# datos: diccionario JSON ya cargado.
# Retorno: lista de diccionarios con fecha y variables diarias.
# ***************************************************/
def leer_pronostico(datos):
    if not isinstance(datos, dict) or not isinstance(datos.get("daily"), dict):
        return []
    daily = datos["daily"]
    fechas = daily.get("time", [])
    temperaturas = daily.get("temperature_2m_max", [])
    humedades = daily.get("relative_humidity_2m_min", [])
    vientos = daily.get("wind_speed_10m_max", [])
    filas = []
    for indice, fecha in enumerate(fechas):
        def valor(lista):
            return lista[indice] if indice < len(lista) else None
        filas.append({
            "fecha": fecha,
            "temp_max_c": valor(temperaturas),
            "humedad_min_pct": valor(humedades),
            "viento_max_kmh": valor(vientos),
        })
    return filas


def cargar_json(path):
    try:
        with Path(path).open("r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except (OSError, json.JSONDecodeError) as error:
        print("Aviso: no se pudo leer {}: {}".format(path, error))
        return {}


# /******** Funcion: escribir_csv ********************
# Descripcion: escribe las filas calculadas en CSV.
# Parametros:
# filas: filas de salida; ruta: destino; separador: separador CSV.
# ***************************************************/
# CORREGIR 6: el nombre debe ser AlertaFuegoAAAAMMDD-HHMM, igual en el XLSX.
def escribir_csv(filas, ruta="resultados/alertafuego.csv", separador=";"):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    columnas = CSV_COLUMNS
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas, delimiter=separador)
        escritor.writeheader()
        for fila in filas:
            escritor.writerow({columna: fila.get(columna, "") for columna in columnas})
    print("CSV generado: {}".format(ruta))
    return ruta


# /******** Funcion: escribir_xlsx ********************
# Descripcion: escribe detalle y resumen en un libro XLSX.
# Parametros:
# filas: filas de detalle; ruta: archivo de destino.
# ***************************************************/
def escribir_xlsx(filas, ruta="resultados/alertafuego.xlsx"):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    libro = Workbook()
    detalle = libro.active
    detalle.title = "Detalle"
    detalle.append(CSV_COLUMNS)
    for fila in filas:
        detalle.append([fila.get(columna, "") for columna in CSV_COLUMNS])

    resumen = libro.create_sheet("Resumen")
    resumen.append(["comuna", "nivel_maximo", "dia"])
    mejores = {}
    for fila in filas:
        comuna = fila.get("comuna", "")
        nivel = fila.get("nivel", "VERDE")
        if comuna not in mejores or NIVELES.index(nivel) > NIVELES.index(mejores[comuna]["nivel"]):
            mejores[comuna] = {"nivel": nivel, "dia": fila.get("fecha", "")}
    for comuna, datos in mejores.items():
        resumen.append([comuna, datos["nivel"], datos["dia"]])

    libro.save(str(ruta))
    print("XLSX generado: {}".format(ruta))
    return ruta


# Alias descriptivos para reutilizar las funciones desde otros scripts o pruebas.
leer_config_json = leer_config
descargar_url_fuente = descargar_url
leer_pronostico_comuna = leer_pronostico
guardar_csv = escribir_csv
guardar_xlsx = escribir_xlsx


def _parsear_pubdate(texto):
    coincidencia = re.search(r"<pubDate>(.*?)</pubDate>", texto,
                             re.IGNORECASE | re.DOTALL)
    if not coincidencia:
        return None
    try:
        return parsedate_to_datetime(re.sub(r"<!\[CDATA\[|\]\]>", "",
                                            coincidencia.group(1)).strip())
    except (TypeError, ValueError):
        return None


def procesar_datos(config, carpeta, offline=False):
    params = calcular_parametros(config.get("rut", ""))
    if not params:
        print("Error: el RUT configurado no es valido.")
        return []

    region = params["region"]
    comunas_validas = COMUNAS_POR_REGION.get(region, [])
    filas = []
    carpeta = Path(carpeta)
    ahora = datetime.now(timezone.utc) if not offline else None

    if offline:
        try:
            # CORREGIR 7: el nombre de la carpeta está en hora de Chile, no en UTC.
            # Compara con la línea del modo normal: las dos deben dar el mismo instante.
            ahora = datetime.strptime(carpeta.name, "%Y%m%d-%H%M").replace(
                tzinfo=timezone.utc)
        except ValueError:
            ahora = datetime.now(timezone.utc)
    limite = ahora - timedelta(hours=24) if ahora else None

    incendios = []
    for xml in sorted(carpeta.glob("incendios*.xml")):
        contenido = xml.read_text(encoding="utf-8", errors="replace")
        items = re.findall(r"<item\b[^>]*>(.*?)</item>", contenido,
                           re.IGNORECASE | re.DOTALL)
        reportes = items if items else [contenido]
        for reporte in reportes:
            fecha = _parsear_pubdate(reporte)
            if limite is not None and fecha is not None:
                if fecha.tzinfo is None:
                    fecha = fecha.replace(tzinfo=timezone.utc)
                if fecha < limite:
                    continue
            incendios.extend(extraer_incendios(reporte))

    conteo_en_combate = {}
    for incendio in incendios:
        if incendio["estado"] == "en combate":
            nombre = incendio["comuna"]
            conteo_en_combate[nombre] = conteo_en_combate.get(nombre, 0) + 1

    for indice, comuna in enumerate(config.get("comunas", []), start=1):
        nombre = comuna.get("nombre", "")
        # CORREGIR 4: solo iguala la "á", por eso rechaza "Curicó". Ya tienes
        # una función que arma un patrón tolerante a tildes: ¿puedes reutilizarla?
        nombre_validado = next((valida for valida in comunas_validas
                                if _nombre_comuna_patron(valida) and
                                re.sub(r"[áÁ]", "a", nombre.lower()) ==
                                re.sub(r"[áÁ]", "a", valida.lower())),
                               None)
        if nombre_validado is None:
            # CORREGIR 4: el enunciado pide terminar el script, no seguir.
            print("Aviso: la comuna {} no pertenece a {}."
                  .format(nombre, region))
            continue
        archivo = carpeta / "pronostico{}.json".format(indice)
        datos = cargar_json(archivo) if archivo.exists() else {}
        for pronostico in leer_pronostico(datos):
            condiciones = evaluar_condiciones(
                pronostico["temp_max_c"], pronostico["humedad_min_pct"],
                pronostico["viento_max_kmh"], params)
            nivel = nivel_alerta(condiciones,
                                 conteo_en_combate.get(nombre_validado, 0))
            fila = dict(pronostico)
            fila.update({
                "comuna": nombre_validado,
                "condiciones": ",".join(condiciones),
                "nivel": nivel,
            })
            filas.append(fila)
    return filas


def ejecutar(config, carpeta=None, offline=False):
    if not config:
        return 1
    rut = config.get("rut", "")
    params = calcular_parametros(rut)
    if not params:
        print("Error: el RUT configurado no es valido.")
        return 1
    print("RUT:", rut)
    print("Region:", params["region"])
    print("Umbrales: T>{} H<{} V>={}".format(params["T"], params["H"], params["V"]))
    print("Fuente pronostico:", config.get("fuentes", {}).get("pronostico", ""))

    if offline:
        carpeta = Path(carpeta)
        if not carpeta.is_dir():
            print("Error: no existe la carpeta snapshot: {}".format(carpeta))
            return 1
    else:
        carpeta = descargar_fuentes(config)

    filas = procesar_datos(config, carpeta, offline=offline)
    if not filas:
        print("Aviso: no se generaron filas de resultados.")
        return 1
    escribir_csv(filas, separador=params["separador"])
    escribir_xlsx(filas)
    for fila in sorted(filas, key=lambda x: NIVELES.index(x["nivel"]), reverse=True):
        print("{} {}: {}".format(fila["comuna"], fila["fecha"], fila["nivel"]))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Monitor de riesgo AlertaFuego")
    parser.add_argument("--offline", metavar="SNAPSHOT",
                        help="Procesar una carpeta snapshots existente")
    argumentos = parser.parse_args()
    configuracion = leer_config("config.json")
    codigo = ejecutar(configuracion, argumentos.offline, offline=bool(argumentos.offline))
    raise SystemExit(codigo)
