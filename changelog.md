# Registro de cambios

Cada entrada indica la fecha, qué cambió y su justificación. El commit de cada cambio se ve con `git log`, y las decisiones están en `docs/bitacora_decisiones.md`.

## [S3] 2026-12-18 · Diagnóstico del modelo

### Agregado
- Notebook S3: supuestos de la imputación y correlaciones de la S1 (3.3), búsqueda del menor BIC entre 95 combinaciones (4),
  métricas de entrenamiento y prueba (4.5) y diagnóstico con linealidad, distancia de Cook, residuos y calibración (4.6).
- Figura 17 y las cifras nuevas en `docs/resultados_s3.json`. Las cifras anteriores no cambian.

## [S3] 2026-12-16 · Cierre: imputación, regresión logística y bootstrap del modelo

### Agregado
- `src/mcdi501/modelos.py`:
  - partición 70/30 estratificada e imputación de `q_sitios` por eliminación, mediana y regresión, con parámetros
    calculados solo en el entrenamiento;
  - regresión logística por Newton-Raphson, selección stepwise por AIC con términos completos, métricas y VIF
    generalizado;
  - bootstrap de los coeficientes por filas y por días, jackknife e intervalos BCa, y bootstrap del desempeño en la
    prueba.
- 13 pruebas nuevas en `tests/test_modelos.py` (68 en total), contrastadas con statsmodels.
- Notebook `S3/S3_cierre_modelamiento.ipynb`, que comprueba al inicio que parte de los datos de la S1 y de los
  resultados validados de la S2.
- `docs/resultados_s3.json` y las figuras 13 a 16.

### Atendido de la retroalimentación de la S2
- Partición 70/30 estratificada por falla prolongada, sin ponderar clases.
- Tres modelos: completo (franja, región, tipo de falla y sitios en logaritmo), stepwise por AIC y reducido.
- VIF con las variables indicadoras y VIF generalizado por variable.
- Tres estrategias de imputación comparadas contra los valores originales guardados.
- Bootstrap de los coeficientes en vez de errores agrupados, y remuestreo de días completos como análisis adicional.
- Evaluación con recall y AUC, y odds ratios con intervalos de Wald y bootstrap.

## [S2] 2026-12-09 · Validación con remuestreo y simulación

### Agregado
- `src/mcdi501/remuestreo.py`:
  - bootstrap con intervalos percentil y BCa, y bootstrap por bloques (días);
  - test de permutación y corrección de Holm;
  - jackknife con valores de influencia;
  - simulación de la carga diaria con binomial negativa y estudio de cobertura del intervalo t.
- 19 pruebas nuevas en `tests/test_remuestreo.py` (55 en total).
- Notebook `S2/S2_validacion_remuestreo_simulacion.ipynb`, que comprueba al inicio que parte de los mismos datos y cifras de la S1.
- `docs/resultados_validados_s2.json` (entrada de la S3) y `docs/resultados_s2.json` (detalle), y las figuras 6 a 12.

### Atendido de la retroalimentación de la S1
- El 95 % se explica como propiedad del procedimiento y se comprueba con un estudio de cobertura.
- Corrección de Holm para las cuatro pruebas de la S1.
- Bootstrap de la media geométrica y de la mediana, y permutación de la prueba de proveedor.
- Dependencia dentro de un mismo día medida con bootstrap por bloques.
- El informe no incluye código, la portada no dice «grupal» y la referencia de la base apunta a este repositorio.

## [S1] 2026-12-02 · Correcciones tras revisar la entrega contra los requisitos

### Agregado
- `src/mcdi501/`: población y objetivo en una sola definición, intervalos y pruebas reutilizables, y JSON con comparación por tolerancia.
- 36 pruebas en `tests/` (casos normales, límite y de excepción, contrastadas con SciPy y statsmodels) y GitHub Actions que las ejecuta.
- En el notebook:
  - tipos de variable con su escala y una tabla de calidad con la decisión adoptada en cada caso;
  - chequeo de que el faltante MCAR no se asocia con el objetivo;
  - descriptiva con CV, cuartiles y curtosis, más frecuencias y una tabla de contingencia;
  - intervalo de la tercera variable numérica (incidencias por día);
  - prueba Z de dos proporciones;
  - tamaño del efecto, potencia e intervalo de la diferencia en la prueba de Welch.

### Corregido
- La justificación de Welch: se elige por los grupos desiguales; la normalidad de las medias la respalda el TCL.
- La hipótesis de la prueba de duración se declara bilateral, coherente con la pregunta.
- El panel de región de la Figura 2 excluye de verdad las 33 incidencias multirregión.
- El aviso de pandas (`dt.dayofweek`).
- El intervalo de la mediana usa los rangos correctos.
- La d de Cohen usa la varianza combinada ponderada.

### Justificación
- Al revisar la primera versión contra el enunciado de Canvas, la plantilla, el ejemplo resuelto del docente y la presentación de la semana 1 aparecieron requisitos sin cubrir: tres variables numéricas con IC, frecuencias de las categóricas, prueba Z y tamaño del efecto.
- Los módulos y las pruebas aseguran que la S2 y la S3 usen exactamente los mismos estimadores.

## [S1] 2026-12-02 · Análisis exploratorio e inferencial

### Agregado
- Estructura del repositorio, entorno con versiones fijas y la tabla de entrada desde el proyecto de MCDI500.
- Notebook `S1/S1_analisis_exploratorio_inferencial.ipynb`:
  - población y objetivo definidos según la revisión del docente;
  - reporte de calidad;
  - faltantes MCAR en `q_sitios`;
  - estadística descriptiva y bivariada;
  - cuatro intervalos de confianza al 95 %;
  - tres pruebas de hipótesis, repetidas sin los días de eventos masivos.
- `docs/resultados_s1.json`, con las cifras que usa la Sumativa 2, y seis figuras en `docs/figuras/`.
- Bitácora de decisiones y este registro.

### Justificación
- La población y el objetivo se fijaron antes de describir, para que la Sumativa 1 analice la misma población que se modelará en la Formativa 2 y la Sumativa 3.
