import fs from "node:fs";
import path from "node:path";
import { preview } from "vite";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
process.chdir(path.dirname(fileURLToPath(import.meta.url)));
if (!fs.existsSync("dist/index.html"))
  execFileSync("npm", ["run", "build"], { stdio: "inherit" });
// Serve only the static app and the manifest-listed tables. No upload or SQL endpoint.
const catalog = JSON.parse(fs.readFileSync("dist/catalog.json", "utf8"));
const root = fs.mkdtempSync(path.resolve(".site-"));
for (const asset of fs.readdirSync("dist"))
  fs.symlinkSync(path.resolve("dist", asset), path.join(root, asset));
for (const v of ["v1", "v2"]) {
  const out = path.join(root, v);
  fs.mkdirSync(out);
  for (const t of catalog[v].tables) {
    const p = path.resolve("../dataset-" + v + "/data/" + t.name + ".parquet");
    if (fs.existsSync(p))
      fs.symlinkSync(p, path.join(out, t.name + ".parquet"));
  }
}
process.on("exit", () => fs.rmSync(root, { recursive: true, force: true }));
for (const signal of ["SIGINT", "SIGTERM"])
  process.once(signal, () => process.exit());
const app = await preview({
  build: { outDir: root },
  preview: {
    host: "127.0.0.1",
    port: 4173,
    strictPort: true,
    open: !process.env.NO_OPEN,
    cors: false,
    headers: {
      "Content-Security-Policy":
        "default-src 'self'; connect-src 'self'; worker-src 'self' blob:; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'",
    },
  },
});
app.printUrls();
