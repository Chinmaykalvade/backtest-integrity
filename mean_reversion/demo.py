"""Daily long/cash demo. Start inclusive, end exclusive. Prices in microdollars."""

import argparse, csv, json, math, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOW = 20
SCALE = 1_000_000


def decisions(prices):
    target = 0
    rows = []
    for i, price in enumerate(prices):
        z = 0.0
        if i >= WINDOW:
            window = prices[i - WINDOW : i]
            mean = sum(window) / WINDOW
            sd = math.sqrt(sum((x - mean) ** 2 for x in window) / (WINDOW - 1))
            if sd:
                z = (price - mean) / sd
                if z <= -2:
                    target = 1
                elif z >= 0:
                    target = 0
        rows.append([target, z])
    return rows


def simulate(prices, targets, rate):
    cash, units, nav, peak = 10000.0, 0.0, 10000.0, 10000.0
    rows = []
    for i in range(WINDOW + 1, len(prices)):
        price = prices[i] / SCALE
        action, fee = "", 0.0
        if targets[i - 1] and not units:
            action = "buy"
            units = cash / (price * (1 + rate))
            fee = units * price * rate
            cash = 0.0
        elif not targets[i - 1] and units:
            action = "sell"
            fee = units * price * rate
            cash = units * price - fee
            units = 0.0
        previous = nav
        nav = cash + units * price
        peak = max(nav, peak)
        rows.append((action, fee, cash, units, nav, nav / previous - 1, nav / peak - 1))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ticker", default="SPY")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2025-01-01")
    ap.add_argument("--bps", type=float, default=5.0)
    ap.add_argument("--csv", type=Path, help="Offline CSV with Date and ticker columns")
    args = ap.parse_args()
    if not 0 <= args.bps < 10000:
        ap.error("Invalid cost")
    import pandas as pd

    symbol = args.ticker.upper()
    if args.csv:
        series = pd.read_csv(args.csv, index_col="Date")[symbol]
        series = series[(series.index >= args.start) & (series.index < args.end)]
    else:
        import yfinance as yf

        yf.set_tz_cache_location(str(HERE / ".runtime" / "yf"))
        series = yf.Ticker(symbol).history(
            start=args.start, end=args.end, interval="1d", auto_adjust=True
        )["Close"]
        series.index = series.index.strftime("%Y-%m-%d")
    if (
        len(series) < WINDOW + 3
        or not series.index.is_unique
        or not series.index.is_monotonic_increasing
        or not all(math.isfinite(v) and v > 0 for v in series)
    ):
        raise ValueError(
            "Need ordered, unique, positive finite daily closes and at least 23 sessions"
        )
    prices = [round(v * SCALE) for v in series]
    if not all(2 <= p < 10**12 for p in prices):
        raise ValueError("Outside replay price range")
    trace = decisions(prices)
    rows = simulate(prices, [t for t, z in trace], args.bps / 10000)
    hold = simulate(prices, [1] * len(prices), args.bps / 10000)
    out = HERE / "output" / ("offline" if args.csv else "yfinance")
    out.mkdir(parents=True, exist_ok=True)
    series.to_csv(out / "prices.csv", header=[symbol], index_label="Date")
    (out / "prices.json").write_text(json.dumps(prices))
    with (out / "daily.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            "date adjusted_close z target_next_close fill fee cash units nav return drawdown hold_nav".split()
        )
        for i, (r, h) in enumerate(zip(rows, hold), WINDOW + 1):
            writer.writerow([series.index[i], prices[i] / SCALE, *trace[i], *r, h[4]])
    check = subprocess.run(
        [
            "node",
            str(HERE.parent / "cli.mjs"),
            "replay",
            str(out / "prices.json"),
            sys.executable,
            str(Path(__file__).resolve()),
            "--trace",
        ],
        capture_output=True,
        text=True,
    )
    report = dict(
        symbol=symbol,
        source=str(args.csv or "yfinance"),
        start=series.index[WINDOW + 1],
        end=series.index[-1],
        bps=args.bps,
        sessions=len(rows),
        net_return=rows[-1][4] / 10000 - 1,
        buy_hold=hold[-1][4] / 10000 - 1,
        max_drawdown=min(r[6] for r in rows),
        completed=sum(r[0] == "sell" for r in rows),
        open_position=bool(rows[-1][3]),
        fees=sum(r[1] for r in rows),
        replay=json.loads(check.stdout or "{}"),
    )
    print(json.dumps(report, indent=2))
    (out / "summary.json").write_text(json.dumps(report, indent=2))
    if check.returncode:
        sys.exit(check.returncode)


if __name__ == "__main__":
    if sys.argv[1:] == ["--trace"]:
        print(json.dumps(decisions(json.load(sys.stdin))))
    else:
        main()
