# EDA: Gap HAM vs VER, GP de Baréin 2021
Autor: Eliana Harriet (a2217)

## Serie elegida

- **Serie principal:** `race_green`: clean_stint solo tiene 11 vueltas (< 30), insuficiente para modelar: se usa race_green (49 vueltas, con pit_dummy) como serie principal y clean_stint como zoom de la persecución final.
- **N:** 49 vueltas (vuelta 6 a 56)
- **Zoom de persecución:** `clean_stint` (11 vueltas, vuelta 46 a 56)

## Tests de estacionariedad

| serie | transformación | test | estadístico | p-value | conclusión al 5% |
|---|---|---|---|---|---|
| race_green | nivel | ADF (H0: raíz unitaria) | -1.1308 | 0.7027 | no se rechaza H0: sin evidencia de estacionariedad (raíz unitaria posible) |
| race_green | nivel | KPSS (H0: estacionaria) | 0.1175 | 0.1000 | no se rechaza H0: es estacionaria |
| race_green | 1ª diferencia | ADF (H0: raíz unitaria) | -4.0159 | 0.0013 | se rechaza H0: es estacionaria |
| race_green | 1ª diferencia | KPSS (H0: estacionaria) | 0.0599 | 0.1000 | no se rechaza H0: es estacionaria |
| clean_stint | nivel | ADF (H0: raíz unitaria) | -1.7325 | 0.4144 | no se rechaza H0: sin evidencia de estacionariedad (raíz unitaria posible) |
| clean_stint | nivel | KPSS (H0: estacionaria) | 0.5394 | 0.0328 | se rechaza H0: no es estacionaria |
| clean_stint | 1ª diferencia | ADF (H0: raíz unitaria) | -1.4145 | 0.5753 | no se rechaza H0: sin evidencia de estacionariedad (raíz unitaria posible) |
| clean_stint | 1ª diferencia | KPSS (H0: estacionaria) | 0.3384 | 0.1000 | no se rechaza H0: es estacionaria |

## Orden de diferenciación sugerido: d = 1

Para la serie principal (race_green): en nivel los tests se contradicen (ADF: raíz unitaria posible, KPSS: estacionaria) y en 1ª diferencia ambos dan estacionaria, se adopta d=1. En clean_stint los tests son mixtos.

## Órdenes p y q candidatos (de ACF/PACF en 1ª diferencia)

- PACF con rezagos significativos: [0], candidatos para p
- ACF con rezagos significativos: [0], candidatos para q
- Combinaciones a probar (máx. 3): (p=0, q=0)

## Estadísticas descriptivas (serie principal)

| variable | media | desvío | mínimo | máximo |
|---|---|---|---|---|
| gap_s | -3.9856 | 9.5086 | -22.4850 | 7.6470 |
| delta_tyre_life | 0.4898 | 9.5025 | -16.0000 | 11.0000 |
| track_temp | 26.9633 | 0.5652 | 26.0000 | 28.0000 |

## Correlaciones con las exógenas

| exógena | corr(gap_s, x) | corr(diff(gap_s), x) |
|---|---|---|
| delta_tyre_life | 0.9141 | 0.1700 |
| track_temp | -0.2013 | -0.0055 |
| aero_dirty_lag1 | 0.0867 | -0.2177 |
| drs_lag1 | 0.0186 | -0.2413 |
