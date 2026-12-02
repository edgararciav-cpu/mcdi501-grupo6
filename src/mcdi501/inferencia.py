"""Estimadores e intervalos de confianza y pruebas de hipótesis usados en el proyecto.

Cada función valida su entrada (ValueError con datos vacíos o insuficientes) y devuelve un diccionario simple, para
guardarlo en los JSON de resultados. Las pruebas de `tests/test_inferencia.py` las comparan con scipy y statsmodels.
"""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.power import TTestIndPower
from statsmodels.stats.proportion import proportion_confint


def _limpia(x, minimo=2):
    x = pd.Series(x, dtype=float).dropna()
    if len(x) < minimo:
        raise ValueError(f"Se necesitan al menos {minimo} valores no nulos")
    return x


def ic_media(x, nivel=0.95):
    """Intervalo t de Student para la media (casos disponibles)."""
    x = _limpia(x)
    n, m, s = len(x), x.mean(), x.std(ddof=1)
    t = stats.t.ppf(0.5 + nivel / 2, n - 1)
    ee = s / np.sqrt(n)
    return {"n": int(n), "estimacion": float(m), "de": float(s), "ee": float(ee),
            "li": float(m - t * ee), "ls": float(m + t * ee)}


def ic_mediana(x, nivel=0.95):
    """Intervalo para la mediana basado en estadísticos de orden (aproximación normal a la binomial).

    Toma los valores de rango l = floor(n/2 − z√n/2) y u = ceil(1 + n/2 + z√n/2), en base 1.
    """
    x = np.sort(_limpia(x, minimo=3).to_numpy())
    n = len(x)
    z = stats.norm.ppf(0.5 + nivel / 2)
    l = max(1, int(np.floor(n / 2 - z * np.sqrt(n) / 2)))
    u = min(n, int(np.ceil(1 + n / 2 + z * np.sqrt(n) / 2)))
    return {"n": int(n), "estimacion": float(np.median(x)), "li": float(x[l - 1]), "ls": float(x[u - 1])}


def ic_wilson(exitos, n, nivel=0.95):
    """Intervalo de Wilson para una proporción."""
    if n <= 0 or not 0 <= exitos <= n:
        raise ValueError("Se necesita 0 <= éxitos <= n y n > 0")
    li, ls = proportion_confint(exitos, n, alpha=1 - nivel, method="wilson")
    return {"n": int(n), "exitos": int(exitos), "estimacion": exitos / n, "li": float(li), "ls": float(ls)}


def chi2_independencia(tabla):
    """Chi-cuadrado de independencia con la V de Cramér y la frecuencia esperada mínima."""
    tabla = pd.DataFrame(tabla)
    if tabla.shape[0] < 2 or tabla.shape[1] < 2:
        raise ValueError("La tabla debe tener al menos 2 filas y 2 columnas")
    chi2, p, gl, esperadas = stats.chi2_contingency(tabla, correction=False)
    n = tabla.to_numpy().sum()
    v = np.sqrt(chi2 / (n * (min(tabla.shape) - 1)))
    return {"chi2": float(chi2), "gl": int(gl), "p_valor": float(p), "n": int(n),
            "esperada_minima": float(esperadas.min()), "v_cramer": float(v)}


def interpretar_v(v, tabla_shape):
    """Magnitud de la V de Cramér según Cohen (1988), ajustada por los grados de libertad mínimos."""
    gl_min = min(tabla_shape) - 1
    cortes = {1: (0.10, 0.30, 0.50), 2: (0.07, 0.21, 0.35), 3: (0.06, 0.17, 0.29)}.get(gl_min, (0.05, 0.15, 0.25))
    if v < cortes[0]:
        return "despreciable"
    if v < cortes[1]:
        return "pequeño"
    if v < cortes[2]:
        return "mediano"
    return "grande"


def welch(a, b, nivel=0.95):
    """t de Welch (bilateral) con IC de la diferencia de medias, d de Cohen con DE combinada ponderada y Mann-Whitney."""
    a, b = _limpia(a), _limpia(b)
    na, nb = len(a), len(b)
    va, vb = a.var(ddof=1), b.var(ddof=1)
    res = stats.ttest_ind(a, b, equal_var=False)
    ee = np.sqrt(va / na + vb / nb)
    gl = (va / na + vb / nb) ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    t = stats.t.ppf(0.5 + nivel / 2, gl)
    dif = a.mean() - b.mean()
    sp = np.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    return {"n_a": int(na), "n_b": int(nb), "media_a": float(a.mean()), "media_b": float(b.mean()),
            "diferencia": float(dif), "dif_li": float(dif - t * ee), "dif_ls": float(dif + t * ee),
            "t": float(res.statistic), "gl": float(gl), "p_valor": float(res.pvalue),
            "d_cohen": float(dif / sp), "levene_p": float(stats.levene(a, b).pvalue),
            "mann_whitney_p": float(stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)}


def potencia_dos_muestras(d, n_a, n_b, alfa=0.05):
    """Potencia de una prueba t bilateral para un tamaño de efecto d y el efecto mínimo detectable con 80 %."""
    if n_a < 2 or n_b < 2:
        raise ValueError("Cada grupo necesita al menos 2 observaciones")
    analisis = TTestIndPower()
    razon = n_b / n_a
    potencia = analisis.power(effect_size=abs(d), nobs1=n_a, alpha=alfa, ratio=razon, alternative="two-sided")
    d_min = analisis.solve_power(nobs1=n_a, alpha=alfa, power=0.80, ratio=razon, alternative="two-sided")
    return {"potencia": float(potencia), "d_minimo_80": float(d_min)}


def z_dos_proporciones(x1, n1, x2, n2, nivel=0.95):
    """Prueba Z bilateral para la diferencia de dos proporciones, con IC de la diferencia y riesgo relativo."""
    if min(n1, n2) <= 0 or not (0 <= x1 <= n1 and 0 <= x2 <= n2):
        raise ValueError("Se necesita 0 <= x <= n y n > 0 en ambos grupos")
    p1, p2 = x1 / n1, x2 / n2
    pc = (x1 + x2) / (n1 + n2)
    ee0 = np.sqrt(pc * (1 - pc) * (1 / n1 + 1 / n2))
    if ee0 == 0:
        raise ValueError("Las dos proporciones son 0 o 1: la prueba no está definida")
    z = (p1 - p2) / ee0
    p = 2 * stats.norm.sf(abs(z))
    ee = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    zc = stats.norm.ppf(0.5 + nivel / 2)
    return {"p1": float(p1), "p2": float(p2), "diferencia": float(p1 - p2), "dif_li": float(p1 - p2 - zc * ee),
            "dif_ls": float(p1 - p2 + zc * ee), "z": float(z), "p_valor": float(p),
            "riesgo_relativo": float(p1 / p2) if p2 > 0 else float("inf")}


def spearman(x, y):
    """Correlación de Spearman con su valor p, usando los pares completos."""
    datos = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(datos) < 3:
        raise ValueError("Se necesitan al menos 3 pares completos")
    r = stats.spearmanr(datos["x"], datos["y"])
    return {"n": int(len(datos)), "rho": float(r.statistic), "p_valor": float(r.pvalue)}
