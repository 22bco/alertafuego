# Verificador de AlertaFuego (ver DECLARACION_IA.md).
# No es parte del programa: solo lo prueba. Uso: python verificar.py
# Los valores esperados salen del enunciado o se calcularon a mano con él.

import csv
import importlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
COLUMNAS = ["FechaEjecucion", "Region", "Comuna", "FechaPronostico", "TempMax",
            "HumMin", "VientoMax", "Condiciones", "IncendiosEnCombate",
            "HectareasReportadas", "Nivel", "Fuentes"]
fallas = 0


def revisar(nombre, correcto, detalle=""):
    global fallas
    if not correcto:
        fallas += 1
    print("{} {}{}".format("OK   " if correcto else "FALLA", nombre,
                           "" if correcto else "  ->  " + str(detalle)))


def comparar(nombre, funcion, argumentos, esperado):
    try:
        obtenido = funcion(*argumentos)
    except Exception as error:
        obtenido = "excepción {}: {}".format(type(error).__name__, error)
    revisar(nombre, obtenido == esperado,
            "dio {!r}, se esperaba {!r}".format(obtenido, esperado))


def parametros(region, t, h, v, separador):
    return {"region": region, "T": t, "H": h, "V": v, "separador": separador}


programas = sorted(BASE.glob("*_alertafuego.py"))
if len(programas) != 1:
    sys.exit("Debe haber un solo archivo *_alertafuego.py")
programa = programas[0]
sys.path.insert(0, str(BASE))
sys.dont_write_bytecode = True
m = importlib.import_module(programa.stem)
config = json.loads((BASE / "config.json").read_text(encoding="utf-8"))

print("--- Funciones")
for rut, esperado in [("17.436.224-6", True), ("17436224-6", True),
                      ("17.436.224-5", False), ("12345006-k", True),
                      ("12.345.006-K", True), ("", False), (None, False)]:
    comparar("validar_rut({!r})".format(rut), m.validar_rut, [rut], esperado)

# RUT ficticios, elegidos para cubrir DV par, impar, K y 0.
for rut, esperado in [
        ("17.436.224-6", parametros("Maule", 30, 27, 29, ";")),
        ("12345987-3", parametros("O'Higgins", 32, 27, 26, "|")),
        ("12345006-K", parametros("Metropolitana", 28, 25, 25, "\t")),
        ("12345210-0", parametros("Biobío", 30, 26, 25, ";"))]:
    comparar("calcular_parametros({!r})".format(rut), m.calcular_parametros,
             [rut], esperado)

for texto, esperado in [
        ("ha afectado cerca de 1.127 hectáreas", 1127.0),
        ("superficie estimada de 35,5 ha", 35.5),
        ("consumió 2.340,75 Hectáreas de pastizal", 2340.75),
        ("quemó 2340 ha", 2340.0), ("35 habitantes", None),
        ("sin superficie informada", None), (None, None)]:
    comparar("parsear_hectareas({!r})".format(texto), m.parsear_hectareas,
             [texto], esperado)

p = parametros("Maule", 30, 27, 29, ";")
for datos, esperado in [((30, 35, 40), ["V"]), ((31, 25, 29), ["T", "H", "V"]),
                        ((30, 27, 28.9), []), ((None, None, None), [])]:
    comparar("evaluar_condiciones{}".format(datos), m.evaluar_condiciones,
             list(datos) + [p], esperado)
for condiciones, n, esperado in [([], 0, "VERDE"), (["V"], 1, "NARANJA"),
                                 (["V"], 5, "NARANJA"),
                                 (["T", "H", "V"], 2, "ROJO")]:
    comparar("nivel_alerta({}, {})".format(condiciones, n), m.nivel_alerta,
             [condiciones, n], esperado)

print("--- Configuración e incendios")
comunas = [c.get("nombre", "") for c in config.get("comunas", [])]
revisar("config.json tiene un RUT válido", m.validar_rut(config.get("rut")),
        "falta completarlo o está mal")
completas = len(comunas) == 3 and all(comunas) and all(
    c.get("latitud") is not None and c.get("longitud") is not None
    for c in config["comunas"])
revisar("config.json tiene 3 comunas con coordenadas", completas,
        "faltan datos")

for comuna in [c for c in comunas if c]:
    for plantilla, esperado in [
            ("Incendio en combate en {}, 35,5 ha", "en combate"),
            ("Incendio controlado en {}, 35,5 ha", "controlado"),
            ("Incendio extinguido en {}, 35,5 ha", "extinguido"),
            ("Activan alerta en {}: incendio extinguido, 35,5 ha", "extinguido")]:
        for nombre in (comuna, comuna.upper()):
            texto = plantilla.format(nombre)
            try:
                r = m.extraer_incendios(texto)
                bien = (len(r) == 1 and r[0]["estado"] == esperado
                        and r[0]["hectareas"] == 35.5)
            except Exception as error:
                r, bien = repr(error), False
            revisar("extraer_incendios({!r})".format(texto), bien, r)
    r = m.extraer_incendios("Incendio fuera de control en " + comuna)
    revisar("'fuera de control' en {} no es controlado".format(comuna),
            bool(r) and r[0]["estado"] != "controlado", r)
comparar("extraer_incendios(None)", m.extraer_incendios, [None], [])

print("--- Archivos de salida")
archivos = sorted((BASE / "resultados").glob("*.csv"))
revisar("hay al menos un CSV en resultados/", bool(archivos), "no hay ninguno")
separador = (m.calcular_parametros(config.get("rut")) or {}).get("separador", ";")
for archivo in archivos:
    sello = re.fullmatch(r"AlertaFuego(\d{8}-\d{4})\.csv", archivo.name)
    revisar(archivo.name + ": nombre correcto", bool(sello),
            "debe ser AlertaFuegoAAAAMMDD-HHMM.csv")
    with archivo.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f, delimiter=separador))
    revisar(archivo.name + ": columnas", filas[:1] == [COLUMNAS], filas[:1])
    revisar(archivo.name + ": 9 filas", len(filas) == 10, len(filas) - 1)
    revisar(archivo.name + ": tiene su XLSX",
            archivo.with_suffix(".xlsx").exists(), "no está")
    if not sello:
        continue
    snapshot = BASE / "snapshots" / sello.group(1)
    if not snapshot.is_dir():
        revisar(archivo.name + ": tiene su snapshot", False, snapshot.name)
        continue
    # El modo offline corre en una copia temporal, sin tocar tus resultados.
    with tempfile.TemporaryDirectory() as temporal:
        copia = Path(temporal)
        shutil.copy(str(programa), str(copia))
        shutil.copy(str(BASE / "config.json"), str(copia))
        shutil.copytree(str(snapshot), str(copia / "snapshots" / snapshot.name))
        subprocess.run([sys.executable, programa.name, "--offline",
                        "snapshots/" + snapshot.name], cwd=str(copia),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        nuevo = copia / "resultados" / archivo.name
        revisar(archivo.name + ": offline da el mismo CSV",
                nuevo.exists() and nuevo.read_bytes() == archivo.read_bytes(),
                "no se generó o es distinto")

print("\n{} fallas".format(fallas))
sys.exit(1 if fallas else 0)
