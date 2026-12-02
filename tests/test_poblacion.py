"""Pruebas de src/mcdi501/poblacion.py con tablas pequeñas y con los datos reales del proyecto."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from mcdi501 import poblacion as pobl  # noqa: E402

ENTRADA = RAIZ / "data" / "raw" / "incidencias_limpio_mcdi500.csv"


def tabla_chica():
    return pd.DataFrame({
        "tt": ["A", "B", "C", "D", "E"], "sitios": ["S1", "S2  S3", "S4", "S5", "S6"],
        "criticidad": ["P3", "P3E", "P4", "P1", "P3"],
        "estado": ["Cerrada", "Cerrada", "Cerrada", "Abierta", "Cancelada"],
        "duracion_min": [480.0, 600.0, 900.0, np.nan, 30.0],
        "fecha_inicio": pd.to_datetime(["2026-10-01 08:00", "2026-10-06 20:00", "2026-10-07 10:00",
                                        "2026-10-20 23:30", "2026-10-21 01:00"]),
        "hora_inicio": [8, 20, 10, 23, 1], "tipo_incidencia_noc": ["Energía", "Tx Propia", "Energía", "Hardware", "Energía"],
        "n_regiones": [1, 2, 1, 1, 1], "region_principal": ["RM", "V", "RM", "X", "RM"], "q_sitios": [1, 2, 1, 1, 1],
    })


class PruebasPoblacionChica(unittest.TestCase):
    def setUp(self):
        self.pob = pobl.definir_poblacion(tabla_chica())

    def test_normal_filtra_criticidad_y_canceladas(self):
        self.assertEqual(self.pob["tt"].tolist(), ["A", "B", "D"])      # P4 y la cancelada quedan fuera

    def test_limite_umbral_exacto_no_es_prolongada(self):
        # 480 minutos exactos no superan las 8 horas; la abierta cuenta como prolongada
        self.assertEqual(self.pob["prolongada"].tolist(), [0, 1, 1])

    def test_normal_p3e_se_trata_como_p3(self):
        self.assertNotIn("P3E", self.pob["criticidad_uso"].tolist())

    def test_normal_variables_de_trabajo(self):
        self.assertEqual(self.pob["tipo_falla"].tolist(), ["Energía", "Tx Propia", "Otros"])
        self.assertEqual(self.pob["franja"].astype(str).tolist(), ["07-12", "19-23", "19-23"])
        self.assertEqual(self.pob["multirregion"].tolist(), [0, 1, 0])

    def test_excepcion_falta_columna(self):
        with self.assertRaises(KeyError):
            pobl.definir_poblacion(tabla_chica().drop(columns="estado"))


class PruebasMcar(unittest.TestCase):
    def test_normal_proporcion_y_reproducible(self):
        datos = pd.DataFrame({"q": np.arange(200)})
        a, orig = pobl.aplicar_mcar(datos, "q", 0.12, semilla=42)
        b, _ = pobl.aplicar_mcar(datos, "q", 0.12, semilla=42)
        self.assertEqual(int(a["q"].isna().sum()), 24)
        pd.testing.assert_series_equal(a["q"], b["q"])
        self.assertTrue((orig == datos["q"]).all())                 # los originales quedan intactos
        self.assertFalse(datos["q"].isna().any())                    # la entrada no se modifica

    def test_excepcion_proporcion_invalida(self):
        with self.assertRaises(ValueError):
            pobl.aplicar_mcar(pd.DataFrame({"q": [1, 2]}), "q", 1.5)

    def test_limite_incidencias_por_dia_rellena_ceros(self):
        conteo = pobl.incidencias_por_dia(pd.DataFrame({"dia": [1, 1, 3]}), dias_del_mes=4)
        self.assertEqual(conteo.tolist(), [2, 0, 1, 0])


@unittest.skipUnless(ENTRADA.exists(), "falta la tabla de entrada")
class PruebasConDatosReales(unittest.TestCase):
    """Reproduce las cifras de la revisión del docente (01-12-2026)."""

    @classmethod
    def setUpClass(cls):
        cls.pob = pobl.definir_poblacion(pobl.cargar(ENTRADA))

    def test_normal_poblacion_y_objetivo(self):
        self.assertEqual(len(self.pob), 2384)
        self.assertEqual(int(self.pob["prolongada"].sum()), 1180)

    def test_normal_faltantes_estructurales(self):
        self.assertEqual(int(self.pob["duracion_min"].isna().sum()), 80)
        self.assertEqual(int((self.pob["duracion_min"] == 0).sum()), 74)

    def test_normal_dias_pico_y_multirregion(self):
        conteo = pobl.incidencias_por_dia(self.pob)
        self.assertEqual((int(conteo[6]), int(conteo[20])), (163, 160))
        self.assertEqual(int(self.pob["multirregion"].sum()), 33)


if __name__ == "__main__":
    unittest.main()
