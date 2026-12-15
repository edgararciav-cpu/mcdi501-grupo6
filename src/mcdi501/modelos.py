"""Imputación de q_sitios, regresión logística, selección por AIC y bootstrap del modelo (Sumativa 3).

Decisiones que vienen de la retroalimentación del docente en la S2:
- partición 70/30 estratificada por falla prolongada y sin ponderar clases (el 49,5 % se prolonga);
- tres modelos: completo (franja, región, tipo de falla y sitios en logaritmo), stepwise por AIC y reducido;
- VIF con las variables indicadoras; tres estrategias de imputación comparadas contra los valores originales;
- bootstrap de los coeficientes en vez de errores agrupados, y remuestreo de días completos como análisis adicional.

La regresión logística se ajusta con Newton-Raphson en numpy para que 10.000 réplicas bootstrap tarden segundos;
las pruebas comparan sus coeficientes y errores estándar con statsmodels.
"""
import numpy as np
import pandas as pd
from patsy import dmatrix
from scipy import stats
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

# Regiones agrupadas en zonas para el modelo reducido (16 categorías dejan celdas chicas y coeficientes inestables)
ZONAS = {"XV": "Norte", "I": "Norte", "II": "Norte", "III": "Norte", "IV": "Norte",
         "V": "Centro", "VI": "Centro", "VII": "Centro", "RM": "RM",
         "VIII": "Sur", "XVI": "Sur", "IX": "Sur", "XIV": "Sur", "X": "Sur", "XI": "Sur", "XII": "Sur"}
# Categorías de referencia: la más frecuente (RM, Energía) o la de la comparación de la S1 (mañana 07-12)
FRANJA = "C(franja, Treatment(\"07-12\"))"
REGION = "C(region_principal, Treatment(\"RM\"))"
TIPO = "C(tipo_falla, Treatment(\"Energía\"))"
ZONA = "C(zona, Treatment(\"RM\"))"
DIA_SEMANA = "C(dia_semana)"
FORMULA_COMPLETO = f"{FRANJA} + {REGION} + {TIPO} + l2q"
FORMULA_REDUCIDO = f"{FRANJA} + {ZONA} + l2q"
CANDIDATOS_STEPWISE = [FRANJA, REGION, TIPO, "l2q", DIA_SEMANA, "multirregion"]
ESTRATEGIAS = ("eliminacion", "mediana", "regresion")
# Predictores del modelo de imputación: no usa la variable objetivo para no filtrarla al conjunto de prueba
FORMULA_IMPUTACION = "C(franja) + C(region_principal) + C(tipo_falla) + multirregion + C(dia_semana)"


def preparar(datos):
    """Quita las filas sin región principal y agrega la zona. Lanza KeyError si falta alguna columna."""
    necesarias = {"region_principal", "franja", "tipo_falla", "q_sitios", "prolongada", "dia", "dia_semana",
                  "multirregion"}
    faltan = necesarias - set(datos.columns)
    if faltan:
        raise KeyError(f"Faltan columnas: {sorted(faltan)}")
    d = datos.dropna(subset=["region_principal"]).copy()
    desconocidas = set(d["region_principal"]) - set(ZONAS)
    if desconocidas:
        raise ValueError(f"Regiones sin zona: {sorted(desconocidas)}")
    d["zona"] = d["region_principal"].map(ZONAS)
    return d


def dividir(datos, prop_prueba=0.3, semilla=42):
    """Partición estratificada por la variable objetivo."""
    return train_test_split(datos, test_size=prop_prueba, stratify=datos["prolongada"], random_state=semilla)


