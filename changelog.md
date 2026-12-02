# Registro de cambios

Cada entrada indica la fecha, qué cambió y su justificación. El commit de cada cambio se ve con `git log`, y las decisiones están en `docs/bitacora_decisiones.md`.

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
