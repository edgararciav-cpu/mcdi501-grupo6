"""Remuestreo y simulación para validar los resultados de la Sumativa 1.

- bootstrap no paramétrico con intervalos percentil y BCa (scipy.stats.bootstrap);
- bootstrap por bloques (se remuestrean días completos), porque las incidencias de un mismo día no son independientes;
- test de permutación (scipy.stats.permutation_test) y corrección de Holm;
- jackknife con valores de influencia;
- Monte Carlo de la carga diaria con una binomial negativa y un estudio de cobertura del intervalo t.

Cada función valida su entrada (ValueError con datos insuficientes) y usa una semilla fija. Las pruebas de
`tests/test_remuestreo.py` las comparan con resultados conocidos.
"""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

B_DEFECTO = 10_000


# Estadísticos vectorizados: reciben un arreglo con las remuestras en las filas y calculan sobre el último eje.
def media(x, axis=-1):
    return np.mean(x, axis=axis)


def mediana(x, axis=-1):
    return np.median(x, axis=axis)


def media_geometrica(log_x, axis=-1):
    """Recibe el logaritmo de la variable y devuelve exp(media), la media geométrica en la escala original."""
    return np.exp(np.mean(log_x, axis=axis))


def rho_spearman(x, y, axis=-1):
    """Correlación de Spearman vectorizada: Pearson de los rangos (con empates promediados)."""
    rx = stats.rankdata(x, axis=axis)
    ry = stats.rankdata(y, axis=axis)
    rx = rx - rx.mean(axis=axis, keepdims=True)
    ry = ry - ry.mean(axis=axis, keepdims=True)
    return (rx * ry).sum(axis=axis) / np.sqrt((rx ** 2).sum(axis=axis) * (ry ** 2).sum(axis=axis))


def _arreglo(x, minimo=3):
    x = pd.Series(x, dtype=float).dropna().to_numpy()
    if len(x) < minimo:
        raise ValueError(f"Se necesitan al menos {minimo} valores no nulos")
    return x


def ic_bootstrap(datos, estadistico, B=B_DEFECTO, nivel=0.95, semilla=42, pareado=False):
    """Bootstrap no paramétrico con intervalos percentil y BCa sobre las mismas B remuestras.

    `datos` es un arreglo o, si `pareado` es True, una tupla (x, y) que se remuestrea por pares. Devuelve un diccionario
    con la estimación, el error estándar bootstrap, el sesgo y los dos intervalos, y aparte la distribución bootstrap.
    """
    if pareado:
        x, y = (np.asarray(v, dtype=float) for v in datos)
        completos = ~(np.isnan(x) | np.isnan(y))
        x, y = x[completos], y[completos]
        if len(x) < 3:
            raise ValueError("Se necesitan al menos 3 pares completos")
        muestra = (x, y)
    else:
        muestra = (_arreglo(datos),)
    rng = np.random.default_rng(semilla)
    r = stats.bootstrap(muestra, estadistico, n_resamples=B, confidence_level=nivel, method="BCa",
                        paired=pareado, vectorized=True, batch=500, random_state=rng)
    dist = np.asarray(r.bootstrap_distribution)
    est = float(estadistico(*muestra))
    alfa = 1 - nivel
    return {"n": int(len(muestra[0])), "B": int(B), "estimacion": est, "ee_bootstrap": float(dist.std(ddof=1)),
            "sesgo": float(dist.mean() - est),
            "perc_li": float(np.quantile(dist, alfa / 2)), "perc_ls": float(np.quantile(dist, 1 - alfa / 2)),
            "bca_li": float(r.confidence_interval.low), "bca_ls": float(r.confidence_interval.high)}, dist


def bootstrap_por_bloques(valores, bloques, estadistico, B=B_DEFECTO, nivel=0.95, semilla=42):
    """Bootstrap por bloques: remuestrea bloques completos (por ejemplo, días) con reemplazo.

    Respeta la dependencia dentro de cada bloque. Devuelve el intervalo percentil y el error estándar.
    """
    datos = pd.DataFrame({"v": valores, "b": bloques}).dropna()
    grupos = [g.to_numpy() for _, g in datos.groupby("b")["v"]]
    k = len(grupos)
    if k < 5:
        raise ValueError("Se necesitan al menos 5 bloques")
    rng = np.random.default_rng(semilla)
    dist = np.empty(B)
    for i in range(B):
        elegidos = rng.integers(0, k, size=k)
        dist[i] = estadistico(np.concatenate([grupos[j] for j in elegidos]))
    est = float(estadistico(datos["v"].to_numpy()))
    alfa = 1 - nivel
    return {"bloques": int(k), "B": int(B), "estimacion": est, "ee_bootstrap": float(dist.std(ddof=1)),
            "perc_li": float(np.quantile(dist, alfa / 2)), "perc_ls": float(np.quantile(dist, 1 - alfa / 2))}, dist


def t_welch(a, b, axis=-1):
    """Estadístico t de Welch vectorizado (sin valor p), para usarlo dentro del test de permutación."""
    na, nb = a.shape[axis], b.shape[axis]
    ee = np.sqrt(np.var(a, axis=axis, ddof=1) / na + np.var(b, axis=axis, ddof=1) / nb)
    return (np.mean(a, axis=axis) - np.mean(b, axis=axis)) / ee


