"""Portfolio statistics: mean, covariance and standardised co-cumulant tensors.

The moments of a set of N assets are returned as a dict with keys
``mu`` (N,), ``cov`` (N, N), ``coskew`` (N, N, N) and ``cokurt`` (N, N, N, N).
``coskew`` holds the standardised third co-cumulants g_ijk and ``cokurt`` the
standardised fourth co-cumulants kappa_ijkl (excess co-kurtosis) of Eq. 2.12.
"""

import numpy as np

Moments = dict[str, np.ndarray]


def moments_from_marginals(
    mu: np.ndarray, sigma: np.ndarray, skewness: np.ndarray, kurtosis: np.ndarray
) -> Moments:
    """Moments of mutually independent assets from their marginal moments.

    For independent assets every mixed co-cumulant vanishes, so only the
    diagonals of the tensors are non-zero.

    Args:
        mu: Expected excess returns, shape (N,).
        sigma: Volatilities, shape (N,).
        skewness: Standardised third moments, shape (N,).
        kurtosis: Standardised fourth moments (3 for a Gaussian), shape (N,).
    """
    mu, sigma, skewness, kurtosis = (
        np.asarray(a, dtype=float) for a in (mu, sigma, skewness, kurtosis)
    )
    n = mu.size
    if not (sigma.size == skewness.size == kurtosis.size == n) or np.any(sigma <= 0):
        raise ValueError("marginal moments need equal lengths and positive volatilities")
    idx = np.arange(n)
    coskew = np.zeros((n, n, n))
    cokurt = np.zeros((n, n, n, n))
    coskew[idx, idx, idx] = skewness
    cokurt[idx, idx, idx, idx] = kurtosis - 3.0
    return {"mu": mu, "cov": np.diag(sigma**2), "coskew": coskew, "cokurt": cokurt}


def sample_moments(returns: np.ndarray, periods_per_year: int) -> Moments:
    """Moments of one estimation window of daily returns.

    Mean and covariance are annualised with ``periods_per_year``; the
    standardised co-cumulants describe the daily return distribution.

    Args:
        returns: Daily simple returns, shape (T, N), T >= 4.
        periods_per_year: Trading days per year.
    """
    returns = np.asarray(returns, dtype=float)
    if returns.ndim != 2 or returns.shape[0] < 4 or not np.isfinite(returns).all():
        raise ValueError("returns must be a finite (T, N) array with T >= 4")
    n_obs = returns.shape[0]
    centred = returns - returns.mean(axis=0)
    std = centred.std(axis=0)
    if np.any(std <= 0):
        raise ValueError("an asset has zero variance in the estimation window")
    z = centred / std
    pair = z[:, :, None] * z[:, None, :]
    n = z.shape[1]
    flat = pair.reshape(n_obs, n * n)
    corr = pair.mean(axis=0)
    coskew = (flat.T @ z / n_obs).reshape(n, n, n)
    fourth = (flat.T @ flat / n_obs).reshape(n, n, n, n)
    gaussian = (
        np.einsum("ij,kl->ijkl", corr, corr)
        + np.einsum("ik,jl->ijkl", corr, corr)
        + np.einsum("il,jk->ijkl", corr, corr)
    )
    return {
        "mu": returns.mean(axis=0) * periods_per_year,
        "cov": np.atleast_2d(np.cov(returns, rowvar=False)) * periods_per_year,
        "coskew": coskew,
        "cokurt": fourth - gaussian,
    }
