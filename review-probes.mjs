import { Audit } from "./audit.mjs";
import { replay } from "./replay.mjs";
import { readFileSync } from "node:fs";

// Review probes. ACCEPTED means the current validation did not block this case.
function probe(name, fn) {
  try {
    const result = fn();
    console.log(name, "ACCEPTED", JSON.stringify(result));
  } catch (e) {
    if (!e.report) throw e;
    console.log(name, e.report.code);
  }
}
function ledger(edit) {
  const rows = readFileSync(new URL("demo.ndjson", import.meta.url), "utf8")
    .trim()
    .split(/\r?\n/)
    .map(JSON.parse);
  const a = new Audit();
  for (const row of edit(rows)) a.push(row);
  return a.finish();
}
probe("cancel effective before arrival", () =>
  ledger((d) => [
    ...d.slice(0, 3),
    { type: "cancel", id: "b", t: d[2].t },
    { ...d[10], cash: d[0].cash, nav: d[0].cash },
  ]),
);
probe("duplicate snapshot restores consumed liquidity", () =>
  ledger((d) => {
    d[1].askQty = 3;
    d.splice(5, 0, { ...d[1], t: d[4].t });
    return d;
  }),
);
probe("skip every intermediate account check", () =>
  ledger((d) => d.filter((_, i) => i !== 4 && i !== 6)),
);
const p = [100, 105, 103, 104, 97, 95, 98, 100, 97, 101, 102, 99];
const leak = (x) =>
  x.map((v, i) => [v > 104 ? Math.sign((x[i + 1] ?? v) - v) : 0]);
probe("conditional lookahead quick", () => replay(p, leak));
probe("conditional lookahead all cuts", () => replay(p, leak, true));
probe("sparse JS output", () => replay(p, (x) => x.map(() => Array(2)), true));
probe("constant dummy", () => replay(p, (x) => x.map(() => [0]), true));
