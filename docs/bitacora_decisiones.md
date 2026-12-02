# Bitácora de decisiones

Cada decisión registra qué se eligió, por qué, qué alternativa se descartó y dónde quedó. Los commits se verifican con `git show <commit>`.

| # | Fecha | Decisión | Por qué | Alternativa descartada | Dónde |
|---|---|---|---|---|---|
| 1 | 01-12 | Usar las incidencias del NOC en vez de un dataset de la lista | Es el área profesional del autor, y el docente revisó la base y la aprobó con una guía de uso | Dataset 10, E-Commerce Shipping: se avanzó una versión, pero quedó como respaldo fuera del repositorio | README |
| 2 | 01-12 | Población: las 2.384 incidencias que afectan el uptime (P1, P2, P3 y P3E, sin canceladas) | El resto no tiene pérdida de servicio y mezcla 5.005 pendientes automáticos y un sitio repetido 1.404 veces | Usar las 21.542 incidencias | S1 §2.1 |
| 3 | 01-12 | Objetivo: falla prolongada, más de 8 horas; las abiertas cuentan como prolongadas | El umbral queda cerca de la mediana (7,1 h) y deja dos clases parejas (49,5 %); las abiertas llevaban más de diez días | Umbral de 24 horas, que coincide con la marca P3E y deja pocas positivas | S1 §2.1 |
| 4 | 01-12 | Tratar P3E como P3 y excluir `es_extendida`, cierres, duraciones, estado y tiempo de respuesta | P3E se asigna cuando la P3 pasa las 24 h (el 94,9 % de ellas son prolongadas): usarla filtraría el objetivo | Mantener la criticidad original | S1 §2.1 |
| 5 | 01-12 | Usar el tipo de falla y no el proveedor como variable general | El proveedor falta en el 33 % de los casos y en el 97 % de las fallas de transmisión de proveedor | Imputar el proveedor | S1 §2.3 |
| 6 | 01-12 | Faltantes MCAR en `q_sitios` (12 %, semilla 42), guardando los originales | Regla del curso para la Sumativa 3, aplicada a la variable que indicó el docente | Borrar valores de la duración, que define el objetivo | S1 §2.4 |
| 7 | 01-12 | Resumir la duración en logaritmo, con mediana y media geométrica | La duración es muy asimétrica (asimetría 4,8; máximo 916 h) y en logaritmo queda casi simétrica | Media aritmética (33 h), arrastrada por pocas fallas | S1 §3.1 y §4 |
| 8 | 01-12 | Correlaciones de Spearman | La duración es asimétrica y el número de sitios es discreto | Pearson | S1 §3.3 |
| 9 | 01-12 | α = 0,05, con el valor p exacto | Análisis exploratorio, donde ningún error es irreversible | α = 0,01 | S1 §5 |
| 10 | 01-12 | Repetir cada prueba sin los días 6 y 20 | Esos días tienen más del doble de incidencias (eventos masivos de energía) y rompen la independencia | Ignorar la dependencia | S1 §5 |
| 11 | 01-12 | Welch en log(duración) con Mann-Whitney de control para Tx Proveedor contra Energía | El logaritmo no es del todo normal y los grupos son muy desiguales (143 contra 1.854) | t de Student con varianzas iguales | S1 §5.3 |
