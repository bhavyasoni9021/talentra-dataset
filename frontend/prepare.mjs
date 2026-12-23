import fs from "node:fs";
const read = (p) =>
  fs
    .readFileSync(p, "utf8")
    .replace(/^\uFEFF/, "")
    .trim();
const csv = (p) =>
  read(p)
    .split(/\r?\n/)
    .slice(1)
    .map((r) => r.split(","));
const versions = {};
for (const v of ["v1", "v2"]) {
  const dir = "../dataset-" + v;
  const model = JSON.parse(read(dir + "/model.json"));
  const tables = csv(dir + "/reports/manifest.csv").map(
    ([m, name, n, c, b]) => {
      const modelTable = model[name];
      const audit =
        m === "11"
          ? ["created_at", "updated_at"]
          : [
              "is_active",
              "created_at",
              "created_by",
              "updated_at",
              "updated_by",
              "deleted_at",
            ];
      return {
        name,
        module: +m,
        rows: +n,
        columns: [...new Set([...modelTable.columns, ...audit])],
        bytes: +b,
        refs: {
          ...modelTable.references,
          ...(m !== "11"
            ? { created_by: "user_account", updated_by: "user_account" }
            : {}),
        },
      };
    },
  );
  const pipeline = csv("../dataset-v2/reports/pipeline.csv").filter(
    (r) => r[0] === v,
  );
  const grade = csv("../dataset-v2/reports/scorecard.csv").find(
    (r) => r[0] === "Total",
  );
  versions[v] = {
    quality: Number(grade[v === "v2" ? 3 : 2]),
    funnel: pipeline.filter((r) => r[1] !== "rejected").map((r) => +r[3]),
    current: pipeline.map((r) => +r[2]),
    ...JSON.parse(read(dir + "/reports/summary.json")),
    tables,
    bench: csv("../dataset-v2/reports/query-performance.csv")
      .filter((r) => r[0] === v && r[3] === "1")
      .map((r) => [r[1], r[2], r[6]]),
  };
}
fs.mkdirSync("public", { recursive: true });
for (const name of ["duckdb-eh.wasm", "duckdb-browser-eh.worker.js"])
  fs.copyFileSync(
    "node_modules/@duckdb/duckdb-wasm/dist/" + name,
    "public/" + name,
  );
for (const file of [
  "scorecard.csv",
  "metrics.json",
  "Stakeholder-Scorecards.pdf",
]) {
  const path = "../dataset-v2/stakeholders/" + file;
  if (fs.existsSync(path)) fs.copyFileSync(path, "public/" + file);
}
fs.copyFileSync(
  "../dataset-v2/Talentra-KPI-Scorecard.pdf",
  "public/Quality.pdf",
);
fs.writeFileSync("public/catalog.json", JSON.stringify(versions));
// Cache the signed extensions for the engine version pinned in package-lock.json.
const { createHash } = await import("node:crypto");
const extensions = {
  parquet: "4845705bbd69fc9ad52878d96a505c73cae4a6c509822079cc2413e5eb437f95",
  icu: "ecdbbb29331f72103b8eb227db5792f186b191a4f7a359db8dda9919b0a736de",
};
fs.mkdirSync("public/ext/v1.5.4/wasm_eh", { recursive: true });
for (const [name, digest] of Object.entries(extensions)) {
  const suffix = "v1.5.4/wasm_eh/" + name + ".duckdb_extension.wasm";
  const file = "public/ext/" + suffix;
  let bytes;
  if (fs.existsSync(file)) bytes = fs.readFileSync(file);
  else {
    const response = await fetch("https://extensions.duckdb.org/" + suffix);
    if (!response.ok) throw Error("Failed to download " + name);
    bytes = Buffer.from(await response.arrayBuffer());
  }
  if (createHash("sha256").update(bytes).digest("hex") !== digest)
    throw Error("Unexpected extension checksum for " + name);
  if (!fs.existsSync(file)) fs.writeFileSync(file, bytes);
}
