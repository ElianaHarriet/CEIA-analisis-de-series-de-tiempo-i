# TP 2 — Simulación de series de tiempo

**Análisis de Series de Tiempo I** · Especialización en Inteligencia Artificial (FIUBA)
**Estudiante:** Eliana Harriet (a2217)

Trabajo completo en `TP_2_AST_1.ipynb`: para cada modelo pedido (ARMA, ARIMA, SARIMA,
VARMA y GARCH) se eligen órdenes y parámetros, se explica la simulación y se verifica
con ACF/PACF teóricas y empíricas, estimación por máxima verosimilitud y comparación de
AIC/BIC contra modelos competidores.

## Cómo ejecutarlo

El notebook es autocontenido (no lee datos externos: todas las series se simulan con
semillas fijas), así que solo hacen falta las dependencias de `pyproject.toml`.

Con `uv`:

```bash
uv sync
uv run jupyter lab TP_2_AST_1.ipynb
```

Probado con Python 3.13.3. Las salidas son determinísticas: volver a correrlo reproduce
los mismos números y figuras. 
