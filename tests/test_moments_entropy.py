import numpy as np
import pytest
from scipy.optimize import approx_fprime
from scipy.stats import kurtosis, skew

from src import config, entropy
from src.free_energy import free_energy_and_gradient, temperature_scale
from src.moments import moments_from_marginals, sample_moments


@pytest.fixture()
def assets() -> dict:
    return moments_from_marginals(
        config.ASSET_MU, config.ASSET_SIGMA, config.ASSET_NU3, config.ASSET_NU4
    )


def test_sample_moments_match_scipy_marginals() -> None:
    returns = np.random.default_rng(1).standard_t(6, size=(500, 3)) * 0.01
    moments = sample_moments(returns, 252)
    idx = np.arange(3)
    np.testing.assert_allclose(moments["coskew"][idx, idx, idx], skew(returns, axis=0))
    np.testing.assert_allclose(
        moments["cokurt"][idx, idx, idx, idx], kurtosis(returns, axis=0)
    )
    np.testing.assert_allclose(moments["mu"], returns.mean(axis=0) * 252)
    np.testing.assert_allclose(moments["cov"], np.cov(returns.T) * 252)


def test_sample_moments_of_one_window_give_portfolio_shape() -> None:
    returns = np.random.default_rng(2).standard_t(7, size=(400, 2)) * [0.002, 0.01]
    moments = sample_moments(returns, 252)
    w = np.array([0.3, 0.7])
    portfolio = returns @ w
    skewness, excess, _, _ = entropy.portfolio_shape(w, moments, normalise=True)
    assert skewness == pytest.approx(skew(portfolio), rel=1e-8)
    assert excess == pytest.approx(kurtosis(portfolio), rel=1e-8)


def test_sample_moments_reject_degenerate_window() -> None:
    with pytest.raises(ValueError):
        sample_moments(np.zeros((10, 2)), 252)
    with pytest.raises(ValueError):
        sample_moments(np.ones((2, 2)), 252)


def test_allocation_entropy_is_maximal_for_equal_weights() -> None:
    assert entropy.allocation_entropy(np.full(3, 1 / 3)) == pytest.approx(np.log(3))
    assert entropy.allocation_entropy(np.array([1.0, 0.0, 0.0])) == 0.0
    assert entropy.allocation_entropy(np.array([0.5, 0.5, 0.0])) == pytest.approx(np.log(2))


def test_return_entropy_of_gaussian_assets_is_constant() -> None:
    moments = moments_from_marginals([0.1, 0.1], [0.1, 0.2], [0.0, 0.0], [3.0, 3.0])
    w = np.array([0.4, 0.6])
    assert entropy.return_entropy(w, moments) == pytest.approx(np.log(2 * np.pi * np.e))


def test_fat_tails_lower_return_entropy(assets: dict) -> None:
    assert entropy.return_entropy(np.array([0.0, 0.0, 1.0]), assets) < entropy.return_entropy(
        np.array([1.0, 0.0, 0.0]), assets
    )


@pytest.mark.parametrize("risk_form", ["std", "variance"])
@pytest.mark.parametrize("normalise", [False, True])
def test_free_energy_gradient_matches_finite_differences(
    assets: dict, risk_form: str, normalise: bool
) -> None:
    w = np.array([0.5, 0.3, 0.2])
    args = (assets, 2.5, 1.0, 1.0, risk_form, normalise)
    _, gradient = free_energy_and_gradient(w, *args)
    numeric = approx_fprime(w, lambda x: free_energy_and_gradient(x, *args)[0], 1e-7)
    np.testing.assert_allclose(gradient, numeric, rtol=1e-4, atol=1e-6)


def test_temperature_scale_is_mean_volatility(assets: dict) -> None:
    assert temperature_scale(assets) == pytest.approx(np.mean(config.ASSET_SIGMA))


def test_negative_temperature_is_rejected(assets: dict) -> None:
    with pytest.raises(ValueError):
        free_energy_and_gradient(np.full(3, 1 / 3), assets, 1.0, t_all=-1.0)
