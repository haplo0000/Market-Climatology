"""Shared metrics and simple logistic regression for Phase 3 skill tests."""

from __future__ import annotations

import numpy as np


def brier_score(y_true: np.ndarray, p_pred: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=float)
    p = np.clip(np.asarray(p_pred, dtype=float), 1e-6, 1.0 - 1e-6)
    return float(np.mean((p - y) ** 2))


def calibration_error(y_true: np.ndarray, p_pred: np.ndarray, n_bins: int = 10) -> float:
    y = np.asarray(y_true, dtype=float)
    p = np.clip(np.asarray(p_pred, dtype=float), 0.0, 1.0)
    if len(y) == 0:
        return float("nan")
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    errs: list[float] = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        if i < n_bins - 1:
            mask = (p >= lo) & (p < hi)
        else:
            mask = (p >= lo) & (p <= hi)
        if not mask.any():
            continue
        actual = float(y[mask].mean())
        mid = (lo + hi) / 2.0
        errs.append(abs(actual - mid))
    return float(np.mean(errs)) if errs else float("nan")


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-z))


def fit_logistic(
    X: np.ndarray,
    y: np.ndarray,
    *,
    l2: float = 1.0,
    max_iter: int = 400,
    tol: float = 1e-6,
) -> np.ndarray:
    """Binary logistic regression weights [intercept, coef...] via IRLS."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    n, k = X.shape
    if n == 0:
        return np.zeros(k + 1)
    Xb = np.hstack([np.ones((n, 1)), X])
    w = np.zeros(k + 1)
    for _ in range(max_iter):
        eta = Xb @ w
        mu = _sigmoid(eta)
        wgt = mu * (1.0 - mu) + 1e-8
        z = eta + (y - mu) / wgt
        reg = np.eye(k + 1) * l2
        reg[0, 0] = 0.0
        xtw = Xb.T * wgt
        try:
            w_new = np.linalg.solve(xtw @ Xb + reg, xtw @ z)
        except np.linalg.LinAlgError:
            break
        if np.max(np.abs(w_new - w)) < tol:
            w = w_new
            break
        w = w_new
    return w


def predict_logistic(X: np.ndarray, weights: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    n = X.shape[0]
    Xb = np.hstack([np.ones((n, 1)), X])
    return _sigmoid(Xb @ weights)


def one_hot(values: list[str], categories: list[str]) -> np.ndarray:
    """Drop-first one-hot encoding."""
    cols = categories[1:]
    out = np.zeros((len(values), len(cols)), dtype=float)
    idx = {c: i for i, c in enumerate(cols)}
    for r, v in enumerate(values):
        if v in idx:
            out[r, idx[v]] = 1.0
    return out
