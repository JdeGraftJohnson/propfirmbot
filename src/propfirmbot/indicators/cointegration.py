"""Augmented Dickey-Fuller stationarity test — the cointegration gate.

A pairs / divergence trade relies on the *spread* mean-reverting, not just on
the two legs being correlated. Two series can have tightly correlated returns
yet a spread that drifts without bound. This module tests whether a spread is
stationary (mean-reverting) so a strategy can refuse to fade a divergence that
has no statistical basis.

ADF is implemented locally on numpy (constant, no trend) to avoid a hard
statsmodels/scipy dependency in the live bot.
"""

from __future__ import annotations

import numpy as np

# MacKinnon asymptotic critical values — ADF with a constant, no trend.
ADF_CRIT: dict[str, float] = {"1%": -3.43, "5%": -2.86, "10%": -2.57}


def adf_tstat(y: list[float] | np.ndarray, lags: int = 1) -> float:
    """ADF t-statistic on the lag-1 level coefficient (constant, no trend).

    Regresses Δy_t on [1, y_{t-1}, Δy_{t-1}..Δy_{t-lags}] and returns the
    t-stat of the y_{t-1} coefficient. More negative ⇒ stronger evidence the
    series is stationary. Returns 0.0 (fails the gate) when the window is too
    short or the regression is degenerate.
    """
    y = np.asarray(y, dtype=float)
    if len(y) < lags + 8:
        return 0.0
    dy = np.diff(y)
    ylag = y[:-1]
    m = len(dy) - lags
    if m < 8:
        return 0.0
    target = dy[lags:]
    cols = [np.ones(m), ylag[lags:]]
    for k in range(1, lags + 1):
        cols.append(dy[lags - k:len(dy) - k])
    X = np.column_stack(cols)
    XtX = X.T @ X
    try:
        XtX_inv = np.linalg.inv(XtX)
    except np.linalg.LinAlgError:
        return 0.0
    beta = XtX_inv @ X.T @ target
    resid = target - X @ beta
    dof = m - X.shape[1]
    if dof <= 0:
        return 0.0
    sigma2 = float(resid @ resid) / dof
    var_beta = sigma2 * np.diag(XtX_inv)
    if var_beta[1] <= 0:
        return 0.0
    se1 = float(np.sqrt(var_beta[1]))
    return float(beta[1] / se1) if se1 > 0 else 0.0


def adf_stationary(y: list[float] | np.ndarray, *, level: str = "5%", lags: int = 1) -> bool:
    """True when ADF rejects the unit root at `level` — the series is stationary."""
    return adf_tstat(y, lags) < ADF_CRIT[level]
