"""Allocation entropy and Edgeworth return entropy (Sec. 2.3).

Sign convention: both entropies enter the free energy as F = U - T S
(Eq. 2.2), so the allocation entropy is the Shannon entropy
-sum_i w_i ln w_i >= 0, which is largest for equal weights.
"""

import numpy as np
from scipy.special import xlogy

from src import config
from src.moments import Moments

_MIN_LOG_ARGUMENT = 1e-12


def allocation_entropy(w: np.ndarray) -> float:
    """Shannon entropy of the weights, with 0 ln 0 = 0."""
    return float(-np.sum(xlogy(w, w)))


def allocation_entropy_gradient(w: np.ndarray) -> np.ndarray:
    """Gradient of the allocation entropy (log argument floored at 1e-12)."""
    return -(np.log(np.maximum(w, _MIN_LOG_ARGUMENT)) + 1.0)


def portfolio_shape(
    w: np.ndarray, moments: Moments, normalise: bool
) -> tuple[float, float, np.ndarray, np.ndarray]:
    """Skewness term, kurtosis term and their gradients for weights ``w``.

    With ``normalise=False`` the terms are the tensor contractions of Eq. 2.12,
    w_i w_j w_k g_ijk and w_i w_j w_k w_l kappa_ijkl. With ``normalise=True``
    they are the skewness and excess kurtosis of the portfolio return
    (Eq. 2.8): the cumulants are built in return units and divided by
    sigma_p^3 and sigma_p^4.

    Returns:
        ``(gamma3, gamma4, d_gamma3, d_gamma4)``.
    """
    cov = moments["cov"]
    scale = np.sqrt(np.diag(cov)) if normalise else np.ones(w.size)
    x = w * scale
    third = moments["coskew"] @ x @ x
    fourth = moments["cokurt"] @ x @ x @ x
    gamma3, gamma4 = float(third @ x), float(fourth @ x)
    d_gamma3, d_gamma4 = 3.0 * third * scale, 4.0 * fourth * scale
    if not normalise:
        return gamma3, gamma4, d_gamma3, d_gamma4

    variance = float(w @ cov @ w)
    d_variance = 2.0 * cov @ w
    skew = gamma3 / variance**1.5
    kurt = gamma4 / variance**2
    d_skew = d_gamma3 / variance**1.5 - 1.5 * skew * d_variance / variance
    d_kurt = d_gamma4 / variance**2 - 2.0 * kurt * d_variance / variance
    return skew, kurt, d_skew, d_kurt


def return_entropy_penalty(
    w: np.ndarray, moments: Moments, normalise: bool = False
) -> tuple[float, np.ndarray]:
    """c3 gamma3^2 + c4 gamma4^2 and its gradient (Eq. 2.10 and 2.12).

    The return entropy is S_ret = ln(2 pi e) minus this penalty.
    """
    gamma3, gamma4, d_gamma3, d_gamma4 = portfolio_shape(w, moments, normalise)
    value = config.EDGEWORTH_C3 * gamma3**2 + config.EDGEWORTH_C4 * gamma4**2
    gradient = (
        2.0 * config.EDGEWORTH_C3 * gamma3 * d_gamma3
        + 2.0 * config.EDGEWORTH_C4 * gamma4 * d_gamma4
    )
    return value, gradient


def return_entropy(w: np.ndarray, moments: Moments, normalise: bool = False) -> float:
    """Edgeworth return entropy ln(2 pi e) - c3 gamma3^2 - c4 gamma4^2 (Eq. 2.10)."""
    return float(np.log(2.0 * np.pi * np.e) - return_entropy_penalty(w, moments, normalise)[0])
