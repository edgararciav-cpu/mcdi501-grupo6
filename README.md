# Fallas prolongadas en la red de un operador móvil

Proyecto del curso **MCDI501 · Estadística Computacional para la Toma de Decisiones** · Magíster en Ciencia de Datos e Inteligencia Artificial, Universidad Andrés Bello.

- **Integrante:** Edgar Arcia Velásquez · Grupo 6 (trabajo individual autorizado por el docente)
- **Docente:** Dr. Jean Paul Maidana González

## Problema

En el NOC de un operador móvil, cada incidencia con pérdida de servicio baja el uptime de la red. Algunas se resuelven en minutos y otras dejan sitios fuera de servicio por días. El proyecto busca qué características de una incidencia, conocidas al abrir el ticket, se asocian con que la falla se prolongue más de 8 horas, para priorizar cuadrillas, escalamientos y respaldo de energía.

## Datos, población y objetivo

- **Fuente:** incidencias de octubre de 2026 del sistema de tickets del NOC, anonimizadas: sitios, servicios y personas reemplazados por códigos, texto libre omitido. La entrada es la tabla limpia del proyecto de MCDI500, en `data/raw/incidencias_limpio_mcdi500.csv` (SHA-256 `4ad2487500af5cc9…`; origen en https://github.com/edgararciav-cpu/mcdi500-grupo6). El docente revisó y aprobó el dataset el 01-12-2026, y WOM autoriza su uso académico y su publicación en este repositorio público.
- **Población:** las 2.384 incidencias que afectan el uptime (criticidad P1, P2, P3 y P3E, sin canceladas).
- **Objetivo:** `prolongada` = 1 si la falla duró más de 8 horas. Las 80 abiertas cuentan como prolongadas. Son 1.180 positivos (49,5 %).
- **Variables excluidas** porque delatan o definen el objetivo: la criticidad P3E (se trata como P3), `es_extendida`, las fechas de cierre, las duraciones, el estado y el tiempo de respuesta.
- **Faltantes artificiales (regla del curso):** el 12 % de `q_sitios` se borra al azar (MCAR, semilla 42). Los valores originales quedan en `data/processed/q_sitios_originales.csv` para medir la imputación en la Sumativa 3.

## Estructura

```
data/raw/            tabla de entrada (no se modifica)
data/processed/      población con faltantes MCAR y valores originales
src/mcdi501/         poblacion.py (carga, población y objetivo), inferencia.py (intervalos y pruebas),
                     remuestreo.py (bootstrap, permutación, jackknife y Monte Carlo),
                     modelos.py (imputación, regresión logística, stepwise por AIC y bootstrap del modelo),
                     resultados.py (JSON y comparación con tolerancia)
tests/               68 pruebas de casos normales, límite y de excepción (unittest)
S1/                  Sumativa 1: análisis exploratorio e inferencial
S2/                  Sumativa 2: validación con simulación y remuestreo
S3/                  Sumativa 3: imputación, regresión logística y bootstrap del modelo
docs/                resultados en JSON, figuras y bitácora de decisiones
.github/workflows/   ejecuta las pruebas en Windows y Linux en cada push
changelog.md         cambios por sumativa, con fecha y justificación
```

Los notebooks importan `src/mcdi501`, así que la población, el objetivo y los estimadores son los mismos en la S1, la S2 y la S3.

## Cómo ejecutar (Windows, PowerShell)

```
git clone https://github.com/edgararciav-cpu/mcdi501-grupo6.git
cd mcdi501-grupo6
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name mcdi501 --display-name "Python (mcdi501)"
.\.venv\Scripts\python.exe -m jupyter lab
```

Abrir `S1/S1_analisis_exploratorio_inferencial.ipynb`, `S2/S2_validacion_remuestreo_simulacion.ipynb` o `S3/S3_cierre_modelamiento.ipynb`, elegir el kernel **Python (mcdi501)** y ejecutar *Kernel → Restart Kernel and Run All Cells*. En macOS o Linux se usa `.venv/bin/python`.

Las pruebas se ejecutan desde la raíz con:

```
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**Requisito:** Python 3.14. Las versiones fijas de `requirements.txt` (por ejemplo pandas 3.1 y numpy 2.5) no instalan en versiones anteriores.

## Resultados de la Sumativa 1

| Pregunta | Resultado |
|---|---|
| ¿Qué parte de las fallas se prolonga? | 49,5 % (IC 95 %: 47,5 % a 51,5 %) |
| ¿Cuánto dura una falla típica? | Mediana de 7,1 h (IC 95 %: 6,5 a 7,9 h); media geométrica de 8,0 h (7,4 a 8,6 h) |
| ¿Cuántas incidencias recibe el NOC por día? | 76,9 en promedio (IC 95 %: 66,8 a 87,1); 71,1 sin los días 6 y 20 |
| ¿Influye la franja horaria? | Sí: 64,8 % de prolongadas entre las 19 y las 23 h contra 39,0 % entre las 7 y las 12 h (χ², p < 0,001, V = 0,20); riesgo 1,66 veces mayor de noche (Z de dos proporciones, p < 0,001) |
| ¿Influye la región? | Sí: de 25 % (XI) a 77 % (XV) (χ², p < 0,001, V = 0,24) |
| ¿Difiere la duración de las fallas de proveedor de transmisión y de energía? | No se rechaza H0 (Welch p = 0,11; Mann-Whitney p = 0,052; d = 0,13), pero la potencia es solo del 32 %: falta evidencia, no se prueba igualdad |

Las conclusiones se sostienen al repetir las pruebas sin los días 6 y 20, que concentran eventos masivos de energía. El detalle está en `docs/resultados_s1.json`.

## Resultados de la Sumativa 2 (validación)

| Qué se validó | Resultado |
|---|---|
| Intervalos de la S1 con bootstrap (10.000 remuestras, percentil y BCa) | Se sostienen. Proporción, media geométrica y mediana: el BCa casi calza con el clásico. Media de sitios y de incidencias por día: el BCa se corre hacia arriba (incidencias por día: 69,4 a 89,6) |
| Dependencia dentro de un mismo día (bootstrap por día) | La varianza real es hasta 1,6 veces la que supone la independencia; las conclusiones no cambian |
| Prueba de proveedor con permutación | p = 0,117 (Welch: 0,110). No hay evidencia de diferencia |
| Noche contra mañana con permutación y Holm | p = 0,0002 (mínimo posible); las tres pruebas significativas de la S1 lo siguen siendo tras Holm |
| Estabilidad de correlaciones | Estables: duración y sitios (−0,18), sitios y prolongada (−0,14), incidencias y prolongadas por día (0,83). Inestable: duración y hora de inicio |
| Monte Carlo de la operación mensual (binomial negativa, 10.000 meses) | 1.180 prolongadas al mes (95 %: 1.034 a 1.342); 33 % de probabilidad de al menos un día crítico. En los días de evento masivo las fallas se prolongan más (59 % contra 48 %) |
| Cobertura del intervalo t con datos sintéticos | 95,1 %: el procedimiento cumple su nivel |
| Robustez | Ninguna conclusión depende de un solo día ni del umbral de 8 horas; la media de sitios es sensible a outliers |

Los resultados validados, que son la entrada de la Sumativa 3, están en `docs/resultados_validados_s2.json`; el detalle, en `docs/resultados_s2.json`.

## Resultados de la Sumativa 3 (modelo)

| Qué se hizo | Resultado |
|---|---|
| Imputación de los 285 sitios faltantes (eliminación, mediana y regresión) | La regresión no tiene sesgo y tiene 16 % menos error que la mediana, pero sus predictores explican solo el 12,5 % de la variación. La mediana subestima los sitios 1,4 veces |
| Tres regresiones logísticas (completo, stepwise por AIC y reducido por zonas) | Se elige el completo (franja, región, tipo de falla y log2 de sitios): AUC 0,691 [0,650; 0,730]. El stepwise es equivalente y el reducido pierde AUC de forma significativa |
| Factores de una falla prolongada | Noche OR 2,63 y madrugada 1,90 frente a la mañana; cada duplicación de sitios OR 0,75; norte con más riesgo (XV OR 3,97). El tipo de falla no influye |
| Multicolinealidad | VIF máximo 1,51; VIF generalizado ajustado bajo 1,02 |
| Bootstrap del modelo (10.000 réplicas, percentil y BCa) | 11 de 23 coeficientes estables. Por días completos la región pierde precisión (efecto de diseño hasta 2,2); franja y sitios se mantienen |
| Umbral operativo | Con 0,41 detecta el 81 % de las fallas prolongadas, con 59 % de aciertos por alerta |
| Impacto de la imputación | Casi no cambia el desempeño (AUC 0,702 a 0,704 en las mismas filas); la mediana atenúa el efecto de los sitios |

El detalle está en `docs/resultados_s3.json`.

## Reproducibilidad

- Python 3.14.6 y las versiones fijas de `requirements.txt`.
- Semilla 42.
- La primera celda comprueba el entorno virtual (`sys.prefix != sys.base_prefix`) y registra la huella SHA-256 de la entrada.

## Uso de herramientas de inteligencia artificial

Se utilizó un asistente de inteligencia artificial generativa como apoyo para explicar conceptos y revisar código. Las decisiones, la ejecución de los notebooks, los commits y la revisión final son del autor.
