"""Guardar y leer los resultados de cada sumativa en JSON, y compararlos con tolerancia numérica.

Se compara con tolerancia y no con huellas exactas porque el último decimal puede cambiar entre sistemas operativos
(lección de la retroalimentación de MCDI500).
"""
import json
import math
from pathlib import Path

import numpy as np


def limpiar(obj):
    """Convierte tipos de numpy y pandas a tipos de Python y redondea a 6 cifras significativas."""
    if isinstance(obj, dict):
        return {str(k): limpiar(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [limpiar(v) for v in obj]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        x = float(obj)
        return x if (math.isnan(x) or math.isinf(x) or x == 0) else float(f"{x:.6g}")
    return obj


def guardar(obj, ruta):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(limpiar(obj), ensure_ascii=False, indent=1), encoding="utf-8")
    return ruta


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def coinciden(a, b, tol_rel=1e-4):
    """True si dos estructuras tienen las mismas claves y sus números coinciden con tolerancia relativa."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(coinciden(a[k], b[k], tol_rel) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(coinciden(x, y, tol_rel) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=tol_rel, abs_tol=1e-9)
    return a == b
