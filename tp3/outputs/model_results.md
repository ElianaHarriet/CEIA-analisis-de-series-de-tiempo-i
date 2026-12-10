# Modelos: Gap HAM vs VER, GP de Baréin 2021
Autor: Eliana Harriet (a2217)

## Serie y división

- Serie principal: `race_green` (desde eda_results.md), d = 1
- entrenamiento: vueltas 6 a 39 (34 vueltas, 70 %) | evaluación: vueltas 40 a 43 y 46 a 56 (15 vueltas, 30 %)
- Orden ARIMA elegido: (p, d, q) = (0, 1, 0), sin deriva

> Nota: el ganador (0,1,0) sin deriva equivale exactamente al naive (paseo aleatorio), es decir, no mejora la línea base.

## Métricas (walk-forward, ventana creciente)

| modelo | h | MAE | RMSE | MASE |
|---|---|---|---|---|
| naive | 1 | 1.7655 | 4.8344 | 0.6618 |
| arima | 1 | 1.7655 | 4.8344 | 0.6618 |
| arimax | 1 | 2.0891 | 4.9503 | 0.7831 |
| gbr | 1 | 2.3496 | 4.7212 | 0.8808 |
| naive | 5 | 3.0227 | 5.3814 | 1.1331 |
| arima | 5 | 3.0227 | 5.3814 | 1.1331 |
| arimax | 5 | 3.1345 | 5.4444 | 1.1750 |
| gbr | 5 | 6.9919 | 11.2632 | 2.6210 |

No se usa MAPE porque el gap se acerca a 0 en varias vueltas y la métrica explota.

## Órdenes ARIMA evaluados (elegido por AIC)

| p | d | q | tendencia | AIC | BIC |
|---|---|---|---|---|---|
| 0 | 1 | 0 | con deriva | 216.0988 | 219.0918 |
| 0 | 1 | 0 | sin deriva | 214.1720 | 215.6686 |
| 0 | 1 | 1 | con deriva | 217.8203 | 222.3099 |
| 0 | 1 | 1 | sin deriva | 215.8789 | 218.8719 |
| 1 | 1 | 0 | con deriva | 217.8138 | 222.3033 |
| 1 | 1 | 0 | sin deriva | 215.8706 | 218.8636 |
| 1 | 1 | 1 | con deriva | 219.8131 | 225.7991 |
| 1 | 1 | 1 | sin deriva | 217.8692 | 222.3587 |

## Coeficientes del ARIMAX

| variable | coeficiente | p-value |
|---|---|---|
| delta_tyre_life | 1.0862 | 0.0000 |
| aero_dirty_lag1 | 0.2210 | 1.0000 |
| drs_lag1 | -2.6645 | 1.0000 |
| track_temp | 0.1058 | 0.9705 |
| pit_dummy | 0.1577 | 0.5839 |

## Variables más importantes del GBR (top 5)

| variable | importancia |
|---|---|
| diff_lag1 | 0.4189 |
| diff_lag3 | 0.1534 |
| pit_dummy | 0.1530 |
| diff_lag2 | 0.1150 |
| aero_dirty_lag1 | 0.0929 |

## Residuos del modelo ganador a h = 5: naive

| test | estadístico | p-value | conclusión |
|---|---|---|---|
| Ljung-Box (rezago 5) | 4.8192 | 0.4383 | no se rechaza H0: residuos sin autocorrelación (ruido blanco) |
| Ljung-Box (rezago 10) | 5.3084 | 0.8696 | no se rechaza H0: residuos sin autocorrelación (ruido blanco) |
| Jarque-Bera (normalidad) | 67.7201 | 0.0000 | se rechaza H0: residuos no normales |

## Respuesta a la pregunta de investigación

La pregunta de investigación es si agregar las condiciones de carrera (variables exógenas) mejora el pronóstico del gap frente al ARIMA puro y al naive. A h = 5, el naive y el ARIMA (0,1,0) sin deriva, que son equivalentes, obtienen el mejor MAE = 3.023 s. El mejor modelo con exógenas (ARIMAX) llega a 3.135 s, es decir, 3.7 % empeora frente a la línea base naive/ARIMA (equivalente entre sí). Las exógenas no aportan información útil para el pronóstico de mediano plazo: en este tramo el gap sigue un paseo aleatorio y las variables de carrera solo añaden ruido a la estimación.
