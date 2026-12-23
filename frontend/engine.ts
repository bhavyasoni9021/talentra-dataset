import * as duck from "@duckdb/duckdb-wasm";
export type Table = {
  name: string;
  rows: number;
  bytes: number;
  columns: string[];
  refs: Record<string, string>;
  module: number;
};
export type Catalog = {
  tables: Table[];
  quality: number;
  funnel: number[];
  current: number[];
  rows: number;
  parquet_bytes: number;
  bench: string[][];
  checks: number;
  relationships_checked: number;
};
export type Result = {
  headers: string[];
  rows: string[][];
  ms: number;
  total: number;
  sql: string;
  ver: string;
  capped: boolean;
};
type Runtime = {
  db: duck.AsyncDuckDB;
  conn: duck.AsyncDuckDBConnection;
  registered: Set<string>;
};
let active: Runtime | undefined,
  worker: Worker | undefined,
  generation = 0;
let picked: Map<string, File> | undefined;
export function reset(files?: FileList | null) {
  generation++;
  worker?.terminate();
  active = undefined;
  if (files !== undefined)
    picked = files
      ? new Map(Array.from(files).map((f) => [f.name, f]))
      : undefined;
}
async function init() {
  const ticket = generation;
  worker = new Worker("/duckdb-browser-eh.worker.js");
  const db = new duck.AsyncDuckDB(new duck.VoidLogger(), worker);
  await db.instantiate("/duckdb-eh.wasm");
  await db.open({ query: { castDecimalToDouble: true }, maximumThreads: 1 });
  const conn = await db.connect();
  await conn.query(
    "SET custom_extension_repository='" +
      location.origin +
      "/ext'; LOAD parquet; LOAD icu; SET TimeZone='UTC'",
  );
  await conn.query(
    "SET memory_limit='850MB'; SET autoinstall_known_extensions=false; SET autoload_known_extensions=false; SET preserve_insertion_order=false",
  );
  if (ticket !== generation) throw Error("Cancelled");
  return (active = { db, conn, registered: new Set<string>() });
}
export async function execute(
  input: string,
  ver: string,
  tables: Table[],
): Promise<Result> {
  const sql = input.trim().replace(/;\s*$/, "");
  if (
    !/^(select|with)\b/i.test(sql) ||
    /;|\b(attach|copy|pragma|create|insert|update|delete|drop|install|load|call|alter|export|import|set|read_\w+(?=\s*\()|\w+_scan|glob|query|query_table)\b|https?:|\.parquet/i.test(
      sql,
    )
  )
    throw Error(
      "Run a single SELECT or WITH query using the listed table names.",
    );
  const start = performance.now();
  const { conn, db, registered } = active ?? (await init());
  const tokens = new Set(sql.toLowerCase().match(/[a-z_][a-z0-9_]*/g));
  for (const { name } of tables) {
    if (!tokens.has(name) || registered.has(name)) continue;
    const file = name + ".parquet";
    if (picked) {
      const f = picked.get(file);
      if (!f) throw Error("Missing " + file + " in the chosen folder.");
      await db.registerFileHandle(
        file,
        f,
        duck.DuckDBDataProtocol.BROWSER_FILEREADER,
        true,
      );
    } else {
      const url = location.origin + "/" + ver + "/" + file;
      const res = await fetch(url, { method: "HEAD" });
      if (!res.ok || res.headers.get("Content-Type")?.includes("text/html"))
        throw Error(
          "Select the extracted data folder for " +
            ver +
            " using Connect files.",
        );
      await db.registerFileURL(file, url, duck.DuckDBDataProtocol.HTTP, false);
    }
    await conn.query(
      'CREATE OR REPLACE VIEW "' +
        name +
        "\" AS SELECT * FROM read_parquet('" +
        file +
        "')",
    );
    registered.add(name);
  }
  const then = performance.now();
  const out = await conn.query(
    "SELECT * FROM (" + sql + "\n) AS result LIMIT 501",
  );
  const ms = performance.now() - then;
  const fields = out.schema.fields;
  const rows = out
    .toArray()
    .slice(0, 500)
    .map((r) =>
      fields.map((f) => {
        const v = r[f.name];
        if (v == null) return "NULL";
        if (/^Date|^Timestamp/.test(f.type.toString()))
          return new Date(Number(v))
            .toISOString()
            .replace("T", " ")
            .slice(0, f.type.toString().startsWith("Date") ? 10 : 19);
        return String(v);
      }),
    );
  return {
    headers: fields.map((f) => f.name),
    rows,
    ms,
    sql,
    ver,
    total: performance.now() - start,
    capped: out.numRows > 500,
  };
}
