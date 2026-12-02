"""Carga de la tabla de incidencias, población de estudio, variable objetivo y variables de trabajo.

Una sola definición para todo el proyecto, según la revisión del docente (01-12-2026):
- población: incidencias que afectan el uptime (criticidad P1, P2, P3 y P3E), sin canceladas;
- objetivo: falla prolongada, más de 8 horas sin servicio; las abiertas cuentan como prolongadas;
- P3E se trata como P3, porque se asigna cuando una P3 pasa las 24 horas y delata el objetivo.
"""
from pathlib import Path

import numpy as np
import pandas as pd

CRITICIDADES_UPTIME = ("P1", "P2", "P3", "P3E")
UMBRAL_MIN = 480                       # 8 horas
FRANJAS = ["00-06", "07-12", "13-18", "19-23"]
DIAS = {0: "1 lun", 1: "2 mar", 2: "3 mié", 3: "4 jue", 4: "5 vie", 5: "6 sáb", 6: "7 dom"}
# Columnas que delatan o definen el objetivo: no se usan como predictores (revisión del docente, punto 2)
EXCLUIDAS = ("criticidad", "es_extendida", "fecha_cierre", "duracion_min", "estado", "tiempo_respuesta_h")


def cargar(ruta):
    """Lee la tabla limpia de MCDI500. Lanza FileNotFoundError si la ruta no existe."""
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No existe la tabla de entrada: {ruta}")
    return pd.read_csv(ruta, parse_dates=["fecha_inicio", "fecha_cierre"])


def tipo_agrupado(tipo):
    """Energía y las dos transmisiones quedan solas; el resto (14 categorías pequeñas) va a «Otros»."""
    if tipo in ("Energía", "Tx Proveedor", "Tx Propia"):
        return tipo
    return "Otros"


def definir_poblacion(todo, umbral_min=UMBRAL_MIN):
    """Devuelve la población de estudio con el objetivo y las variables de trabajo.

    Lanza KeyError si falta alguna columna necesaria.
    """
    necesarias = {"criticidad", "estado", "duracion_min", "fecha_inicio", "hora_inicio", "tipo_incidencia_noc",
                  "n_regiones", "region_principal", "q_sitios", "tt", "sitios"}
    faltan = necesarias - set(todo.columns)
    if faltan:
        raise KeyError(f"Faltan columnas: {sorted(faltan)}")
    pob = todo[todo["criticidad"].isin(CRITICIDADES_UPTIME) & (todo["estado"] != "Cancelada")].copy()
    pob["prolongada"] = ((pob["duracion_min"] > umbral_min) | (pob["estado"] == "Abierta")).astype(int)
    pob["criticidad_uso"] = pob["criticidad"].replace({"P3E": "P3"})
    pob["tipo_falla"] = pob["tipo_incidencia_noc"].map(tipo_agrupado)
    pob["franja"] = pd.cut(pob["hora_inicio"], [-1, 6, 12, 18, 23], labels=FRANJAS)
    pob["dia_semana"] = pob["fecha_inicio"].dt.day_of_week.map(DIAS)
    pob["dia"] = pob["fecha_inicio"].dt.day
    pob["multirregion"] = (pob["n_regiones"] > 1).astype(int)
    pob["duracion_h"] = pob["duracion_min"] / 60
    pob["log_duracion"] = np.log(pob["duracion_h"].where(pob["duracion_h"] > 0))
    return pob


def aplicar_mcar(datos, columna, proporcion, semilla=42):
    """Borra al azar (MCAR) una proporción de los valores de una columna.

    Devuelve una copia con los faltantes y la serie con los valores originales. Lanza ValueError si la proporción no
    está entre 0 y 1, y KeyError si la columna no existe.
    """
    if columna not in datos.columns:
        raise KeyError(columna)
    if not 0 < proporcion < 1:
        raise ValueError("La proporción debe estar entre 0 y 1")
    copia = datos.copy()
    originales = copia[columna].copy()
    rng = np.random.default_rng(semilla)
    idx = rng.choice(copia.index.to_numpy(), size=int(round(proporcion * len(copia))), replace=False)
    copia[columna] = copia[columna].astype(float)
    copia.loc[idx, columna] = np.nan
    return copia, originales


def incidencias_por_dia(pob, dias_del_mes=31):
    """Cuenta incidencias por día de inicio; los días sin incidencias quedan en cero."""
    conteo = pob["dia"].value_counts().reindex(range(1, dias_del_mes + 1), fill_value=0)
    conteo.index.name = "dia"
    return conteo
