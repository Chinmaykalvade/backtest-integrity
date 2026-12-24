import { readFileSync } from "node:fs";
import { Readable } from "node:stream";
import { auditFile } from "./audit.mjs";
import { replay } from "./replay.mjs";
import { performance } from "node:perf_hooks";
const rows = readFileSync(new URL("demo.ndjson", import.meta.url), "utf8")
  .trim()
  .split(/\r?\n/)
  .map(JSON.parse);
const symbols = Number(process.argv[2] ?? 1);
if (!Number.isSafeInteger(symbols) || symbols < 1)
  throw Error("Invalid symbol count");
function* generate(n) {
  yield JSON.stringify(rows[0]) + "\n";
  let chunk = "";
  for (let i = 0; i < n; i++) {
    for (const r of rows.slice(1)) {
      const e = { ...r };
      for (const k of ["t", "dataNs"])
        if (k in e) e[k] = String(BigInt(e[k]) + BigInt(i * 20));
      if (e.id) e.id += i;
      if (e.symbol) e.symbol = "X" + (i % symbols);
      if (e.positions?.X)
        e.positions = { ["X" + (i % symbols)]: e.positions.X };
      if (e.type === "account") {
        e.cash = String(+e.cash + 5 * i);
        e.nav = String(+e.nav + 5 * i);
      }
      chunk += JSON.stringify(e) + "\n";
    }
    if (i % 100 === 99) {
      yield chunk;
      chunk = "";
    }
  }
  if (chunk) yield chunk;
}
const t = performance.now();
const result = await auditFile(Readable.from(generate(100000)));
const elapsed = performance.now() - t;
console.log({
  symbols,
  rows: result.rows,
  fills: result.fills,
  ms: Math.round(elapsed),
  eventsPerSec: Math.round((result.rows * 1000) / elapsed),
  peakRSSMiB: Math.round(process.resourceUsage().maxRSS / 1024),
});
const prices = Array.from({ length: 10000 }, (_, i) => 100 + (i % 50));
const start = performance.now();
const report = replay(prices, (p) =>
  p.map((v, i) => [Math.sign(v - (p[i - 1] ?? v))]),
);
console.log({ ...report, inProcessMs: Math.round(performance.now() - start) });
