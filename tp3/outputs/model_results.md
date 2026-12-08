# Modelos — Gap HAM vs VER, GP de Baréin 2021

## Serie y división

- Serie principal: `race_green` (desde eda_results.md), d = 1
- entrenamiento: vueltas 6 → 40 (35 vueltas, 70 %) | evaluación: vueltas 41 → 56 (16 vueltas, 30 %)
- Orden ARIMA elegido: (p, d, q) = (0, 1, 0) — sin deriva

> Nota: el ganador (0,1,0) sin deriva equivale exactamente al naive (paseo aleatorio), es decir, no mejora la línea base.

## Métricas (walk-forward, ventana creciente)

| modelo | h | MAE | RMSE | MASE |
|---|---|---|---|---|
| naive | 1 | 0.4960 | 0.5592 | 0.1582 |
| arima | 1 | 0.4960 | 0.5592 | 0.1582 |
| arimax | 1 | 0.7947 | 1.0091 | 0.2535 |
| gbr | 1 | 1.0584 | 2.0905 | 0.3376 |
| naive | 5 | 1.4120 | 1.6667 | 0.4504 |
| arima | 5 | 1.4120 | 1.6667 | 0.4504 |
| arimax | 5 | 1.5038 | 1.7351 | 0.4797 |
| gbr | 5 | 4.9034 | 9.0131 | 1.5642 |

No se usa MAPE porque el gap se acerca a 0 en varias vueltas y la métrica explota.

## Órdenes ARIMA evaluados (elegido por AIC)

| p | d | q | tendencia | AIC | BIC |
|---|---|---|---|---|---|
| 0 | 1 | 0 | con deriva | 230.1165 | 233.1692 |
| 0 | 1 | 0 | sin deriva | 228.1713 | 229.6976 |
| 0 | 1 | 1 | con deriva | 231.6072 | 236.1863 |
| 0 | 1 | 1 | sin deriva | 229.6754 | 232.7281 |
| 1 | 1 | 0 | con deriva | 231.5747 | 236.1538 |
| 1 | 1 | 0 | sin deriva | 229.6461 | 232.6989 |
| 1 | 1 | 1 | con deriva | 233.5646 | 239.6701 |
| 1 | 1 | 1 | sin deriva | 231.6382 | 236.2172 |

## Coeficientes del ARIMAX

| variable | coeficiente | p-value |
|---|---|---|
| delta_tyre_life | 0.9935 | 0.0000 |
| aero_dirty_lag1 | 0.1175 | 0.8197 |
| drs_lag1 | -3.3190 | 0.0000 |
| track_temp | 1.0354 | 0.7771 |
| pit_dummy | 0.1788 | 0.6141 |

## Variables más importantes del GBR (top 5)

| variable | importancia |
|---|---|
| diff_lag1 | 0.4745 |
| pit_dummy | 0.2100 |
| diff_lag2 | 0.1405 |
| drs_lag1 | 0.1072 |
| aero_dirty_lag1 | 0.0300 |

## Residuos del modelo ganador a h = 5: naive

| test | estadístico | p-value | conclusión |
|---|---|---|---|
| Ljung-Box (rezago 5) | 2.8737 | 0.7195 | no se rechaza H0 → residuos sin autocorrelación (ruido blanco) |
| Ljung-Box (rezago 10) | 3.0969 | 0.9791 | no se rechaza H0 → residuos sin autocorrelación (ruido blanco) |
| Jarque-Bera (normalidad) | 34.4070 | 0.0000 | se rechaza H0 → residuos no normales |

## Respuesta a la pregunta de investigación

La pregunta de investigación es si agregar las condiciones de carrera (variables exógenas) mejora el pronóstico del gap frente al ARIMA puro y al naive. A h = 5, el naive y el ARIMA (0,1,0) sin deriva —que son equivalentes— obtienen el mejor MAE = 1.412 s; el mejor modelo con exógenas (ARIMAX) llega a 1.504 s, es decir, 6.5 % empeora frente a la línea base naive/ARIMA (equivalente entre sí). En conclusión, las exógenas no aportan información útil para el pronóstico de mediano plazo: en este tramo el gap sigue un paseo aleatorio y las variables de carrera solo añaden ruido a la estimación.
