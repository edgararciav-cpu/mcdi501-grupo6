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
| 11 | 01-12 | Welch en log(duración), con Mann-Whitney de control, para Tx Proveedor contra Energía | Los grupos son muy desiguales (143 contra 1.854) y Welch no exige varianzas iguales; la normalidad de las medias la respalda el TCL | t de Student con varianzas iguales | S1 §5.4 |
| 12 | 02-12 | Llevar la población y los estimadores a `src/mcdi501` con pruebas automáticas | La S2 y la S3 reutilizan los mismos cálculos; las pruebas los contrastan con SciPy y statsmodels | Dejar todo dentro del notebook | src/, tests/ |
| 13 | 02-12 | Usar las incidencias por día como tercera variable numérica con IC | Canvas pide al menos tres variables numéricas; describe la carga del NOC y alimenta el Monte Carlo de la S2 | Contar la proporción del objetivo como tercera variable | S1 §4 |
| 14 | 02-12 | Agregar una Z de dos proporciones (19–23 h frente a 07–12 h) | Precisa el efecto de la franja con el riesgo relativo y cubre la prueba Z de la presentación de la semana 1 | Quedarse solo con el χ² | S1 §5.3 |
| 15 | 02-12 | Informar el tamaño del efecto, la potencia y el IC de la diferencia en la prueba de duración | Sin potencia, «no se rechaza» se leería como «no hay diferencia»; la potencia es del 32 % | Informar solo el valor p | S1 §5.4 |
| 16 | 02-12 | Declarar que las pruebas de franja y región siguen la sugerencia del docente | La revisión del dataset ya mostraba esas diferencias; las pruebas de noche y de proveedor vienen de la experiencia del NOC | Presentarlas como hipótesis previas a los datos | S1 §5 |
| 17 | 09-12 | Validar cinco parámetros con bootstrap, informando percentil y BCa sobre las mismas 10.000 remuestras | El docente pidió la media geométrica y la mediana; se suman la proporción, los sitios y las incidencias por día para cubrir todas las variables de la S1 | Validar solo tres parámetros | S2 §2 |
| 18 | 09-12 | Repetir el bootstrap remuestreando días completos | Las incidencias de un mismo día no son independientes (comentario del docente); el efecto de diseño mide cuánto se subestima la varianza | Suponer independencia | S2 §2.1 |
| 19 | 09-12 | Permutar el estadístico t de Welch, no solo la diferencia de medias | Con grupos y varianzas distintos, el t studentizado mantiene la validez del test (Chung y Romano, 2013) | Permutar solo la diferencia de medias | S2 §3 |
| 20 | 09-12 | Corregir por Holm las cuatro pruebas de la S1 | Observación del docente en la S1; controla el error conjunto sin ser tan conservador como Bonferroni | Bonferroni | S2 §3.1 |
| 21 | 09-12 | Fijar el criterio de estabilidad de las correlaciones antes de calcular | Evita clasificar a conveniencia: estable si el BCa no incluye el cero y el error estándar es menor que un cuarto de ρ en valor absoluto | Clasificar mirando los resultados | S2 §4 |
| 22 | 09-12 | Monte Carlo con binomial negativa para las incidencias diarias | La varianza diaria es unas diez veces la media; la Poisson no reproduce los días críticos (se muestra en la sensibilidad) | Poisson | S2 §5 |
| 23 | 09-12 | Definir día crítico como al menos el doble de la media de prolongadas por día (77 o más) | Umbral operativo derivado de la S1, que deja como críticos justo los días 6 y 20 | Un percentil de la simulación | S2 §5.1 |
| 24 | 09-12 | No aplicar jackknife a la mediana | El jackknife es inconsistente para cuantiles; la mediana se valida con bootstrap | Jackknife de la mediana | S2 §6.1 |
