"""Pruebas de los métodos de remuestreo y simulación (Sumativa 2)."""
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mcdi501 import remuestreo as rm  # noqa: E402


class Bootstrap(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(1).normal(10, 2, 400)

    def test_media_cerca_del_intervalo_t(self):
        r, dist = rm.ic_bootstrap(self.x, rm.media, B=4000)
        ee_t = self.x.std(ddof=1) / np.sqrt(len(self.x))
        self.assertEqual(len(dist), 4000)
        self.assertAlmostEqual(r["ee_bootstrap"], ee_t, delta=0.1 * ee_t)
        self.assertLess(r["perc_li"], r["estimacion"])
        self.assertLess(r["estimacion"], r["perc_ls"])
        self.assertLess(r["bca_li"], r["bca_ls"])

    def test_misma_semilla_mismo_resultado(self):
        a, _ = rm.ic_bootstrap(self.x, rm.mediana, B=1000)
        b, _ = rm.ic_bootstrap(self.x, rm.mediana, B=1000)
        self.assertEqual(a, b)

    def test_media_geometrica(self):
        log_x = np.log([1, 10, 100])
        self.assertAlmostEqual(rm.media_geometrica(log_x), 10.0)

    def test_spearman_igual_a_scipy(self):
        rng = np.random.default_rng(2)
        x = rng.integers(0, 20, 300)
        y = x + rng.normal(0, 5, 300)
        self.assertAlmostEqual(rm.rho_spearman(x, y), stats.spearmanr(x, y).statistic, places=10)

    def test_pareado_descarta_incompletos(self):
        x = np.array([1, 2, 3, 4, np.nan, 6, 7, 8])
        y = np.array([2, 1, 4, 3, 5, np.nan, 8, 7])
        r, _ = rm.ic_bootstrap((x, y), rm.rho_spearman, B=500, pareado=True)
        self.assertEqual(r["n"], 6)

    def test_pocos_datos(self):
        with self.assertRaises(ValueError):
            rm.ic_bootstrap([1.0, np.nan], rm.media)


class Bloques(unittest.TestCase):
    def test_bloques_constantes(self):
        valores = np.repeat([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 10)
        bloques = np.repeat(range(6), 10)
        r, dist = rm.bootstrap_por_bloques(valores, bloques, np.mean, B=2000)
        self.assertEqual(r["bloques"], 6)
        self.assertAlmostEqual(r["estimacion"], 3.5)
        self.assertGreater(r["ee_bootstrap"], 0.5)   # la variabilidad viene de los bloques, no de las filas

    def test_pocos_bloques(self):
        with self.assertRaises(ValueError):
            rm.bootstrap_por_bloques([1, 2, 3], [0, 1, 2], np.mean)


class Permutacion(unittest.TestCase):
    def test_grupos_iguales_no_rechaza(self):
        rng = np.random.default_rng(3)
        r, dist = rm.permutacion(rng.normal(0, 1, 80), rng.normal(0, 1, 120), B=2000)
        self.assertGreater(r["p_permutacion"], 0.05)
        self.assertEqual(len(dist), 2000)

    def test_grupos_distintos_rechaza(self):
        rng = np.random.default_rng(4)
        r, _ = rm.permutacion(rng.normal(1, 1, 80), rng.normal(0, 1, 120), B=2000)
        self.assertLess(r["p_permutacion"], 0.01)

    def test_t_welch_igual_a_scipy(self):
        rng = np.random.default_rng(5)
        a, b = rng.normal(0, 1, 30), rng.normal(0.5, 3, 50)
        self.assertAlmostEqual(rm.t_welch(a, b), stats.ttest_ind(a, b, equal_var=False).statistic, places=10)

    def test_holm(self):
        r = rm.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(r["a"]["p_holm"], 0.03)
        self.assertAlmostEqual(r["c"]["p_holm"], 0.06)
        self.assertAlmostEqual(r["b"]["p_holm"], 0.06)
        self.assertTrue(r["a"]["rechaza"])
        self.assertFalse(r["b"]["rechaza"])


class Jackknife(unittest.TestCase):
    def test_media_igual_a_formula(self):
        x = np.random.default_rng(6).normal(0, 3, 200)
        r, infl = rm.jackknife(x, np.mean)
        self.assertAlmostEqual(r["ee_jackknife"], x.std(ddof=1) / np.sqrt(len(x)), places=10)
        self.assertAlmostEqual(r["sesgo"], 0.0, places=10)
        self.assertEqual(len(infl), 200)

    def test_detecta_valor_influyente(self):
        x = np.r_[np.ones(30), 100.0]
        _, infl = rm.jackknife(x, np.mean)
        self.assertEqual(int(np.argmax(np.abs(infl))), 30)


class MonteCarlo(unittest.TestCase):
    def test_parametros_reproducen_media_y_varianza(self):
        r, p = rm.parametros_binomial_negativa(80, 700)
        x = np.random.default_rng(7).negative_binomial(r, p, 200_000)
        self.assertAlmostEqual(x.mean(), 80, delta=0.5)
        self.assertAlmostEqual(x.var(), 700, delta=20)

    def test_sin_sobredispersion(self):
        with self.assertRaises(ValueError):
            rm.parametros_binomial_negativa(80, 60)

    def test_simular_meses(self):
        inc, prol = rm.simular_meses(80, 700, 0.5, iteraciones=2000)
        self.assertEqual(inc.shape, (2000, 31))
        self.assertTrue((prol <= inc).all())
        self.assertAlmostEqual(prol.sum() / inc.sum(), 0.5, delta=0.01)

    def test_poisson(self):
        inc, _ = rm.simular_meses(80, 700, 0.5, iteraciones=5000, distribucion="poisson")
        self.assertAlmostEqual(inc.var(), 80, delta=5)

    def test_cobertura_cerca_del_nominal(self):
        r = rm.cobertura_ic_t(80, 700, n=31, iteraciones=5000)
        self.assertAlmostEqual(r["cobertura"], 0.95, delta=0.02)


if __name__ == "__main__":
    unittest.main()
