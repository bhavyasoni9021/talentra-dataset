import * as duck from "@duckdb/duckdb-wasm/blocking";
import fs from "node:fs";
import path from "node:path";
process.env.HOME = path.resolve(".test");
const suffix = "v1.5.4/wasm_eh/parquet.duckdb_extension.wasm";
const ext = path.resolve(".test/.duckdb/extensions/ext", suffix);
fs.mkdirSync(path.dirname(ext), { recursive: true });
fs.copyFileSync(path.resolve("dist/ext", suffix), ext);
fs.copyFileSync(
  path.resolve("dist/ext/v1.5.4/wasm_eh/icu.duckdb_extension.wasm"),
  path.join(path.dirname(ext), "icu.duckdb_extension.wasm"),
);
// DuckDB's default Node binding opens Parquet read/write. Restrict these tests to read-only descriptors.
const rt = duck.NODE_RUNTIME;
const originalOpen = rt.openFile;
rt.openFile = (mem, id, flags) => {
  const info = rt.resolveFileInfo(mem, id);
  if (info?.dataUrl?.endsWith(".parquet") && !(flags & 128)) {
    const fd = fs.openSync(info.dataUrl, "r");
    rt._files.set(info.dataUrl, fd);
    rt._filesById.set(info.fileId, fd);
  }
  return originalOpen(mem, id, flags);
};
const module = { mainModule: path.resolve("dist/duckdb-eh.wasm") };
const db = await duck.createDuckDB(
  { mvp: module, eh: module },
  new duck.VoidLogger(),
  duck.NODE_RUNTIME,
);
await db.instantiate();
db.open({ query: { castDecimalToDouble: true }, maximumThreads: 1 });
const conn = db.connect();
conn.query(
  "SET custom_extension_repository='http://127.0.0.1:4173/ext'; LOAD parquet; LOAD icu; SET TimeZone='UTC'; SET memory_limit='850MB'; SET autoinstall_known_extensions=false; SET autoload_known_extensions=false; SET preserve_insertion_order=false",
);
const metrics = JSON.parse(fs.readFileSync("dist/metrics.json"));
for (const v of ["v2", "v1"]) {
  const dir = path.resolve("../dataset-" + v + "/data");
  for (const t of JSON.parse(fs.readFileSync("dist/catalog.json"))[v].tables) {
    const f = path.join(dir, t.name + ".parquet");
    conn.query(
      'CREATE OR REPLACE VIEW "' +
        t.name +
        "\" AS SELECT * FROM read_parquet('" +
        f +
        "')",
    );
  }
  for (const drill of Object.values(
    JSON.parse(fs.readFileSync("drills.json")),
  )) {
    const out = conn.query(drill.sql);
    if (!out.schema.fields.length) throw Error(drill.label);
  }
  for (const m of metrics) {
    try {
      const r = conn.query(
        "SELECT * FROM (" + m.sql + "\n) AS result LIMIT 501",
      );
      const [a, b] = r.schema.fields.map((f, i) => r.getChildAt(i).get(0));
      if (
        Math.abs(Number(a) - m[v].n) > 0.0001 ||
        Math.abs(Number(b) - m[v].d) > 0.0001
      )
        throw Error("mismatch " + a + "," + b);
      console.log(v, m.id, "ok");
    } catch (e) {
      console.log("failed", v, m.id, String(e).slice(0, 250));
      process.exitCode = 1;
    }
  }
}
conn.close();
