# Thermodynamics of Asset Allocation: replication

**Paper:** Nayar and Koneru, *Thermodynamics of Asset Allocation*, 2026, arXiv:2612.41262v1.

The paper selects a portfolio by minimising a free energy
`F = U - T_all S_all - T_ret S_ret`: the internal energy `U = -w'mu + B R(w)`
is a Markowitz-type objective, `S_all` is the entropy of the allocation and
`S_ret` the Edgeworth-expanded entropy of the portfolio return (skewness and
excess kurtosis). This repository reproduces:

| Script | Content | Paper |
|---|---|---|
| `exp.exp1` | Three bonds at zero temperature: corner solution and diversification | Sec. 3.1, Figure 1 |
| `exp.exp2` | Three bonds at finite allocation temperature | Sec. 3.2, Figure 2 |
| `exp.exp3` | Three assets with higher moments at finite temperatures | Sec. 3.3, Figures 3-5 |
| `exp.exp4` | Equity-bond backtest, SPY and BSV | Sec. 4.2, Figure 7, Table 3 |
| `exp.exp5` | Geographical backtest, SPY, HEFA and HEEM | Sec. 4.3, Figure 8, Table 4 |

Findings and deviations are in [`results/RESULTS.md`](results/RESULTS.md).

**Status:** experiments 1-3 are complete. The backtests of experiments 4 and 5
are implemented and tested on synthetic inputs, but have not been run on market
data, because the TLS certificate of the price-data service had expired. Only
their temperature tables are in `results/`, and the price-loading code has not
been run against the live service. Until the service is reachable, the
market-data test, `exp.exp4`, `exp.exp5` and therefore `reproduce.sh` fail;
`reproduce.sh` runs everything else first.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in the two keys (needed by exp4 and exp5 only)
```

Experiments 1-3 use the parameters printed in the paper and need no data.
Experiments 4 and 5 load daily bars from the QuantX Dataloader REST API
(built on Massive data) and the EPU and FSI series from FRED.

## Run

From the repository root:

```bash
python -m pytest                        # all tests
python -m pytest -m "not market_data"   # tests without market data
python -m exp.exp1
python -m exp.exp2
python -m exp.exp3
python -m exp.exp4
python -m exp.exp5
./reproduce.sh                          # tests and all experiments
```

Every run writes aggregate tables (`.csv`) and figures (`.png`) to `results/`.

## Layout

- `src/` model, optimiser, backtest, metrics and reporting; all parameters in `src/config.py`
- `data/data_loader.py` market and macro data
- `exp/` one script per experiment
- `tests/` pytest suite
- `results/` tables, figures and `RESULTS.md`