def diferencia_medias(a, b, axis=-1):
    return np.mean(a, axis=axis) - np.mean(b, axis=axis)


def permutacion(a, b, estadistico=t_welch, B=B_DEFECTO, semilla=42):
    """Test de permutación bilateral para dos grupos independientes.

    Reparte al azar las etiquetas de grupo B veces y cuenta cuántas veces el estadístico permutado es al menos tan
    extremo como el observado. Devuelve el resultado y la distribución de permutación.
    """
    a, b = _arreglo(a, 2), _arreglo(b, 2)
    rng = np.random.default_rng(semilla)
    r = stats.permutation_test((a, b), estadistico, permutation_type="independent", n_resamples=B,
                               alternative="two-sided", vectorized=True, batch=500, random_state=rng)
    dist = np.asarray(r.null_distribution)
    return {"n_a": int(len(a)), "n_b": int(len(b)), "B": int(B), "observado": float(r.statistic),
            "p_permutacion": float(r.pvalue)}, dist


def holm(pvalores, alfa=0.05):
    """Corrección de Holm para varias pruebas. Recibe {nombre: p} y devuelve {nombre: (p ajustado, rechaza)}."""
    if not pvalores:
        raise ValueError("Se necesita al menos un valor p")
    nombres = list(pvalores)
    rechaza, ajustados, _, _ = multipletests([pvalores[k] for k in nombres], alpha=alfa, method="holm")
    return {k: {"p": float(pvalores[k]), "p_holm": float(p), "rechaza": bool(r)}
            for k, p, r in zip(nombres, ajustados, rechaza)}


def jackknife(datos, estadistico):
    """Jackknife: recalcula el estadístico dejando fuera una observación a la vez.

    Devuelve el error estándar y el sesgo jackknife, y la influencia de cada observación (cuánto cambia la estimación
    al sacarla), para identificar observaciones influyentes.
    """
    x = np.asarray(datos, dtype=float)
    n = len(x)
    if n < 3:
        raise ValueError("Se necesitan al menos 3 observaciones")
    est = float(estadistico(x))
    loo = np.array([estadistico(np.delete(x, i)) for i in range(n)])
    ee = np.sqrt((n - 1) / n * ((loo - loo.mean()) ** 2).sum())
    return {"n": int(n), "estimacion": est, "ee_jackknife": float(ee), "sesgo": float((n - 1) * (loo.mean() - est))}, loo - est


def parametros_binomial_negativa(media_, varianza):
    """Parámetros (r, p) de numpy para una binomial negativa con la media y la varianza dadas.

    Exige sobredispersión (varianza > media); con varianza igual a la media corresponde una Poisson.
    """
    if media_ <= 0 or varianza <= media_:
        raise ValueError("La binomial negativa necesita media > 0 y varianza > media")
    r = media_ ** 2 / (varianza - media_)
    return float(r), float(r / (r + media_))


def simular_meses(media_dia, varianza_dia, p_prolongada, dias=31, iteraciones=B_DEFECTO, semilla=42,
                  distribucion="binomial_negativa"):
    """Simula meses de operación del NOC.

    Cada día llega un número de incidencias (binomial negativa con la media y la varianza diarias, o Poisson), y
    cada incidencia se prolonga con probabilidad `p_prolongada`. Devuelve dos matrices (iteraciones × días): incidencias
    y fallas prolongadas por día.
    """
    if not 0 < p_prolongada < 1:
        raise ValueError("p_prolongada debe estar entre 0 y 1")
    rng = np.random.default_rng(semilla)
    if distribucion == "binomial_negativa":
        r, p = parametros_binomial_negativa(media_dia, varianza_dia)
        inc = rng.negative_binomial(r, p, size=(iteraciones, dias))
    elif distribucion == "poisson":
        inc = rng.poisson(media_dia, size=(iteraciones, dias))
    else:
        raise ValueError("distribucion debe ser 'binomial_negativa' o 'poisson'")
    prol = rng.binomial(inc, p_prolongada)
    return inc, prol


def cobertura_ic_t(media_dia, varianza_dia, n=31, iteraciones=B_DEFECTO, nivel=0.95, semilla=42):
    """Estudio de cobertura: genera muestras de n días desde una binomial negativa con media conocida, calcula el
    intervalo t de cada una y cuenta en qué proporción contiene la media verdadera."""
    r, p = parametros_binomial_negativa(media_dia, varianza_dia)
    rng = np.random.default_rng(semilla)
    x = rng.negative_binomial(r, p, size=(iteraciones, n))
    m, s = x.mean(axis=1), x.std(axis=1, ddof=1)
    t = stats.t.ppf(0.5 + nivel / 2, n - 1)
    li, ls = m - t * s / np.sqrt(n), m + t * s / np.sqrt(n)
    cubre = (li <= media_dia) & (media_dia <= ls)
    return {"n": int(n), "iteraciones": int(iteraciones), "cobertura": float(cubre.mean()),
            "ee_cobertura": float(np.sqrt(cubre.mean() * (1 - cubre.mean()) / iteraciones)),
            "falla_por_abajo": float((ls < media_dia).mean()), "falla_por_arriba": float((li > media_dia).mean())}
