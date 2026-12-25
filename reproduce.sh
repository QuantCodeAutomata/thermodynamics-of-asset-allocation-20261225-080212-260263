#!/usr/bin/env bash
# Run the tests and every experiment from the repository root. Everything that
# needs no price data runs first, so it completes even if that service fails.
set -euo pipefail
cd "$(dirname "$0")"
python -m pytest -m "not market_data"
python -m exp.exp1
python -m exp.exp2
python -m exp.exp3
python -m pytest -m market_data
python -m exp.exp4
python -m exp.exp5
