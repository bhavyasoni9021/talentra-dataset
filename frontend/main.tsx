import React, { useRef, useState, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  ChevronRight,
  ClipboardCheck,
  Database,
  Download,
  FolderOpen,
  Layers,
  LayoutDashboard,
  Menu,
  Network,
  Play,
  Search,
  SquareTerminal,
  Target,
  Users,
  Workflow,
  X,
  FileText,
  ChevronLeft,
} from "lucide-react";
import {
  execute,
  reset,
  type Result,
  type Catalog,
  type Table,
} from "./engine";
import "./style.css";
import drillData from "./drills.json";
const drills: Record<string, { label: string; sql: string }> = drillData;
function metricSQL(m: Metric) {
  if (!["%", "ratio"].includes(m.unit)) return m.sql;
  const factor = m.unit === "%" ? "100.0" : "1.0";
  return (
    "WITH inputs(numerator, denominator) AS (\n" +
    m.sql +
    "\n)\nSELECT numerator, denominator, round(" +
    factor +
    " * numerator / nullif(denominator,0), 4) AS " +
    (m.unit === "%" ? "percent_value" : "ratio_value") +
    " FROM inputs"
  );
}

const Atlas = lazy(() => import("./Atlas"));
type Ver = "v1" | "v2";
type Score = {
  value: number | null;
  n: number | null;
  d: number | null;
  state: string;
};
type Metric = {
  id: string;
  title: string;
  target: string | null;
  unit: string;
  owner: string;
  cadence: string;
  role: string;
  decision: string;
  missing: string;
  definition: string;
  action: string;
  sql: string;
  v1: Score;
  v2: Score;
};
const modules = [
  "Master data",
  "Candidates",
  "Hiring",
  "Identity",
  "Organisations",
  "Gig marketplace",
  "Licensing",
  "Sourcing",
  "Subscriptions",
  "Communications",
  "Analytics",
];
const nav = [
  "Overview",
  "Stakeholder KPIs",
  "SQL workspace",
  "Table explorer",
  "3D schema",
  "Hiring simulator",
  "Performance",
];
const icons = [
  LayoutDashboard,
  Target,
  SquareTerminal,
  Database,
  Network,
  Workflow,
  Activity,
];
const titles = [
  "Recruitment overview",
  "Stakeholder scorecards",
  "SQL workspace",
  "Table explorer",
  "3D schema",
  "Hiring simulator",
  "Query performance",
];

const fmt = (n: number | null) =>
  n == null ? "—" : n.toLocaleString("en-US", { maximumFractionDigits: 2 });
const value = (m: Metric, v: Ver) =>
  m[v].value == null
    ? "No data"
    : (m.unit === "INR" ? "₹" : "") +
      fmt(m[v].value) +
      (m.unit === "%"
        ? "%"
        : ["INR", "ratio"].includes(m.unit)
          ? ""
          : " " + m.unit);
const threshold = (m: Metric) =>
  m.target
    ? m.target.replace(">=", "≥ ").replace("<=", "≤ ") +
      (m.unit === "%" ? "%" : " " + m.unit)
    : "Monitor only";
