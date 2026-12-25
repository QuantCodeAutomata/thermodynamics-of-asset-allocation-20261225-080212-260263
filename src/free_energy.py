"""Free energy of an allocation, F = U - T_all S_all - T_ret S_ret (Eq. 2.2, 3.9).

U = -w'mu + B R(w), where R(w) is either the portfolio standard deviation
sqrt(w' Sigma w) (Eq. 3.6) or the variance w' Sigma w (Sec. 2.5). The
temperatures are dimensional, T~ = sigma T (Eq. 3.10), with sigma the mean
asset volatility.
"""

import numpy as np

from src import entropy
from src.moments import Moments

RISK_FORMS = ("std", "variance")


def temperature_scale(moments: Moments) -> float:
    """Volatility sigma of T~ = sigma T: the mean asset volatility."""
    return float(np.mean(np.sqrt(np.diag(moments["cov"]))))


def internal_energy(w: np.ndarray, moments: Moments, b: float, risk_form: str) -> float:
    """U = -w'mu + B R(w)."""
    return free_energy_and_gradient(w, moments, b, risk_form=risk_form)[0]


def free_energy_and_gradient(
    w: np.ndarray,
    moments: Moments,
    b: float,
    t_all: float = 0.0,
    t_ret: float = 0.0,
    risk_form: str = "std",
    normalise_shape: bool = False,
) -> tuple[float, np.ndarray]:
    """Free energy and its gradient with respect to the weights.

    Args:
        w: Portfolio weights, shape (N,).
        moments: Output of ``moments_from_marginals`` or ``sample_moments``.
        b: Dimensionless risk aversion B.
        t_all: Dimensionless allocation temperature.
        t_ret: Dimensionless return temperature.
        risk_form: "std" or "variance".
        normalise_shape: Use portfolio-level skewness and kurtosis in the
            return entropy (see ``entropy.portfolio_shape``).
    """
    if risk_form not in RISK_FORMS:
        raise ValueError(f"risk_form must be one of {RISK_FORMS}, got {risk_form!r}")
    if t_all < 0 or t_ret < 0:
        raise ValueError("temperatures must be non-negative")
    cov_w = moments["cov"] @ w
    variance = float(w @ cov_w)
    if risk_form == "std":
        risk = np.sqrt(max(variance, 0.0))
        risk_gradient = cov_w / max(risk, 1e-12)
    else:
        risk = variance
        risk_gradient = 2.0 * cov_w
    value = float(-w @ moments["mu"] + b * risk)
    gradient = -moments["mu"] + b * risk_gradient

    scale = temperature_scale(moments)
    if t_all > 0:
        value -= scale * t_all * entropy.allocation_entropy(w)
        gradient = gradient - scale * t_all * entropy.allocation_entropy_gradient(w)
    if t_ret > 0:
        penalty, penalty_gradient = entropy.return_entropy_penalty(w, moments, normalise_shape)
        value -= scale * t_ret * (np.log(2.0 * np.pi * np.e) - penalty)
        gradient = gradient + scale * t_ret * penalty_gradient
    return value, gradient
