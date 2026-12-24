"""Independent checks on the saved default SPY demo."""

import csv, json, math
from pathlib import Path
from statistics import mean, stdev

out = Path(__file__).parent / "output" / "yfinance"
p = [v / 1e6 for v in json.loads((out / "prices.json").read_text())]
report = json.loads((out / "summary.json").read_text())
with (out / "daily.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len(p) - 21
active = False
previous = 10000.0
rate = report["bps"] / 10000
for i, row in enumerate(rows, 21):
    w = p[i - 21 : i - 1]
    z = (p[i - 1] - mean(w)) / stdev(w) if stdev(w) else None
    target = active if z is None else z <= -2 or (active and z < 0)
    assert row["fill"] == ("" if target == active else "buy" if target else "sell")
    if active:
        previous *= p[i] / p[i - 1]
    if target != active:
        previous *= 1 / (1 + rate) if target else 1 - rate
    assert math.isclose(previous, float(row["nav"]), abs_tol=1e-7, rel_tol=0)
    active = target
assert math.isclose(report["buy_hold"], p[-1] / p[21] / (1 + rate) - 1)
print(len(rows), "sessions verified")
