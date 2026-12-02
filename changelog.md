# Registro de cambios

Cada entrada indica la fecha, qué cambió y su justificación. El commit de cada cambio se ve con `git log`, y las decisiones están en `docs/bitacora_decisiones.md`.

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