const examples: Record<string, string> = {
  "Application stages": `SELECT s.code AS stage, count(*) AS applications
FROM job_application a
JOIN lookup_value s ON s.id = a.application_status_id
GROUP BY s.code
ORDER BY applications DESC`,
  "Busiest job titles": `SELECT j.job_title, count(*) AS applications
FROM job_application a
JOIN job_requirement j ON a.job_requirement_id = j.id
GROUP BY j.job_title
ORDER BY applications DESC LIMIT 15`,
  "Offer decisions": `SELECT l.code AS decision, count(*) AS offers
FROM job_offer o JOIN lookup_value l ON l.id=o.offer_status_id
GROUP BY l.code ORDER BY offers DESC`,
  "Position 68": `SELECT o.job_position_id, o.job_application_id,
  o.offered_at, l.code AS decision, o.expiry_date, r.rejected_at
FROM job_offer o JOIN lookup_value l ON l.id=o.offer_status_id
LEFT JOIN application_rejection r ON r.job_application_id=o.job_application_id
WHERE o.job_position_id=68 ORDER BY o.offered_at`,
};
const queue = (
  days: number,
) => `SELECT b.job_position_id AS position, j.job_title, b.expiry_date,
 b.job_application_id AS application, r.rejected_at::date AS previous_withdrawal
FROM job_offer b
JOIN lookup_value v ON v.id=b.offer_status_id
JOIN job_position p ON p.id=b.job_position_id
JOIN job_requirement j ON j.id=p.job_requirement_id
JOIN job_offer a ON b.job_position_id=a.job_position_id AND a.job_application_id<>b.job_application_id
JOIN lookup_value av ON av.id=a.offer_status_id
JOIN application_rejection r ON r.job_application_id=a.job_application_id
JOIN lookup_value reason ON reason.id=r.rejection_reason_id
WHERE v.code='pending' AND av.code='accepted'
 AND reason.code='withdrawn_after_acceptance' AND r.rejected_at<b.offered_at
 AND b.expiry_date BETWEEN DATE '2026-12-19' AND DATE '2026-12-18' + ${days}
QUALIFY row_number() OVER(PARTITION BY b.job_position_id ORDER BY r.rejected_at DESC)=1
ORDER BY expiry_date, position`;
function save(r: Result) {
  const escape = (x: string) =>
    '"' +
    (/^[=+@\-]/.test(x) && isNaN(Number(x)) ? "'" : "") +
    x.replaceAll('"', '""') +
    '"';
  const url = URL.createObjectURL(
    new Blob(
      [
        [r.headers, ...r.rows]
          .map((row) => row.map(escape).join(","))
          .join("\n"),
      ],
      { type: "text/csv" },
    ),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "talentra-" + r.ver + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function Grid({ r }: { r: Result }) {
  const [page, setPage] = useState(0);
  return (
    <section className="card grid">
      <div className="row">
        <b>Results · {r.ver}</b>
        <span className="minor">
          {r.rows.length}
          {r.capped ? " of 500+" : ""} {r.rows.length === 1 ? "row" : "rows"} ·{" "}
          {fmt(r.ms)} ms query · {fmt(r.total)} ms total
        </span>
        <button onClick={() => save(r)}>
          <Download />
          CSV
        </button>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {r.headers.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {r.rows.slice(page * 12, page * 12 + 12).map((row, i) => (
              <tr key={i}>
                {row.map((v, j) => (
                  <td key={j}>{v}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!r.rows.length ? (
        <p>No matching rows.</p>
      ) : (
        r.rows.length > 12 && (
          <div className="row pagination">
            <button disabled={!page} onClick={() => setPage(page - 1)}>
              <ChevronLeft /> Previous
            </button>
            {page + 1} / {Math.ceil(r.rows.length / 12)}
            <button
              disabled={(page + 1) * 12 >= r.rows.length}
              onClick={() => setPage(page + 1)}
            >
              Next <ChevronRight />
            </button>
          </div>
        )
      )}
    </section>
  );
}
function Ribbon() {
  return (
    <svg
      className="ribbon"
      viewBox="0 0 660 220"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {Array.from({ length: 54 }, (_, i) => (
        <path
          key={i}
          d={`M -10 ${155 + i * 2.2} C 140 ${135 + i * 3.3} 180 ${100 - i * 2.2} 295 ${120 - i * 1.45} S 475 ${245 - i * 4.5} 675 ${45 + i * 2.9}`}
          fill="none"
          stroke={i % 7 === 0 ? "#b4fcf0" : "#b1a6ff"}
          strokeWidth={i % 7 === 0 ? 1.5 : 0.9}
          opacity={0.32 + i * 0.009}
        />
      ))}
    </svg>
  );
}
function App({
  all,
  metrics,
}: {
  all: Record<Ver, Catalog>;
  metrics: Metric[];
}) {
  const [ver, setVer] = useState<Ver>("v2"),
    [tab, setTab] = useState(0),
    [role, setRole] = useState(metrics[0].role),
    [find, setFind] = useState(""),
    [status, setStatus] = useState("All"),
    [expanded, expand] = useState(""),
    [sql, setSQL] = useState(examples["Application stages"]),
    [last, setLast] = useState<Result>(),
    [history, setHistory] = useState<Result[]>([]),
    [err, error] = useState(""),
    [busy, setBusy] = useState(false),
    [chosen, setChosen] = useState("job_application"),
    [filter, setFilter] = useState(""),
    [module, setModule] = useState(0),
    [days, horizon] = useState(3),
    [menu, toggleMenu] = useState(false),
    [files, connected] = useState(false),
    [note, notice] = useState(""),
    [pickedStage, pickStage] = useState(0);
  const picker = useRef<HTMLInputElement>(null),
    job = useRef(0);
  const cat = all[ver],
    tables = cat.tables,
    table = tables.find((t) => t.name === chosen)!,
    roles = [...new Set(metrics.map((m) => m.role))];
  const count = (s: string) => metrics.filter((m) => m[ver].state === s).length;
  const met = count("Met"),
    rev = count("Review"),
    unknown = count("No data");
  const other = ver === "v1" ? "v2" : "v1";
  function stop() {
    job.current++;
    reset();
    setBusy(false);
    error("");
  }
  function go(i: number) {
    if (busy) stop();
    setTab(i);
    toggleMenu(false);
    error("");
    setLast(undefined);
    window.scrollTo(0, 0);
  }
  function change(v: Ver) {
    stop();
    reset(null);
    setVer(v);
    connected(false);
    notice("");
    setLast(undefined);
  }
  async function run(q: string) {
    const n = ++job.current;
    setBusy(true);
    error("");
    setLast(undefined);
    try {
      const r = await execute(q, ver, tables);
      if (n === job.current) {
        setLast(r);
        setHistory((h) => [r, ...h].slice(0, 20));
      }
    } catch (e) {
      if (n === job.current) {
        error(String(e));
        reset();
      }
    } finally {
      if (n === job.current) setBusy(false);
    }
  }
  function openSQL(q: string) {
    setSQL(q);
    go(2);
  }
  function showTable(t: string) {
    setChosen(t);
    setModule(0);
    setFilter("");
    go(3);
  }
  function chooseFiles(f: FileList | null) {
    if (!f?.length) return;
    const names = new Map(Array.from(f).map((x) => [x.name, x.size]));
    if (tables.some((t) => names.get(t.name + ".parquet") !== t.bytes)) {
      notice(
        "Choose the full " +
          ver +
          " data folder. File names and sizes must match all 144 published tables.",
      );
      return;
    }
    stop();
    reset(f);
    connected(true);
    notice("");
    setLast(undefined);
  }
  const results = (
    <>
      {busy && (
        <section className="card row">
          <b>Running locally…</b>
          <button onClick={stop}>Cancel</button>
        </section>
      )}
      {err && <pre className="err">{err}</pre>}
      {last && <Grid r={last} key={job.current} />}
    </>
  );

  const filteredRoles = roles.filter((r) =>
    metrics.some(
      (m) =>
        m.role === r &&
        [m.role, m.owner, m.title, m.definition, m.id]
          .join(" ")
          .toLowerCase()
          .includes(find.toLowerCase()) &&
        (status === "All" || m[ver].state === status),
    ),
  );
  const display = filteredRoles.includes(role) ? role : filteredRoles[0];
  const visible = metrics.filter((m) => m.role === display),
    first = visible[0];
  const eligible = visible.filter((m) =>
    ["Met", "Review"].includes(m[ver].state),
  ).length;
  const rows = tables.filter(
    (t) =>
      (!module || t.module === module) &&
      t.name.includes(filter.toLowerCase().replaceAll(" ", "_")),
  );
  const stages = ["Applied", "Shortlisted", "Interviewed", "Offered", "Joined"];
  const { funnel, current } = cat;
  const size = (name: string) => fmt(tables.find((t) => t.name === name)!.rows);
  const chart = pickedStage ? current : funnel;
  const sample = metrics.filter((m) =>
    ["K01", "K08", "K34", "K55"].includes(m.id),
  );
  const control = (q: string) => (
    <button className="primary" disabled={busy} onClick={() => run(q)}>
      <Play />
      Run query
    </button>
  );
  return (
    <div className={"app " + (menu ? "opened" : "")}>
      <aside>
        <div className="brand">
          <div className="mark">
            <Layers />
          </div>
          Talentra
        </div>
        <div className="small">WORKSPACE</div>
        {nav.map((name, i) => {
          const Icon = icons[i];
          return (
            <React.Fragment key={i}>
              {i === 2 && <div className="small">DATA TOOLS</div>}
              <button
                className={tab === i ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon />
                {name}
              </button>
            </React.Fragment>
          );
        })}
        <div className="sidefoot">
          <div className="small">DATA SOURCE</div>
          <b>
            <span className="dot" />{" "}
            {files ? "Selected folder" : "Local Parquet"}
          </b>
          <p>DuckDB · Browser SQL</p>
          <button
            onClick={() => (files ? change(ver) : picker.current?.click())}
          >
            <FolderOpen />
            {files ? "Use local release" : "Connect files"}
          </button>
          <input
            type="file"
            hidden
            ref={picker}
            multiple
            {...{ webkitdirectory: "" }}
            onChange={(e) => {
              chooseFiles(e.target.files);
              e.target.value = "";
            }}
          />
        </div>
      </aside>
      {menu && <div className="shade" onClick={() => toggleMenu(false)} />}
      <main>
        <header>
          <button className="menu" onClick={() => toggleMenu(!menu)}>
            <Menu />
          </button>
          <span>Workspace</span>
          <ChevronRight />
          <strong>{nav[tab]}</strong>
          <div className="grow" />
          <span className="date">18 Dec 2026 · Synthetic snapshot</span>
          <select
            aria-label="Dataset version"
            value={ver}
            onChange={(e) => change(e.target.value as Ver)}
          >
            <option value="v2">Dataset v2</option>
            <option value="v1">Dataset v1</option>
          </select>
        </header>
        <article>
          {note && (
            <div className="err row">
              {note}
              <button onClick={() => notice("")}>
                <X />
              </button>
            </div>
          )}
          <div className="row heading">
            <h1>{titles[tab]}</h1>
            <div className="grow" />
            {tab === 0 ? (
              <button className="primary" onClick={() => go(2)}>
                <SquareTerminal />
                Open SQL
              </button>
            ) : tab === 1 ? (
              <>
                <a href="/scorecard.csv" download>
                  <Download />
                  CSV
                </a>
                <a href="/Stakeholder-Scorecards.pdf" target="_blank">
                  <FileText />
                  Scorecards PDF
                </a>
              </>
            ) : (
              <button onClick={() => go(1)}>
                <Target />
                KPIs
              </button>
            )}
          </div>
          {tab === 0 && (
            <>
              <section className="hero">
                <Ribbon />
                <div>
                  <div className="caps">
                    TALENTRA / {ver.toUpperCase()} RELEASE
                  </div>
                  <div className="big">
                    {fmt(cat.rows)} <span>rows</span>
                  </div>
                  <div className="facts">
                    {tables.length} tables <i /> {modules.length} modules <i />{" "}
                    {cat.relationships_checked} relationships
                  </div>
                </div>
                <button onClick={() => go(4)}>
                  Explore in 3D <ArrowUpRight />
                </button>
              </section>
              <div className="stats">
                {[
                  [
                    "Candidates",
                    size("candidate_profile"),
                    Users,
                    "candidate_profile",
                  ],
                  [
                    "Applications",
                    size("job_application"),
                    BriefcaseBusiness,
                    "job_application",
                  ],
                  [
                    "Confirmed starts",
                    size("candidate_joining"),
                    ClipboardCheck,
                    "candidate_joining",
                  ],
                  [
                    "Quality score",
                    cat.quality.toFixed(2) + " / 10",
                    ChartNoAxesCombined,
                    "",
                  ],
                ].map(([name, v, Icon, t]: any, i) => (
                  <button
                    className="card stat"
                    key={i}
                    onClick={() =>
                      t ? showTable(t) : window.open("/Quality.pdf", "_blank")
                    }
                  >
                    <span>
                      <Icon />
                      {name}
                      <ArrowUpRight />
                    </span>
                    <strong>{v}</strong>
                  </button>
                ))}
              </div>
              <div className="panels">
                <section className="card">
                  <div className="row">
                    <h2>Hiring pipeline</h2>
                    <div className="switch">
                      {["Reached", "Current"].map((s, i) => (
                        <button
                          key={s}
                          className={pickedStage === i ? "on" : ""}
                          onClick={() => pickStage(i)}
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  </div>
                  <p>
                    {pickedStage
                      ? "Current status of all five million applications."
                      : "Applications that reached each stage at least once."}
                  </p>
                  {chart.map((n, i) => (
                    <div className="bar" key={i}>
                      <span>{[...stages, "Rejected"][i]}</span>
                      <div>
                        <i style={{ width: (n * 100) / funnel[0] + "%" }} />
                      </div>
                      <b>{fmt(n)}</b>
                      <span>{fmt((n * 100) / funnel[0])}%</span>
                    </div>
                  ))}
                  <button
                    className="link"
                    onClick={() => openSQL(examples["Application stages"])}
                  >
                    Query current stages <ArrowRight />
                  </button>
                </section>
                <section className="card">
                  <h2>Stakeholder KPIs</h2>
                  <p>{roles.length} perspectives · Proposed targets</p>
                  <div className="donutbox">
                    <div
                      className="donut"
                      style={{
                        background: `conic-gradient(#16a389 0 ${(met / metrics.length) * 100}%, #ed9840 0 ${((met + rev) / metrics.length) * 100}%,#9180df 0 ${((metrics.length - unknown) / metrics.length) * 100}%,#dfe2e9 0)`,
                      }}
                    >
                      <div>
                        <b>{metrics.length}</b>metrics
                      </div>
                    </div>
                    <div className="legend">
                      {["Met", "Review", "Monitor", "No data"].map((s, i) => (
                        <div key={s}>
                          <i
                            style={{
                              background: [
                                "#16a389",
                                "#ed9840",
                                "#9180df",
                                "#dfe2e9",
                              ][i],
                            }}
                          />
                          {s}
                          <b>{count(s)}</b>
                        </div>
                      ))}
                    </div>
                  </div>
                  <button className="link" onClick={() => go(1)}>
                    View scorecards <ArrowRight />
                  </button>
                </section>
              </div>
              <section className="card">
                <div className="row">
                  <h2>Decisions to review</h2>
                  <span className="minor">Calculated from release files</span>
                </div>
                {sample.map((m) => (
                  <button
                    key={m.id}
                    className="minirow"
                    onClick={() => {
                      setRole(m.role);
                      setStatus("All");
                      setFind("");
                      expand(m.id);
                      go(1);
                    }}
                  >
                    <b>{m.role}</b>
                    <span>{m.title}</span>
                    <b>{value(m, ver)}</b>
                    <ChevronRight />
                  </button>
                ))}
              </section>
            </>
          )}
          {tab === 1 && (
            <>
              <p>
                Published dataset quality and operational performance are scored
                separately. These are proposed targets for the simulation. The
                selected release supplies the results.
              </p>
              <div className="scoretop">
                {["All", "Met", "Review", "Monitor", "No data"].map((s) => (
                  <button
                    key={s}
                    className={status === s ? "primary" : ""}
                    onClick={() => setStatus(s)}
                  >
                    {s} · {s === "All" ? metrics.length : count(s)}
                  </button>
                ))}
              </div>
              <div className="split">
                <section className="card list">
                  <label>
                    <Search />
                    <input
                      placeholder="Find a role or metric"
                      value={find}
                      onChange={(e) => setFind(e.target.value)}
                    />
                  </label>
                  {filteredRoles.map((r) => (
                    <button
                      className={display === r ? "sel" : ""}
                      key={r}
                      onClick={() => {
                        setRole(r);
                        expand("");
                      }}
                    >
                      {r}
                      <ChevronRight />
                    </button>
                  ))}
                </section>
                <div>
                  {!first ? (
                    <p>No matching scorecard. Try another keyword or status.</p>
                  ) : (
                    <>
                      <section className="card role">
                        <div className="caps">
                          {first.owner} · {first.cadence}
                        </div>
                        <h2>{display}</h2>
                        <div>{first.decision}</div>
                        <p>
                          {eligible
                            ? visible.filter((m) => m[ver].state === "Met")
                                .length +
                              " of " +
                              eligible +
                              " eligible targets met."
                            : "No eligible targets."}{" "}
                          {first.missing}
                        </p>
                      </section>
                      {visible
                        .filter(
                          (m) => status === "All" || m[ver].state === status,
                        )
                        .map((m) => (
                          <section className="card metric" key={m.id}>
                            <div className="row">
                              <h3>{m.title}</h3>
                              <span
                                className={
                                  "badge " + m[ver].state.split(" ")[0]
                                }
                              >
                                {m[ver].state}
                              </span>
                            </div>
                            <div className="compare">
                              <div>
                                <small>{ver} actual</small>
                                <b>{value(m, ver)}</b>
                              </div>
                              <div>
                                <small>{other} comparison</small>
                                <b>{value(m, other)}</b>
                              </div>
                              <div>
                                <small>Proposed target</small>
                                <b>{threshold(m)}</b>
                              </div>
                            </div>
                            <p>{m.definition}</p>
                            <strong>Next action</strong> {m.action}
                            <div className="row">
                              <button
                                className="link"
                                onClick={() =>
                                  expand(expanded === m.id ? "" : m.id)
                                }
                              >
                                {expanded === m.id ? "Hide" : "View"}{" "}
                                calculation
                              </button>
                              {drills[m.id] && (
                                <button
                                  onClick={() => openSQL(drills[m.id].sql)}
                                >
                                  {drills[m.id].label} <ArrowRight />
                                </button>
                              )}
                              <button onClick={() => openSQL(metricSQL(m))}>
                                <SquareTerminal />
                                Inspect SQL
                              </button>
                            </div>
                            {expanded === m.id && (
                              <div>
                                {["%", "ratio"].includes(m.unit) && (
                                  <p>
                                    {fmt(m[ver].n)} ÷ {fmt(m[ver].d)}{" "}
                                    {m.unit === "%" ? "× 100" : ""}{" "}
                                    {m[ver].d === 0
                                      ? "· no eligible population"
                                      : ""}
                                  </p>
                                )}
                                <pre>{m.sql}</pre>
                              </div>
                            )}
                          </section>
                        ))}
                    </>
                  )}
                </div>
              </div>
            </>
          )}
          {tab === 2 && (
            <>
              <div className="scoretop">
                {Object.keys(examples).map((s) => (
                  <button key={s} onClick={() => openSQL(examples[s])}>
                    {s}
                  </button>
                ))}
              </div>
              <section className="card">
                <div className="row">
                  <b>DuckDB SQL · {ver}</b>
                  <button className="link" onClick={() => go(3)}>
                    Browse {tables.length} tables <ArrowRight />
                  </button>
                </div>
                <textarea
                  aria-label="SQL"
                  spellCheck="false"
                  value={sql}
                  onChange={(e) => {
                    setSQL(e.target.value);
                    setLast(undefined);
                    error("");
                  }}
                  onKeyDown={(e) => {
                    if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !busy)
                      run(sql);
                  }}
                  disabled={busy}
                />
                <div className="row">
                  <span className="minor">
                    One SELECT or WITH · Up to 500 rows · ⌘ / Ctrl + Enter
                  </span>
                  {control(sql)}
                </div>
              </section>
              {results}
              {!last && !busy && !err && (
                <p>
                  Runs in your browser against the selected release. Percentage
                  queries include their numerator and denominator. The first run
                  includes loading the engine and table metadata.
                </p>
              )}
            </>
          )}
          {tab === 3 && (
            <div className="split">
              <section className="card list">
                <label>
                  <Search />
                  <input
                    value={filter}
                    placeholder="Find a table"
                    onChange={(e) => setFilter(e.target.value)}
                  />
                </label>
                <select
                  value={module}
                  aria-label="Module"
                  onChange={(e) => setModule(+e.target.value)}
                >
                  <option value={0}>All modules</option>
                  {modules.map((m, i) => (
                    <option key={i} value={i + 1}>
                      {m}
                    </option>
                  ))}
                </select>
                {rows.length === 0 && <p>No tables found.</p>}
                {rows.map((t) => (
                  <button
                    key={t.name}
                    className={chosen === t.name ? "sel" : ""}
                    onClick={() => {
                      setChosen(t.name);
                      stop();
                      setLast(undefined);
                    }}
                  >
                    {t.name}
                  </button>
                ))}
              </section>
              <div>
                <section className="card">
                  <div className="caps">
                    {modules[table.module - 1]} · {fmt(table.rows)} rows
                  </div>
                  <h2>{table.name}</h2>
                  <p>
                    {table.columns.length} columns · {fmt(table.bytes / 1e6)} MB
                    Parquet
                  </p>
                  <div className="scoretop">
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() =>
                        run('SELECT * FROM "' + table.name + '" LIMIT 20')
                      }
                    >
                      Preview 20 rows
                    </button>
                    <button
                      onClick={() =>
                        openSQL('SELECT * FROM "' + table.name + '" LIMIT 100')
                      }
                    >
                      Edit SQL
                    </button>
                  </div>
                </section>
                {results}
                <section className="card">
                  <h3>Columns and foreign keys</h3>
                  {table.columns.map((k) => (
                    <div key={k} className="field">
                      <code>{k}</code>
                      {table.refs[k] ? (
                        <button
                          className="link"
                          onClick={() => showTable(table.refs[k])}
                        >
                          <ArrowRight />
                          {table.refs[k]}.id
                        </button>
                      ) : (
                        k === "id" && <small>Primary key</small>
                      )}
                    </div>
                  ))}
                </section>
              </div>
            </div>
          )}
          {tab === 4 && (
            <Suspense fallback={<p>Loading 3D schema…</p>}>
              <Atlas tables={tables} modules={modules} show={showTable} />
            </Suspense>
          )}
          {tab === 5 && (
            <>
              <section className="card">
                <div className="caps">Recruiter scenario · {ver} snapshot</div>
                <h2>Which replacement offers expire next?</h2>
                <p>
                  Find positions where a previous applicant withdrew after
                  accepting. Select a deadline window after 18 December and run
                  the query. Earlier withdrawals describe a different applicant.
                  This is a read-only planning exercise.
                </p>
                <div className="scoretop">
                  {[1, 3, 7, 14].map((n) => (
                    <button
                      className={days === n ? "primary" : ""}
                      key={n}
                      onClick={() => {
                        stop();
                        setLast(undefined);
                        horizon(n);
                      }}
                    >
                      {n} day{n > 1 ? "s" : ""}
                    </button>
                  ))}
                </div>
                <div className="row">
                  <button onClick={() => openSQL(queue(days))}>Edit SQL</button>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() =>
                      run(
                        "SELECT count(*) AS positions_due FROM (" +
                          queue(days) +
                          ")",
                      )
                    }
                  >
                    Count positions
                  </button>
                  <button disabled={busy} onClick={() => run(queue(days))}>
                    Show queue
                  </button>
                </div>
              </section>
              {results}
              <section className="card">
                <h2>Inspect a single vacancy</h2>
                <p>
                  Follow the history of position 68. Each application has its
                  own offer, decision and expiry date. A closed application can
                  still have an accepted offer.
                </p>
                <button onClick={() => openSQL(examples["Position 68"])}>
                  Open case in SQL <ArrowRight />
                </button>
              </section>
            </>
          )}
          {tab === 6 && (
            <>
              <section className="card">
                <div className="row">
                  <h2>Browser query history</h2>
                  <button onClick={() => setHistory([])}>Clear history</button>
                </div>
                <p>
                  Last 20 successful runs in this tab. Total includes initial
                  setup and table registration. Rerun a query to see how caching
                  affects it.
                </p>
                {!history.length && (
                  <button className="primary" onClick={() => go(2)}>
                    Run your first query
                  </button>
                )}
                {history.map((r, i) => (
                  <button
                    className="minirow"
                    key={i}
                    onClick={() => {
                      if (ver !== r.ver) change(r.ver as Ver);
                      openSQL(r.sql);
                    }}
                  >
                    <span>
                      {r.ver} · {fmt(r.ms)} ms query
                    </span>
                    <code>{r.sql.slice(0, 48)}</code>
                    <span>{fmt(r.total)} ms total</span>
                    <ArrowUpRight />
                  </button>
                ))}
              </section>
              <section className="card">
                <h2>Release benchmarks</h2>
                <p>
                  Native DuckDB · Single reader · 100 measured runs per
                  workload. Browser timings above use a different environment.
                </p>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Case</th>
                        <th>Workload</th>
                        <th>v1 p95 ms</th>
                        <th>v2 p95 ms</th>
                      </tr>
                    </thead>
                    <tbody>
                      {all.v2.bench.map(([id, name, v], i) => (
                        <tr key={id}>
                          <td>{id}</td>
                          <td>{name}</td>
                          <td>{all.v1.bench[i][2]}</td>
                          <td>{v}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
          <footer>
            Talentra · Synthetic data · {ver} · {fmt(cat.checks)} recorded
            validation checks
          </footer>
        </article>
      </main>
    </div>
  );
}
const root = createRoot(document.getElementById("root")!);
Promise.all(
  ["catalog", "metrics"].map((x) =>
    fetch("/" + x + ".json").then((r) => r.json()),
  ),
)
  .then(([all, metrics]) => root.render(<App all={all} metrics={metrics} />))
  .catch(() =>
    root.render(
      <p>Could not load the local catalog. Rebuild the app and reopen it.</p>,
    ),
  );
