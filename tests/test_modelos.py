"""Pruebas de imputación, regresión logística, selección por AIC y bootstrap del modelo (Sumativa 3)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mcdi501 import modelos as mo  # noqa: E402


def datos_sinteticos(n=600, semilla=3):
    rng = np.random.default_rng(semilla)
    franjas = rng.choice(["00-06", "07-12", "13-18", "19-23"], n)
    regiones = rng.choice(["RM", "V", "II", "X", "XI"], n)
    tipo = rng.choice(["Energía", "Tx Propia", "Otros"], n)
    l2q = np.abs(rng.normal(0.8, 1.0, n)) + (regiones == "RM") * 0.5
    eta = -0.3 + 0.6 * (franjas == "00-06") - 0.4 * l2q + 0.5 * (regiones == "II")
    y = (rng.random(n) < 1 / (1 + np.exp(-eta))).astype(int)
    q = np.round(2 ** l2q)
    q[rng.random(n) < 0.12] = np.nan
    return pd.DataFrame({"franja": franjas, "region_principal": regiones, "tipo_falla": tipo, "q_sitios": q,
                         "prolongada": y, "dia": rng.integers(1, 32, n),
                         "dia_semana": rng.choice(["1 lun", "2 mar", "3 mié"], n),
                         "multirregion": rng.integers(0, 2, n)})


class Logit(unittest.TestCase):
    def test_igual_a_statsmodels(self):
        d = datos_sinteticos().dropna()
        X = mo.diseno("C(franja) + C(region_principal) + np.log2(q_sitios)", d)
        fit = mo.ajustar_logit(d["prolongada"], X)
        ref = sm.Logit(d["prolongada"].to_numpy(), X.to_numpy()).fit(disp=0)
        self.assertTrue(fit["convergio"])
        np.testing.assert_allclose(fit["beta"], ref.params, rtol=1e-6, atol=1e-8)
        np.testing.assert_allclose(fit["ee"], ref.bse, rtol=1e-5)
        self.assertAlmostEqual(fit["aic"], ref.aic, places=5)

    def test_rechaza_objetivo_no_binario(self):
        with self.assertRaises(ValueError):
            mo.ajustar_logit([0, 1, 2], np.ones((3, 1)))

    def test_prediccion_en_rango(self):
        d = mo.preparar(datos_sinteticos().dropna())
        fit = mo.ajustar_formula("C(franja) + C(zona)", d)
        p = mo.predecir_formula(fit, d)
        self.assertTrue(((p > 0) & (p < 1)).all())


class Imputacion(unittest.TestCase):
    def setUp(self):
        self.d = mo.preparar(datos_sinteticos())
        self.tr, self.te = mo.dividir(self.d)

    def test_particion_estratificada(self):
        self.assertAlmostEqual(self.tr["prolongada"].mean(), self.te["prolongada"].mean(), delta=0.02)
        self.assertAlmostEqual(len(self.te) / len(self.d), 0.3, delta=0.01)

    def test_estrategias_sin_faltantes(self):
        for e in mo.ESTRATEGIAS:
            tr, te = mo.imputar(self.tr, self.te, e)
            self.assertFalse(tr["l2q"].isna().any(), e)
            self.assertFalse(te["l2q"].isna().any(), e)
        tr, _ = mo.imputar(self.tr, self.te, "eliminacion")
        self.assertEqual(len(tr), self.tr["q_sitios"].notna().sum())

    def test_regresion_no_usa_prueba(self):
        a, _ = mo.imputar(self.tr, self.te, "regresion")
        te2 = self.te.copy()
        te2["q_sitios"] = 999.0
        b, _ = mo.imputar(self.tr, te2, "regresion")
        pd.testing.assert_series_equal(a["l2q"], b["l2q"])

    def test_estrategia_invalida(self):
        with self.assertRaises(ValueError):
            mo.imputar(self.tr, self.te, "media")

    def test_error_imputacion(self):
        r = mo.error_imputacion([1.0, 2.0], [2, 4])
        self.assertAlmostEqual(r["sesgo"], 0.0)
        self.assertAlmostEqual(r["mae"], 0.0)


class Seleccion(unittest.TestCase):
    def test_stepwise_encuentra_las_variables_reales(self):
        d = mo.preparar(datos_sinteticos(n=2000, semilla=8).dropna())
        d["l2q"] = np.log2(d["q_sitios"])
        terminos, hist = mo.stepwise_aic(d, ["C(franja)", "C(region_principal)", "C(tipo_falla)", "l2q"])
        self.assertIn("l2q", terminos)
        self.assertIn("C(franja)", terminos)
        aics = [h[2] for h in hist]
        self.assertEqual(aics, sorted(aics, reverse=True))

    def test_metricas_y_confusion(self):
        m = mo.metricas([0, 0, 1, 1], [0.1, 0.6, 0.4, 0.9])
        self.assertEqual(m["confusion"], [[1, 1], [1, 1]])
        self.assertAlmostEqual(m["recall"], 0.5)
        self.assertAlmostEqual(m["auc"], 0.75)

    def test_gvif_de_una_columna_es_vif(self):
        d = mo.preparar(datos_sinteticos().dropna())
        d["l2q"] = np.log2(d["q_sitios"])
        X = mo.diseno("C(franja) + l2q + multirregion", d)
        g = mo.gvif(X, mo.terminos_de(X))
        v = mo.vif_columnas(X)
        self.assertAlmostEqual(g.loc["l2q", "gvif"], v["l2q"], places=6)
        self.assertEqual(g.loc["C(franja)", "gl"], 3)


class Bootstrap(unittest.TestCase):
    def test_ee_bootstrap_cerca_de_wald(self):
        d = mo.preparar(datos_sinteticos(n=1500, semilla=5).dropna())
        d["l2q"] = np.log2(d["q_sitios"])
        fit = mo.ajustar_formula("C(franja) + l2q", d)
        X = mo.diseno(None, d, fit["design_info"])
        boots, fallas = mo.bootstrap_logit(d["prolongada"], X, B=800, semilla=1)
        self.assertEqual(fallas, 0)
        t = mo.resumen_bootstrap(fit, boots)
        np.testing.assert_allclose(t["ee_boot"], t["ee_wald"], rtol=0.15)
        self.assertFalse(t.loc["l2q", "incluye_cero"])

    def test_bootstrap_por_grupos_y_bca(self):
        d = mo.preparar(datos_sinteticos(n=900, semilla=6).dropna())
        d["l2q"] = np.log2(d["q_sitios"])
        fit = mo.ajustar_formula("l2q", d)
        X = mo.diseno(None, d, fit["design_info"])
        boots, _ = mo.bootstrap_logit(d["prolongada"], X, B=300, semilla=2, grupos=d["dia"])
        jack = mo.jackknife_logit(d["prolongada"], X)
        t = mo.resumen_bootstrap(fit, boots, jack)
        self.assertTrue((t["bca_li"] < t["coef"]).all() and (t["coef"] < t["bca_ls"]).all())


if __name__ == "__main__":
    unittest.main()
