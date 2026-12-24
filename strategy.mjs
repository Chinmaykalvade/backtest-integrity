import { readFileSync } from "node:fs";
const p = JSON.parse(readFileSync(0, "utf8"));
console.log(
  JSON.stringify(
    p.map((v, i) => [
      Math.sign(v - (p[i - 1] ?? v)),
      process.argv[2] === "leak" ? p.at(-1) : v,
    ]),
  ),
);
