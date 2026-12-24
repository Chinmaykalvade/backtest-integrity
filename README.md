# Backtest Integrity

Audit trading simulations for look-ahead bias, inconsistent fills, incorrect portfolio accounting and research leakage. The core runs on Node.js 24 with no third-party dependencies. A Python example demonstrates the workflow on daily Yahoo Finance data.

## Quick start

Run these commands from the repository root. The bundled audit and research fixtures are synthetic and require no network connection.

```sh
node --test test.mjs
node cli.mjs batch jobs.json
node cli.mjs replay prices.json node strategy.mjs
```

The example ledger ends with a profit of 5 monetary units after 10 in fees. To verify the detector itself, inject a future price into the strategy trace.

```sh
node cli.mjs replay prices.json node strategy.mjs leak
```

This command should report `FUTURE_PRICE` on row 1 and exit with code 1.

## Mean-reversion demo

Create and activate a Python 3.12 virtual environment. On Windows PowerShell use `.venv\Scripts\Activate.ps1` in place of the source command below.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r mean_reversion/requirements.txt
python mean_reversion/demo.py --ticker SPY --start 2020-01-01 --end 2025-01-01 --bps 5
python mean_reversion/verify.py
```

The demo compares each adjusted close with the preceding 20 sessions using sample standard deviation. It goes long at a z-score of −2 or below and returns to cash at zero or above. Orders fill at the following close. The simulation starts with $10,000, allows fractional units, earns no interest on cash and charges 5 basis points per side by default. Buy-and-hold pays the same entry cost. Any final holding is marked at the last close.

Dates are start-inclusive and end-exclusive. Each run overwrites the corresponding local output directory. Inspect `mean_reversion/output/yfinance/daily.csv` and `summary.json`. The verifier independently recalculates fills, NAV and the benchmark for the latest downloaded run. To use a local adjusted-close CSV with Date and SPY columns, add `--csv path/to/file.csv`. Offline runs write to `output/offline`.

Yahoo data can change. Observe the provider's terms. No market data or performance reports are bundled. This example tests signal replay and daily accounting. It does not reproduce an exchange order book.

## Choose a check

| Command | What it checks |
| --- | --- |
| `node cli.mjs audit demo.ndjson reference.json` | Rebuilds balances, positions and NAV and compares events to a reference tape |
| `node cli.mjs research plan.json` | Checks split timing, purging and trial declarations and reports Holm-adjusted p-values |
| `node cli.mjs exhaustive prices.json node strategy.mjs` | Perturbs future prices and truncates history at every cut |
| `node --test --test-name-pattern=mutation test.mjs` | Tests detection of deliberately injected defects |
| `node bench.mjs 500` | Measures a synthetic stream rotating through 500 symbols |

See the [validation guide](docs/validation.md) for event fields, adapter contracts, replay coverage, strict CI mode and execution assumptions.

## Interpreting results

Exit 1 indicates a failed check or input error. Set `INTEGRITY_STRICT=1` to also return exit 2 on warnings, sampled coverage or untested activity. Replay executes the supplied program with your user permissions. Review generated strategies before running them.

A successful audit only covers the supplied evidence. Use independent reference records, include historical membership and failed trials, and test both trading directions on controlled fixtures. Sampled replay can miss leakage. Passive fills require external queue evidence. The suite cannot verify omitted inputs or certify live execution quality.

## Development

Run `node --test test.mjs` and `python -m unittest discover -s mean_reversion` before committing. CI runs these offline checks on Linux and Windows. Add a failing fixture and a valid control when extending a rule. Keep private trading data, credentials and generated outputs out of Git.
