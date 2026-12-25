# Guide for coding agents and contributors

Replication of Nayar and Koneru, *Thermodynamics of Asset Allocation*, 2026,
arXiv:2612.41262v1: portfolios that minimise a free energy with allocation and
return entropy terms. Findings are in `results/RESULTS.md`.

## Layout

- `src/` flat modules: `moments`, `entropy`, `free_energy`, `optimizer`,
  `temperatures`, `backtest`, `case_study`, `metrics`, `reporting`, `config`
- `data/data_loader.py` daily bars (QuantX Dataloader) and FRED series
- `exp/exp1.py` to `exp/exp5.py` one script per experiment
- `tests/` pytest suite
- `results/` aggregate tables, figures and `RESULTS.md`

## Commands

Run from the repository root.

```bash
pip install -r requirements.txt
python -m pytest                        # all tests
python -m pytest -m "not market_data"   # without market data
python -m exp.exp1                      # likewise exp2 to exp5
./reproduce.sh                          # tests and all experiments
```

Every experiment command runs the full paper configuration; there is no reduced
mode.

## Conventions

- Parameters live only in `src/config.py`.
- Data is loaded only through `data/data_loader.py`; downloads are cached in the
  system temporary directory, never in the repository.
- No market data or date-indexed series is committed; `results/` holds tables
  whose rows are portfolios, assets, periods or settings, and static images.
- API keys (`DATALOADER_API_KEY`, `MASSIVE_API_KEY`) live only in the
  environment or an uncommitted `.env`; see `.env.example`.
- Unit tests use synthetic inputs. Tests on market data are marked
  `market_data`, load a reduced slice once per session and are skipped without
  the keys.
- TLS verification stays enabled: a certificate error is a failed run.

## After a rerun

The experiment commands overwrite the files in `results/`. The numbers and
verdicts in `results/RESULTS.md` must be checked against the new files and
updated by hand. The backtests of `exp4` and `exp5` have not yet been run on
market data, so their verdicts and the backtest deviations need to be filled in
from the first successful run.
