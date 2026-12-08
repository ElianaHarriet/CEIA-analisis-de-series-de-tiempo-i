# EDA — Gap HAM vs VER, GP de Baréin 2021

## Serie elegida

- **Serie principal:** `race_green` — clean_stint solo tiene 11 vueltas (< 30), insuficiente para modelar: se usa race_green (51 vueltas, con pit_dummy) como serie principal y clean_stint como zoom de la persecución final.
- **N:** 51 vueltas (vuelta 6 → 56)
- **Zoom de persecución:** `clean_stint` (11 vueltas, vuelta 46 → 56)

## Tests de estacionariedad

| serie | transformación | test | estadístico | p-value | conclusión al 5% |
|---|---|---|---|---|---|
| race_green | nivel | ADF (H0: raíz unitaria) | -1.1899 | 0.6779 | no se rechaza H0 → sin evidencia de estacionariedad (raíz unitaria posible) |
| race_green | nivel | KPSS (H0: estacionaria) | 0.1383 | 0.1000 | no se rechaza H0 → es estacionaria |
| race_green | 1ª diferencia | ADF (H0: raíz unitaria) | -4.1758 | 0.0007 | se rechaza H0 → es estacionaria |
| race_green | 1ª diferencia | KPSS (H0: estacionaria) | 0.0578 | 0.1000 | no se rechaza H0 → es estacionaria |
| clean_stint | nivel | ADF (H0: raíz unitaria) | -1.7325 | 0.4144 | no se rechaza H0 → sin evidencia de estacionariedad (raíz unitaria posible) |
| clean_stint | nivel | KPSS (H0: estacionaria) | 0.5394 | 0.0328 | se rechaza H0 → no es estacionaria |
| clean_stint | 1ª diferencia | ADF (H0: raíz unitaria) | -1.4145 | 0.5753 | no se rechaza H0 → sin evidencia de estacionariedad (raíz unitaria posible) |
| clean_stint | 1ª diferencia | KPSS (H0: estacionaria) | 0.3384 | 0.1000 | no se rechaza H0 → es estacionaria |

## Orden de diferenciación sugerido: d = 1

En nivel falla al menos un test y en 1ª diferencia ambos la dan estacionaria: usar d=1.

## Órdenes p y q candidatos (de ACF/PACF en 1ª diferencia)

- PACF con rezagos significativos: [0] → candidatos a **p**
- ACF con rezagos significativos: [0] → candidatos a **q**
- Combinaciones a probar (máx. 3): (p=0, q=0)

## Estadísticas descriptivas (serie principal)

| variable | media | desvío | mínimo | máximo |
|---|---|---|---|---|
| gap_s | -3.6656 | 9.4530 | -22.4850 | 7.6470 |
| delta_tyre_life | 0.9020 | 9.5357 | -16.0000 | 11.0000 |
| track_temp | 26.9373 | 0.5692 | 26.0000 | 28.0000 |

## Correlaciones con las exógenas

| exógena | corr(gap_s, x) | corr(diff(gap_s), x) |
|---|---|---|
| delta_tyre_life | 0.9162 | 0.1658 |
| track_temp | -0.2318 | -0.0038 |
| aero_dirty_lag1 | 0.0704 | -0.2169 |
| drs_lag1 | 0.0070 | -0.2408 |