def imputar(entrenamiento, prueba, estrategia):
    """Completa q_sitios y agrega l2q = log2(q_sitios). Los parámetros salen solo del entrenamiento.

    - eliminacion: descarta las filas con q_sitios faltante en ambos conjuntos;
    - mediana: reemplaza por la mediana del entrenamiento;
    - regresion: predice log2(q_sitios) con una regresión lineal ajustada en el entrenamiento observado.
    Lanza ValueError si la estrategia no existe.
    """
    if estrategia not in ESTRATEGIAS:
        raise ValueError(f"Estrategia desconocida: {estrategia}")
    tr, te = entrenamiento.copy(), prueba.copy()
    for d in (tr, te):
        d["imputado"] = d["q_sitios"].isna().astype(int)
    if estrategia == "eliminacion":
        tr, te = tr[tr["imputado"] == 0].copy(), te[te["imputado"] == 0].copy()
        for d in (tr, te):
            d["l2q"] = np.log2(d["q_sitios"])
    elif estrategia == "mediana":
        med = np.log2(tr["q_sitios"].median())
        for d in (tr, te):
            d["l2q"] = np.log2(d["q_sitios"]).fillna(med)
    else:
        modelo = ajustar_imputacion(tr)
        for d in (tr, te):
            d["l2q"] = np.log2(d["q_sitios"])
            faltan = d["l2q"].isna()
            if faltan.any():
                d.loc[faltan, "l2q"] = predecir_imputacion(modelo, d.loc[faltan])
    return tr, te


def ajustar_imputacion(entrenamiento):
    """Regresión lineal de log2(q_sitios) en el entrenamiento observado. Devuelve un dict con el modelo."""
    obs = entrenamiento[entrenamiento["q_sitios"].notna()]
    X = dmatrix(FORMULA_IMPUTACION, obs, return_type="dataframe")
    y = np.log2(obs["q_sitios"].to_numpy())
    beta, *_ = np.linalg.lstsq(X.to_numpy(), y, rcond=None)
    ajuste = X.to_numpy() @ beta
    r2 = 1 - np.sum((y - ajuste) ** 2) / np.sum((y - y.mean()) ** 2)
    return {"beta": beta, "design_info": X.design_info, "r2": float(r2), "n": len(obs)}


def predecir_imputacion(modelo, datos):
    X = dmatrix(modelo["design_info"], datos, return_type="dataframe")
    # el log2 de un sitio es 0: ninguna incidencia afecta menos de un sitio
    return np.clip(X.to_numpy() @ modelo["beta"], 0, None)


def error_imputacion(imputado_l2q, original_q):
    """Compara valores imputados (log2) con los originales guardados en la S1."""
    orig = np.log2(np.asarray(original_q, float))
    imp = np.asarray(imputado_l2q, float)
    err = imp - orig
    return {"n": len(err), "sesgo": float(err.mean()), "mae": float(np.abs(err).mean()),
            "rmse": float(np.sqrt((err ** 2).mean())), "de_original": float(orig.std(ddof=1)),
            "de_imputado": float(imp.std(ddof=1)) if len(imp) > 1 else float("nan")}


# --------------------------------------------------------------------------------------------- regresión logística
def diseno(formula, datos, design_info=None):
    """Matriz de diseño con patsy; con design_info reproduce las mismas columnas (para el conjunto de prueba)."""
    X = dmatrix(design_info if design_info is not None else formula, datos, return_type="dataframe")
    return X


def ajustar_logit(y, X, max_iter=50, tol=1e-10):
    """Regresión logística por Newton-Raphson. Devuelve dict con beta, ee, logverosimilitud, aic y convergencia.

    Lanza ValueError si y no es binaria o si las dimensiones no calzan.
    """
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    if X.shape[0] != len(y):
        raise ValueError("X e y tienen distinto número de filas")
    if not set(np.unique(y)) <= {0.0, 1.0}:
        raise ValueError("y debe ser 0/1")
    beta = np.zeros(X.shape[1])
    convergio = False
    for _ in range(max_iter):
        eta = np.clip(X @ beta, -30, 30)
        p = 1 / (1 + np.exp(-eta))
        w = p * (1 - p)
        H = X.T @ (X * w[:, None])
        try:
            paso = np.linalg.solve(H, X.T @ (y - p))
        except np.linalg.LinAlgError:
            break
        beta = beta + paso
        if np.max(np.abs(paso)) < tol:
            convergio = True
            break
    eta = np.clip(X @ beta, -30, 30)
    p = 1 / (1 + np.exp(-eta))
    H = X.T @ (X * (p * (1 - p))[:, None])
    try:
        ee = np.sqrt(np.diag(np.linalg.inv(H)))
    except np.linalg.LinAlgError:
        ee = np.full(len(beta), np.nan)
    ll = float(np.sum(y * np.log(np.clip(p, 1e-15, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-15, 1))))
    return {"beta": beta, "ee": ee, "ll": ll, "aic": 2 * len(beta) - 2 * ll,
            "bic": np.log(len(y)) * len(beta) - 2 * ll, "convergio": convergio}


