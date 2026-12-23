// DOM integration test. Execute the built app and DuckDB worker in a simulated browser. Requires npm start and curl.
import { JSDOM } from "jsdom";
import fs from "node:fs";
import vm from "node:vm";
import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";
const origin = "http://127.0.0.1:4173";
const win = new JSDOM('<body><div id="root"></div></body>', {
  url: origin,
  pretendToBeVisual: true,
}).window;
const request = global.fetch;
for (const name of [
  "window",
  "document",
  "location",
  "MutationObserver",
  "HTMLElement",
  "Event",
  "EventTarget",
  "HTMLInputElement",
  "HTMLTextAreaElement",
  "MouseEvent",
  "Node",
  "localStorage",
  "Element",
  "CustomEvent",
])
  global[name] = win[name];
global.fetch = (u, o) =>
  request(u instanceof Request ? u : new URL(u, origin), o);
win.scrollTo = () => {};
class XHR {
  open(method, u) {
    this.m = method;
    this.u = new URL(u, origin);
    this.headers = {};
    if (this.u.origin !== origin) throw Error(this.u);
  }
  setRequestHeader(k, v) {
    this.headers[k] = v;
  }
  getResponseHeader(k) {
    return this.h[k.toLowerCase()] ?? null;
  }
  getAllResponseHeaders() {
    return Object.entries(this.h)
      .map(([k, v]) => k + ": " + v)
      .join("\r\n");
  }
  send() {
    const b = execFileSync(
      "curl",
      [
        "-s",
        this.m === "HEAD" ? "-I" : "-i",
        ...Object.entries(this.headers).flatMap(([k, v]) => [
          "-H",
          k + ": " + v,
        ]),
        this.u.href,
      ],
      { maxBuffer: 250000000 },
    );
    const i = b.indexOf("\r\n\r\n");
    this.h = {};
    const [s, ...lines] = b.subarray(0, i).toString().split("\r\n");
    this.status = +s.split(" ")[1];
    for (const l of lines) {
      const n = l.indexOf(":");
      this.h[l.slice(0, n).toLowerCase()] = l.slice(n + 1).trim();
    }
    this.response = b.buffer.slice(
      b.byteOffset + i + 4,
      b.byteOffset + b.length,
    );
  }
}
class MockWorker extends EventTarget {
  constructor(u) {
    super();
    const w = {
      console,
      Error,
      TypeError,
      WebAssembly,
      ArrayBuffer,
      SharedArrayBuffer,
      Uint8Array,
      fetch,
      URL,
      Blob,
      File,
      Response,
      Request: class extends Request {
        constructor(path, opts) {
          super(new URL(path, origin), opts);
        }
      },
      Headers,
      TextEncoder,
      TextDecoder,
      setTimeout,
      setInterval,
      clearTimeout,
      clearInterval,
      performance,
      XMLHttpRequest: XHR,
      atob,
      btoa,
      crypto: global.crypto,
      navigator: { userAgent: "jsdom" },
      location: new URL(u, origin),
      importScripts() {},
      postMessage: (data) =>
        setImmediate(() =>
          this.dispatchEvent(new win.MessageEvent("message", { data })),
        ),
    };
    w.self = w;
    this.w = w;
    vm.runInNewContext(fs.readFileSync("dist" + u, "utf8"), w, {
      contextCodeGeneration: { strings: false, wasm: true },
    });
  }
  postMessage(data) {
    setImmediate(() => this.w.onmessage({ data }));
  }
  terminate() {}
}
global.Worker = MockWorker;
await import(
  "../dist/assets/" +
    fs
      .readdirSync("dist/assets")
      .find((x) => x.startsWith("index-") && x.endsWith(".js"))
);
const sleep = (n) => new Promise((r) => setTimeout(r, n));
const text = () => document.body.textContent;
async function click(label) {
  const el = Array.from(document.querySelectorAll("button")).find(
    (b) => b.textContent.trim() === label,
  );
  assert(el, label);
  el.click();
  await sleep(70);
}
async function result(expected) {
  for (let i = 0; i < 250 && !document.querySelector(".err,tbody"); i++)
    await sleep(80);
  assert(!document.querySelector(".err"));
  assert(text().includes(expected), expected);
}
await sleep(500);

await click("Open SQL");
await click("Application stages");
await click("Run query");
await result("2500000");
await click("Hiring simulator");
await click("Count positions");
await result("194");
await click("Show queue");
await result("Outreach Specialist");
await click("Stakeholder KPIs");
await click("Customer support");
assert(text().includes("Urgent backlog over 24 hours"));
await click("Urgent ticket queue");
await click("Run query");
await result("hours_open");
await click("Stakeholder KPIs");
await click("Messaging");
const inspect = Array.from(document.querySelectorAll("button")).filter(
  (b) => b.textContent.trim() === "Inspect SQL",
);
inspect[1].click();
await sleep(120);
await click("Run query");
await result("60.8094");
await click("Table explorer");
await click("Preview 20 rows");
await result("20 rows");
await click("Performance");
assert(text().includes("11.635"));
await click("Overview");
const picker = document.querySelector("header select");
picker.value = "v1";
picker.dispatchEvent(new win.Event("change", { bubbles: true }));
await sleep(200);
assert(text().includes("100,311,895"));
await click("Open SQL");
await click("Application stages");
await click("Run query");
await result("2500000");
console.log("smoke passed");
process.exit();
