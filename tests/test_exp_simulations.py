"""Integration tests of the simulated experiments."""

from pathlib import Path

import numpy as np

from exp import exp1, exp2, exp3
from src import config
from src.free_energy import free_energy_and_gradient

W = ["w_1", "w_2", "w_3"]


def test_exp1_corner_and_diversified_solutions(tmp_path: Path) -> None:
    table = exp1.run(tmp_path)
    np.testing.assert_allclose(table.loc[0, W].astype(float), [0, 0, 1], atol=1e-9)
    assert (table.loc[1, W].astype(float) > 0.1).all()
    assert table.loc[1, "free_energy"] <= table.loc[1, "free_energy_at_paper_weights"]
    assert (tmp_path / "exp1_weights.csv").exists() and (tmp_path / "exp1_weights.png").exists()


def test_exp2_diversification_is_monotone(tmp_path: Path) -> None:
    table = exp2.run(tmp_path)
    assert table["t_all"].tolist() == [0.0, 0.1, 1.0, 100.0]
    assert np.all(np.diff(table["allocation_entropy"]) > 0)
    np.testing.assert_allclose(table.iloc[-1][W].astype(float), 1 / 3, atol=0.01)
    np.testing.assert_allclose(table["max_change_with_t_ret"], 0.0, atol=1e-6)


def test_exp3_temperatures_move_weights_as_expected(tmp_path: Path) -> None:
    table = exp3.run(tmp_path)
    main = table[table["reading"] == "tensor contraction (Eq. 2.12)"].set_index(["t_all", "t_ret"])
    zero, hot_all, hot_ret = (main.loc[k] for k in config.ASSET_TEMPERATURES)
    assert hot_all["w_VC"] > zero["w_VC"]
    assert hot_all["w_Stocks"] < zero["w_Stocks"]
    assert hot_ret["w_VC"] < zero["w_VC"]
    assert hot_ret["w_Bond"] > zero["w_Bond"]


def test_fat_tail_penalty_cannot_remove_the_highest_return_asset() -> None:
    """At w_VC = 0 the Eq. 2.12 penalty has no first-order term in w_VC."""
    moments = exp3.asset_moments()
    w = np.array([0.576, 0.424, 0.0])
    _, gradient = free_energy_and_gradient(w, moments, config.SIM_B, t_ret=1.0)
    assert gradient[2] == -config.ASSET_MU[2]
    assert gradient[2] < min(gradient[:2])
