import numpy as np
import pytest

from src import config, entropy
from src.moments import moments_from_marginals
from src.optimizer import solve_allocation, solve_linear_allocation


@pytest.fixture()
def bonds() -> dict:
    return moments_from_marginals(config.BOND_MU, config.BOND_SIGMA, [0.0] * 3, [3.0] * 3)


def test_linear_objective_gives_corner_of_best_score() -> None:
    w = solve_linear_allocation(config.BOND_MU, config.BOND_SIGMA, config.SIM_B)
    np.testing.assert_allclose(w, [0.0, 0.0, 1.0], atol=1e-9)


def test_portfolio_volatility_objective_diversifies(bonds: dict) -> None:
    w = solve_allocation(bonds, config.SIM_B)
    # first-order condition of an interior optimum: equal marginal free energy
    marginal = -bonds["mu"] + bonds["cov"] @ w / np.sqrt(w @ bonds["cov"] @ w)
    np.testing.assert_allclose(marginal, marginal.mean(), atol=1e-5)
    np.testing.assert_allclose(w, config.PAPER_EXP1_WEIGHTS, atol=0.015)


def test_optimum_beats_random_allocations(bonds: dict) -> None:
    def objective(x: np.ndarray) -> float:
        return float(-x @ bonds["mu"] + np.sqrt(x @ bonds["cov"] @ x))

    w = solve_allocation(bonds, config.SIM_B)
    draws = np.random.default_rng(3).dirichlet(np.ones(3), 2000)
    assert objective(w) <= min(objective(x) for x in draws) + 1e-9


def test_entropy_increases_with_allocation_temperature(bonds: dict) -> None:
    levels = [0.0, 0.1, 1.0, 10.0, 100.0]
    values = [
        entropy.allocation_entropy(solve_allocation(bonds, config.SIM_B, t_all=t)) for t in levels
    ]
    assert np.all(np.diff(values) > 0)
    assert values[-1] == pytest.approx(np.log(3), abs=1e-4)


def test_return_temperature_cuts_the_fat_tailed_asset() -> None:
    assets = moments_from_marginals(
        config.ASSET_MU, config.ASSET_SIGMA, config.ASSET_NU3, config.ASSET_NU4
    )
    weights = [solve_allocation(assets, config.SIM_B, t_ret=t)[2] for t in (0.0, 1.0, 5.0)]
    assert weights[0] > weights[1] > weights[2]


def test_minimum_weight_binds() -> None:
    moments = moments_from_marginals([0.0, 0.2], [0.2, 0.1], [0.0, 0.0], [3.0, 3.0])
    w = solve_allocation(moments, 1.0, min_weight=0.1)
    np.testing.assert_allclose(w, [0.1, 0.9], atol=1e-8)


def test_infeasible_minimum_weight_is_rejected(bonds: dict) -> None:
    with pytest.raises(ValueError):
        solve_allocation(bonds, 1.0, min_weight=0.4)


def test_single_asset_holds_everything() -> None:
    moments = moments_from_marginals([0.05], [0.1], [0.0], [3.0])
    np.testing.assert_allclose(solve_allocation(moments, 1.0), [1.0])