def predecir_logit(beta, X):
    return 1 / (1 + np.exp(-np.clip(np.asarray(X, float) @ beta, -30, 30)))


def ajustar_formula(formula, entrenamiento, objetivo="prolongada"):
    """Ajusta 'objetivo ~ formula' y guarda lo necesario para predecir en otros datos."""
    X = diseno(formula, entrenamiento)
    fit = ajustar_logit(entrenamiento[objetivo], X)
    fit.update({"formula": formula, "nombres": list(X.columns), "design_info": X.design_info, "n": len(X)})
    return fit


def predecir_formula(fit, datos):
    return predecir_logit(fit["beta"], diseno(None, datos, fit["design_info"]))


def tabla_coeficientes(fit, nivel=0.95):
    """Coeficientes, error estándar, Wald z, p y odds ratio con su IC de Wald."""
    z = stats.norm.ppf(0.5 + nivel / 2)
    b, ee = fit["beta"], fit["ee"]
    t = pd.DataFrame({"coef": b, "ee": ee, "z": b / ee, "p": 2 * stats.norm.sf(np.abs(b / ee)),
                      "or": np.exp(b), "or_li": np.exp(b - z * ee), "or_ls": np.exp(b + z * ee)},
                     index=fit["nombres"])
    return t


def stepwise_aic(entrenamiento, candidatos, inicial=(), objetivo="prolongada"):
    """Selección bidireccional por AIC con términos completos (una variable categórica entra o sale entera).

    Devuelve (términos elegidos, historial de pasos). En cada paso prueba agregar o quitar un término y se queda
    con el cambio que más baja el AIC; para cuando ningún cambio lo mejora.
    """
    actuales = list(inicial)

    def aic(terminos):
        f = " + ".join(terminos) if terminos else "1"
        return ajustar_formula(f, entrenamiento, objetivo)["aic"]

    mejor = aic(actuales)
    historial = [("inicio", "+".join(actuales) or "1", mejor)]
    while True:
        opciones = [("+ " + t, actuales + [t]) for t in candidatos if t not in actuales]
        opciones += [("- " + t, [x for x in actuales if x != t]) for t in actuales]
        if not opciones:
            break
        evaluadas = [(aic(ts), mov, ts) for mov, ts in opciones]
        nuevo, mov, ts = min(evaluadas, key=lambda e: e[0])
        if nuevo >= mejor - 1e-9:
            break
        actuales, mejor = ts, nuevo
        historial.append((mov, "+".join(actuales), mejor))
    return actuales, historial


