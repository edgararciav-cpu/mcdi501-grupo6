"""Pruebas de src/mcdi501/resultados.py y de que el JSON de la S1 coincide con un recálculo independiente."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from mcdi501 import inferencia as inf, poblacion as pobl, resultados as res  # noqa: E402

JSON_S1 = RAIZ / "docs" / "resultados_s1.json"
ENTRADA = RAIZ / "data" / "raw" / "incidencias_limpio_mcdi500.csv"


class PruebasJson(unittest.TestCase):
    def test_normal_guardar_y_leer(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = res.guardar({"a": np.float64(1.23456789), "b": [np.int64(3)]}, Path(carpeta) / "r.json")
            self.assertEqual(res.leer(ruta), {"a": 1.23457, "b": [3]})

    def test_limite_coinciden_con_tolerancia(self):
        self.assertTrue(res.coinciden({"x": 1.0000001}, {"x": 1.0}))
        self.assertFalse(res.coinciden({"x": 1.1}, {"x": 1.0}))
        self.assertFalse(res.coinciden({"x": 1.0}, {"y": 1.0}))


@unittest.skipUnless(JSON_S1.exists() and ENTRADA.exists(), "faltan el JSON de la S1 o la entrada")
class PruebasJsonS1(unittest.TestCase):
    """Lo que dice el informe (leído desde el JSON) tiene que salir igual al recalcular desde los datos."""

    @classmethod
    def setUpClass(cls):
        cls.r = res.leer(JSON_S1)
        cls.pob = pobl.definir_poblacion(pobl.cargar(ENTRADA))

    def test_normal_proporcion_de_prolongadas(self):
        rec = inf.ic_wilson(int(self.pob["prolongada"].sum()), len(self.pob))
        self.assertTrue(res.coinciden(self.r["estimaciones_95"]["prop_prolongadas"]["li"], rec["li"]))

    def test_normal_media_log_duracion(self):
        rec = inf.ic_media(self.pob["log_duracion"])
        self.assertTrue(res.coinciden(self.r["estimaciones_95"]["media_log_duracion"]["estimacion"], rec["estimacion"]))

    def test_normal_chi2_franja(self):
        import pandas as pd
        rec = inf.chi2_independencia(pd.crosstab(self.pob["franja"], self.pob["prolongada"]))
        self.assertTrue(res.coinciden(self.r["pruebas"]["chi2_franja"]["todas"]["chi2"], rec["chi2"]))


if __name__ == "__main__":
    unittest.main()
