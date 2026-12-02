"""Pruebas de src/mcdi501/inferencia.py: casos normales, límite y de excepción.

Se ejecutan desde la raíz del proyecto con:  python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from mcdi501 import inferencia as inf  # noqa: E402


class PruebasIntervalos(unittest.TestCase):
    def test_normal_ic_media_coincide_con_scipy(self):
        x = np.array([2.0, 4.0, 4.0, 5.0, 7.0, 9.0])
        r = inf.ic_media(x)
        li, ls = stats.t.interval(0.95, len(x) - 1, loc=x.mean(), scale=stats.sem(x))
        self.assertAlmostEqual(r["li"], li)
        self.assertAlmostEqual(r["ls"], ls)

    def test_limite_ic_media_ignora_faltantes(self):
        self.assertEqual(inf.ic_media([1.0, np.nan, 3.0])["n"], 2)

    def test_excepcion_ic_media_sin_datos(self):
        with self.assertRaises(ValueError):
            inf.ic_media([np.nan])

    def test_normal_ic_mediana_contiene_la_mediana(self):
        x = np.arange(1, 101)
        r = inf.ic_mediana(x)
        self.assertEqual(r["estimacion"], 50.5)
        self.assertLess(r["li"], 50.5)
        self.assertGreater(r["ls"], 50.5)
        # rangos l = floor(50 - 9.8) = 40 y u = ceil(1 + 50 + 9.8) = 61 (base 1)
        self.assertEqual((r["li"], r["ls"]), (40.0, 61.0))

    def test_limite_ic_mediana_datos_constantes(self):
        r = inf.ic_mediana([7, 7, 7, 7, 7])
        self.assertEqual((r["li"], r["estimacion"], r["ls"]), (7.0, 7.0, 7.0))

    def test_normal_wilson_conocido(self):
        r = inf.ic_wilson(1180, 2384)
        self.assertAlmostEqual(r["estimacion"], 1180 / 2384)
        self.assertAlmostEqual(r["li"], 0.4749, places=4)
        self.assertAlmostEqual(r["ls"], 0.5150, places=4)

    def test_limite_wilson_cero_exitos(self):
        r = inf.ic_wilson(0, 20)
        self.assertEqual(r["li"], 0.0)
        self.assertGreater(r["ls"], 0.0)

    def test_excepcion_wilson_exitos_mayor_que_n(self):
        with self.assertRaises(ValueError):
            inf.ic_wilson(5, 3)


class PruebasHipotesis(unittest.TestCase):
    def test_normal_chi2_coincide_con_scipy(self):
        tabla = pd.DataFrame([[10, 20], [30, 25], [15, 40]])
        r = inf.chi2_independencia(tabla)
        chi2, p, gl, _ = stats.chi2_contingency(tabla, correction=False)
        self.assertAlmostEqual(r["chi2"], chi2)
        self.assertAlmostEqual(r["p_valor"], p)
        self.assertEqual(r["gl"], gl)
        self.assertTrue(0 <= r["v_cramer"] <= 1)

    def test_limite_chi2_independencia_perfecta(self):
        r = inf.chi2_independencia(pd.DataFrame([[10, 10], [20, 20]]))
        self.assertAlmostEqual(r["chi2"], 0.0)
        self.assertAlmostEqual(r["v_cramer"], 0.0)

    def test_excepcion_chi2_una_columna(self):
        with self.assertRaises(ValueError):
            inf.chi2_independencia(pd.DataFrame([[1], [2]]))

    def test_normal_interpretar_v_segun_cohen(self):
        self.assertEqual(inf.interpretar_v(0.20, (4, 2)), "pequeño")
        self.assertEqual(inf.interpretar_v(0.35, (4, 2)), "mediano")
        self.assertEqual(inf.interpretar_v(0.05, (4, 2)), "despreciable")

    def test_normal_welch_coincide_con_scipy(self):
        rng = np.random.default_rng(1)
        a, b = rng.normal(1, 1, 40), rng.normal(0, 2, 200)
        r = inf.welch(a, b)
        ref = stats.ttest_ind(a, b, equal_var=False)
        self.assertAlmostEqual(r["t"], ref.statistic)
        self.assertAlmostEqual(r["p_valor"], ref.pvalue)
        self.assertLess(r["dif_li"], r["diferencia"])
        self.assertGreater(r["dif_ls"], r["diferencia"])

    def test_limite_welch_grupos_iguales_d_cero(self):
        r = inf.welch([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
        self.assertAlmostEqual(r["d_cohen"], 0.0)

    def test_excepcion_welch_grupo_de_un_valor(self):
        with self.assertRaises(ValueError):
            inf.welch([1.0], [1.0, 2.0])

    def test_normal_z_dos_proporciones_coincide_con_statsmodels(self):
        r = inf.z_dos_proporciones(326, 503, 254, 652)
        z, p = proportions_ztest([326, 254], [503, 652])
        self.assertAlmostEqual(r["z"], z)
        self.assertAlmostEqual(r["p_valor"], p)
        self.assertAlmostEqual(r["riesgo_relativo"], (326 / 503) / (254 / 652))

    def test_excepcion_z_proporciones_degenerada(self):
        with self.assertRaises(ValueError):
            inf.z_dos_proporciones(0, 10, 0, 10)

    def test_normal_potencia_crece_con_el_efecto(self):
        baja = inf.potencia_dos_muestras(0.1, 143, 1854)["potencia"]
        alta = inf.potencia_dos_muestras(0.5, 143, 1854)["potencia"]
        self.assertLess(baja, alta)
        self.assertAlmostEqual(inf.potencia_dos_muestras(0.5, 143, 1854)["d_minimo_80"],
                               inf.potencia_dos_muestras(0.1, 143, 1854)["d_minimo_80"])

    def test_excepcion_potencia_grupo_minimo(self):
        with self.assertRaises(ValueError):
            inf.potencia_dos_muestras(0.3, 1, 10)

    def test_normal_spearman_coincide_con_scipy(self):
        x, y = [1, 2, 3, 4, 5, np.nan], [2, 1, 4, 3, 5, 9]
        r = inf.spearman(x, y)
        self.assertEqual(r["n"], 5)
        self.assertAlmostEqual(r["rho"], stats.spearmanr(x[:5], y[:5]).statistic)


if __name__ == "__main__":
    unittest.main()