def metricas(y, prob, umbral=0.5):
    """Accuracy, precision, recall, F1 y AUC, más la matriz de confusión [[VN, FP], [FN, VP]]."""
    y = np.asarray(y, int)
    pred = (np.asarray(prob) >= umbral).astype(int)
    vn = int(((pred == 0) & (y == 0)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); vp = int(((pred == 1) & (y == 1)).sum())
    return {"n": len(y), "accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred), "f1": f1_score(y, pred), "auc": roc_auc_score(y, prob),
            "especificidad": vn / (vn + fp) if vn + fp else float("nan"), "confusion": [[vn, fp], [fn, vp]]}


def bootstrap_desempeno(y, probabilidades, B=2000, semilla=42, umbral=0.5, nivel=0.95):
    """IC percentil del AUC y del recall de cada modelo, remuestreando el conjunto de prueba.

    probabilidades es un dict {modelo: probabilidades}; las mismas filas remuestreadas sirven a todos los modelos,
    así las diferencias de AUC frente al primer modelo también tienen su intervalo.
    """
    y = np.asarray(y, int)
    rng = np.random.default_rng(semilla)
    nombres = list(probabilidades)
    auc = {k: [] for k in nombres}
    rec = {k: [] for k in nombres}
    n = len(y)
    for _ in range(B):
        idx = rng.integers(0, n, n)
        if y[idx].min() == y[idx].max():
            continue
        for k in nombres:
            p = np.asarray(probabilidades[k])[idx]
            auc[k].append(roc_auc_score(y[idx], p))
            rec[k].append(recall_score(y[idx], (p >= umbral).astype(int)))
    alfa = (1 - nivel) / 2
    base = np.array(auc[nombres[0]])
    filas = []
    for k in nombres:
        a, r = np.array(auc[k]), np.array(rec[k])
        dif = a - base
        filas.append({"modelo": k, "auc_li": np.quantile(a, alfa), "auc_ls": np.quantile(a, 1 - alfa),
                      "recall_li": np.quantile(r, alfa), "recall_ls": np.quantile(r, 1 - alfa),
                      "dif_auc_li": np.quantile(dif, alfa), "dif_auc_ls": np.quantile(dif, 1 - alfa)})
    return pd.DataFrame(filas).set_index("modelo")


def gvif(X, terminos):
    """VIF generalizado por término (Fox y Monette, 1992) y su versión comparable GVIF^(1/(2·gl)).

    X es la matriz de diseño con intercepto; terminos asocia cada término con sus columnas indicadoras.
    Para un término de una sola columna el GVIF es el VIF clásico.
    """
    Z = X.drop(columns="Intercept")
    R = np.corrcoef(Z.to_numpy(), rowvar=False)
    cols = list(Z.columns)
    det_r = np.linalg.det(R)
    filas = []
    for termino, columnas in terminos.items():
        idx = [cols.index(c) for c in columnas]
        resto = [i for i in range(len(cols)) if i not in idx]
        g = np.linalg.det(R[np.ix_(idx, idx)]) * np.linalg.det(R[np.ix_(resto, resto)]) / det_r
        gl = len(idx)
        filas.append({"termino": termino, "gl": gl, "gvif": g, "gvif_ajustado": g ** (1 / (2 * gl))})
    return pd.DataFrame(filas).set_index("termino")


def vif_columnas(X):
    """VIF clásico de cada columna indicadora (regresión de cada columna contra las demás, con intercepto)."""
    Z = X.to_numpy()
    nombres = list(X.columns)
    salida = {}
    for j, n in enumerate(nombres):
        if n == "Intercept":
            continue
        otras = np.delete(Z, j, axis=1)
        beta, *_ = np.linalg.lstsq(otras, Z[:, j], rcond=None)
        res = Z[:, j] - otras @ beta
        r2 = 1 - res.var() / Z[:, j].var()
        salida[n] = 1 / (1 - r2) if r2 < 1 else np.inf
    return pd.Series(salida, name="vif")


def terminos_de(X):
    """Agrupa las columnas de una matriz de diseño de patsy por término."""
    info = X.design_info
    return {t.name(): [X.columns[i] for i in range(sl.start, sl.stop)]
            for t, sl in info.term_slices.items() if t.name() != "Intercept"}


# ------------------------------------------------------------------------------------------------------- bootstrap
def bootstrap_logit(y, X, B=10000, semilla=42, grupos=None):
    """Remuestrea filas (o grupos completos, por ejemplo días) y reajusta el modelo.

    Devuelve (matriz B x p de coeficientes, número de réplicas que no convergieron). Las réplicas que no convergen
    quedan en NaN y se informan.
    """
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    rng = np.random.default_rng(semilla)
    n, p = X.shape
    salida = np.full((B, p), np.nan)
    fallas = 0
    if grupos is not None:
        grupos = np.asarray(grupos)
        unicos = np.unique(grupos)
        filas_de = {g: np.flatnonzero(grupos == g) for g in unicos}
    for b in range(B):
        if grupos is None:
            idx = rng.integers(0, n, n)
        else:
            elegidos = rng.choice(unicos, len(unicos), replace=True)
            idx = np.concatenate([filas_de[g] for g in elegidos])
        fit = ajustar_logit(y[idx], X[idx], max_iter=25, tol=1e-8)
        if fit["convergio"] and np.all(np.abs(fit["beta"]) < 15):
            salida[b] = fit["beta"]
        else:
            fallas += 1
    return salida, fallas


def jackknife_logit(y, X):
    """Coeficientes dejando fuera una fila a la vez (para la aceleración del BCa)."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    n = len(y)
    salida = np.empty((n, X.shape[1]))
    for i in range(n):
        m = np.ones(n, bool)
        m[i] = False
        salida[i] = ajustar_logit(y[m], X[m], max_iter=25, tol=1e-8)["beta"]
    return salida


def ic_bca(estimacion, boots, jack, nivel=0.95):
    """Intervalo BCa (Efron y Tibshirani, 1993) para cada coeficiente."""
    alfa = (1 - nivel) / 2
    li, ls = [], []
    for j in range(boots.shape[1]):
        bj = boots[:, j][~np.isnan(boots[:, j])]
        prop = np.mean(bj < estimacion[j])
        z0 = stats.norm.ppf(np.clip(prop, 1e-6, 1 - 1e-6))
        d = jack[:, j].mean() - jack[:, j]
        a = np.sum(d ** 3) / (6 * np.sum(d ** 2) ** 1.5) if np.sum(d ** 2) > 0 else 0.0
        q = []
        for z in (stats.norm.ppf(alfa), stats.norm.ppf(1 - alfa)):
            q.append(stats.norm.cdf(z0 + (z0 + z) / (1 - a * (z0 + z))))
        li.append(np.quantile(bj, q[0]))
        ls.append(np.quantile(bj, q[1]))
    return np.array(li), np.array(ls)


def resumen_bootstrap(fit, boots, jack=None, nivel=0.95, umbral_ancho=1.25):
    """Compara los IC de Wald con los bootstrap y marca los coeficientes inestables.

    Criterio fijado antes de mirar los resultados: un coeficiente es inestable si su IC percentil incluye el cero o
    si el IC bootstrap es más de 25 % más ancho que el de Wald (el error estándar clásico lo subestima).
    """
    alfa = (1 - nivel) / 2
    z = stats.norm.ppf(1 - alfa)
    b, ee = fit["beta"], fit["ee"]
    perc_li = np.nanquantile(boots, alfa, axis=0)
    perc_ls = np.nanquantile(boots, 1 - alfa, axis=0)
    t = pd.DataFrame({"coef": b, "ee_wald": ee, "ee_boot": np.nanstd(boots, axis=0, ddof=1),
                      "wald_li": b - z * ee, "wald_ls": b + z * ee, "perc_li": perc_li, "perc_ls": perc_ls,
                      "mismo_signo": np.nanmean(np.sign(boots) == np.sign(b), axis=0)}, index=fit["nombres"])
    if jack is not None:
        t["bca_li"], t["bca_ls"] = ic_bca(b, boots, jack, nivel)
    t["razon_ancho"] = (t["perc_ls"] - t["perc_li"]) / (t["wald_ls"] - t["wald_li"])
    t["or"] = np.exp(b)
    t["or_perc_li"], t["or_perc_ls"] = np.exp(perc_li), np.exp(perc_ls)
    t["incluye_cero"] = (t["perc_li"] <= 0) & (t["perc_ls"] >= 0)
    t["inestable"] = t["incluye_cero"] | (t["razon_ancho"] > umbral_ancho)
    return t
