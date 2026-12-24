import { readFileSync } from "node:fs";
import { auditFile } from "./audit.mjs";
import { reference, research } from "./policy.mjs";
import { replay, adapter } from "./replay.mjs";
const [mode, file, ...args] = process.argv.slice(2);
const json = (f) => JSON.parse(readFileSync(f, "utf8"));
function prices(file) {
  if (!file.endsWith(".f64")) return json(file);
  const b = readFileSync(file);
  if (b.length % 8) throw Error("Partial float64");
  const x = new Float64Array(b.length / 8);
  for (let i = 0; i < x.length; i++) x[i] = b.readDoubleLE(i * 8);
  return x;
}
async function job({ kind, path, tape }) {
  if (kind === "research") return research(json(path));
  if (kind === "audit")
    return auditFile(
      path,
      tape ? { policy: reference(json(tape)), perFill: true } : {},
    );
  throw Error("Unknown job");
}
const failure = (e) => ({
  ...(e.report ?? { ok: false, code: "INPUT_OR_ADAPTER", detail: e.message }),
  status: "fail",
});
try {
  let result;
  if (mode === "batch") {
    const jobs = json(file),
      results = [];
    if (!Array.isArray(jobs) || !jobs.length) throw Error("Empty batch");
    for (const item of jobs) {
      try {
        results.push(await job(item));
      } catch (e) {
        results.push(failure(e));
      }
    }
    result = { ok: results.every((r) => r.ok), results };
  } else if (["audit", "research"].includes(mode) && file && args.length < 2)
    result = await job({ kind: mode, path: file, tape: args[0] });
  else if (["replay", "exhaustive"].includes(mode) && file && args.length)
    result = replay(prices(file), adapter(args[0], args.slice(1)), {
      all: mode === "exhaustive",
    });
  else
    throw new Error(
      "audit FILE [REFERENCE] | research PLAN | batch JOBS | replay PRICES COMMAND [ARGS...] | exhaustive PRICES COMMAND [ARGS...]",
    );
  console.log(JSON.stringify(result));
  if (!result.ok) process.exitCode = 1;
  else if (
    process.env.INTEGRITY_STRICT === "1" &&
    (result.results ?? [result]).some((r) => r.status !== "pass")
  )
    process.exitCode = 2;
} catch (e) {
  console.log(JSON.stringify(failure(e)));
  process.exitCode = 1;
}
