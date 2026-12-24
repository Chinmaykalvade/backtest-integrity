# Backtest integrity suite v0.2

Node 24, no external packages. From this directory run

    node --test test.mjs
    node --test --test-name-pattern=mutation test.mjs
    node review-probes.mjs
    node cli.mjs audit demo.ndjson reference.json
    node cli.mjs research plan.json
    node cli.mjs batch jobs.json
    node cli.mjs replay prices.json node strategy.mjs
    node cli.mjs exhaustive prices.json node strategy.mjs
    node cli.mjs replay prices.json node strategy.mjs leak
    node bench.mjs 500

The last replay should fail. CLI emits JSON. Exit 1 means invalid input, failed adapter or rejected check. Set $env:INTEGRITY_STRICT='1' in PowerShell to also return exit 2 on sampled, warning or untested results. Without that setting ok means no hard violation detected. Batch runs independent ledger and research jobs, paths relative to working directory. Research checks accumulate findings. A bad ledger stops at the first corrupt transition so later results cannot depend on corrupted state.

## Generated strategies

Keep reference inputs, policy, mutation fixtures and expected decisions outside the generated strategy. Review executable code before running it. The adapter runs locally with your permissions, without isolation. Require a meaningful signal in column zero on deliberately active fixtures. Include warm-up flags, feature values, hedge ratios and target positions in the remaining trace. Test both exits and entries on fixtures that force them. The mutation tests are hand-injected known defects. Their pass rate measures this corpus only. Neither passing replay nor varying output proves a feature influenced actual orders. Compare the adapter with production traces independently.

## Replay

Use replay prices.json python path/to/adapter.py for a Python process. Read one JSON array from stdin and return one dense finite number array per observation inside a JSON array on stdout. Inputs are scalar prices or rectangular time-by-asset rows, integers in [2,10^12). A .f64 file is single-series little-endian float64, with the same value constraints. CLI converts it to JSON for adapters. Prefix decisions may use current and earlier inputs. Exclude terminal bookkeeping. Use explicit readiness flags and finite placeholders during warm-up. Seed random algorithms. No access to the original dataset outside the adapter input. Each invocation has a 30 s timeout and 64 MiB output buffer.

Default replay repeats the baseline and tests up to 32 cuts, including edges, midpoint, early output transitions and seeded random locations. Each cut shocks each asset independently in both directions and truncates history. All cuts are checked on short traces. Exhaustive mode checks every cut with quadratic work and still covers only those perturbations. Use small exhaustive fixtures for CI. Sampled runs can miss leakage. Exact numeric comparison can flag floating point differences.

JS API replay(prices, fn, {all:false,limit:32,seed:431,required:[0],strict:true,typed:false}). With typed:true the input to fn is an array of Float64Array columns. required selects varying output columns. Use strict:false for deliberately inactive controls. Constant columns remain visible. CLI strict exit policy is separate.

## Ledger and independent evidence

demo.ndjson defines exact event fields. One JSON object per line. Use audit - for stdin. Decimal strings for nanoseconds and monetary totals, positive safe integer prices and sizes, signed safe integer positions. Single currency and price unit, flat initial portfolio, one monotone clock, file order breaks ties. Unique order IDs for the run. Effective cancels must be at or after arrival. Aggressive fills execute at the opposite best quote within the limit and available quantity. Same-price quote updates retain simulated consumption unless independent replenishment is supplied. Unchanged sizes retain the previous freshness clock. This conservative model can reject genuine refreshes. It cannot infer hidden depth or missing fills.

Account snapshots reconcile cash, positions and NAV marked long at bid and short at ask regardless of available liquidation depth. Require an account after trading before the next order submission and at the end. The reference CLI additionally requires one before another fill. Include all desired intraday and session-end marks on the independent tape. P&L equals final NAV minus initial cash. Flat fee per unit. No FX, contract multipliers, corporate actions or deposits. Open risk is flagged. API new Audit({strict:false}) downgrades missing intermediate checkpoints to warnings. Entirely flat runs report untested. Closed orders retain only their IDs, so storage still grows with unique IDs.

Without reference.json inputs are self-reported and status is warning. The included reference is a synthetic format example derived from the demo and supplies no independent market evidence. For actual verification construct an independent ordered array, one entry per event, from market, strategy specification, broker and cost records. This optional array is loaded into memory. Audit verifies exact agreement with event fields except account values, which it reconstructs. See reference.json and the passive and cancellation fixtures in test.mjs.

* Quote seq is a strictly increasing global decimal string. Set replenished:true only for confirmed full replacement.
* Order inputs list feature name, observation and availability timestamps. Latest availability must equal dataNs. Membership known time must precede or equal submission, with validity [from,until). Supply historical membership including delisted instruments. This checks submitted orders, not omissions from the historical candidate universe.
* Cancel request and cancelLatencyNs bound effective cancellation. File ordering resolves races.
* Fill mode is aggressive or passive. impact is independently calculated nonnegative additional cash cost, excluding impact already embedded in price. For passive fills provide queue with unique print identifier, symbol, price, t, aggressor, ahead and traded. Require trade volume beyond queue ahead, best same-side price equal to limit and one print per fill. This is a conservative FIFO evidence check, not a venue simulator. No split prints, pro-rata allocation, queue reconstruction or inference of unreported cancellations.
* Account event includes only type and t on the reference tape. Supply incremental signed borrow and financing costs separately, positive for debits. The suite applies external accruals and impact. It cannot establish whether those models, timestamps, feature lists or expected fills are truthful or complete.

## Research checks

plan.json uses inclusive session indices. Each training label must mature before the test with the stated embargo. Fit completion must precede testing. Test windows cannot overlap. Lock the chosen trial before holdout and record every planned trial with its last tuning date and valid p-value. Holm-adjusted results are reported without assuming independence. Valid individual p-values, complete search history and genuine holdout isolation remain external requirements. Correction cannot repair invalid p-values. Extend research(plan, {...rules, myRule}) with functions returning arrays of failure codes.

## Performance

bench.mjs [symbols] cycles synthetic round trips, including serialisation, parsing and generation, excluding disk or external reference checks. A Node 24 run processed 1,000,001 rows at 561,517 events/s for one symbol and 518,323 for 500 rotating symbols. Peak process RSS was 172 and 171 MiB. Toy in-process sampled replay ran 98 evaluations on 10,000 observations in 42–44 ms. The workload holds one position at a time. These are local single runs, not live HFT latency or a comparison with the earlier fixture.
