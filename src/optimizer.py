"""Long-only, fully invested minimisation of the free energy."""

from collections.abc import Sequence

import numpy as np
from scipy.optimize import linprog, minimize

from src import config
from src.free_energy import free_energy_and_gradient
from src.moments import Moments

_FEASIBILITY_TOL = 1e-6


def _starting_points(
    n: int, min_weight: float, n_starts: int, rng: np.random.Generator,
    extra_starts: Sequence[np.ndarray],
) -> list[np.ndarray]:
    """Equal weights, the simplex vertices, random Dirichlet draws and ``extra_starts``."""
    simplex = [np.full(n, 1.0 / n), *np.eye(n), *rng.dirichlet(np.ones(n), n_starts)]
    free = 1.0 - n * min_weight
    return [min_weight + free * point for point in simplex] + [np.asarray(x) for x in extra_starts]


def solve_allocation(
    moments: Moments,
    b: float,
    t_all: float = 0.0,
    t_ret: float = 0.0,
    risk_form: str = "std",
    min_weight: float = 0.0,
    n_starts: int = config.BOND_N_STARTS,
    seed: int = config.RANDOM_SEED,
    extra_starts: Sequence[np.ndarray] = (),
    normalise_shape: bool = False,
) -> np.ndarray:
    """Multi-start SLSQP minimum of the free energy on the simplex.

    Args:
        moments: Asset moments (see ``src.moments``).
        b: Risk aversion B.
        t_all: Dimensionless allocation temperature.
        t_ret: Dimensionless return temperature.
        risk_form: "std" or "variance" (see ``src.free_energy``).
        min_weight: Lower bound of every weight.
        n_starts: Number of random starting points.
        seed: Seed of the random starting points.
        extra_starts: Further starting weights, e.g. the previous solution.
        normalise_shape: Passed to the return entropy.

    Returns:
        Weights of shape (N,) summing to one.
    """
    n = moments["mu"].size
    if not 0.0 <= min_weight <= 1.0 / n:
        raise ValueError(f"min_weight must be in [0, 1/{n}], got {min_weight}")
    rng = np.random.default_rng(seed)
    best_value, best_w = np.inf, None
    constraint = {"type": "eq", "fun": lambda w: w.sum() - 1.0, "jac": lambda w: np.ones(n)}
    for start in _starting_points(n, min_weight, n_starts, rng, extra_starts):
        result = minimize(
            free_energy_and_gradient,
            start,
            args=(moments, b, t_all, t_ret, risk_form, normalise_shape),
            jac=True,
            method="SLSQP",
            bounds=[(min_weight, 1.0)] * n,
            constraints=[constraint],
            options={"ftol": config.SLSQP_FTOL, "maxiter": config.SLSQP_MAXITER},
        )
        w = np.clip(result.x, min_weight, 1.0)
        if not np.isfinite(result.fun) or abs(w.sum() - 1.0) > _FEASIBILITY_TOL:
            continue
        if result.fun < best_value:
            best_value, best_w = float(result.fun), w
    if best_w is None:
        raise RuntimeError("SLSQP found no feasible solution from any starting point")
    return best_w / best_w.sum()


def solve_linear_allocation(mu: np.ndarray, sigma: np.ndarray, b: float) -> np.ndarray:
    """Minimise sum_i w_i (-mu_i + B sigma_i) on the simplex (Eq. 3.1), a linear program."""
    cost = -np.asarray(mu, dtype=float) + b * np.asarray(sigma, dtype=float)
    result = linprog(cost, A_eq=np.ones((1, cost.size)), b_eq=[1.0], bounds=(0.0, 1.0),
                     method="highs")
    if not result.success:
        raise RuntimeError(f"linprog failed: {result.message}")
    return result.x
