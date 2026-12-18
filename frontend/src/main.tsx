import { useEffect, useState, Component, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, Link, useLocation, useNavigate } from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  Shield,
  LayoutDashboard,
  Network,
  TriangleAlert,
  ScanSearch,
  Logs,
  ChartSpline,
  Bot,
  Library,
  ShieldCheck,
  FlaskConical,
  ChartNoAxesCombined,
  Files,
  History,
  Settings,
  PanelLeft,
  Search,
  Bell,
  Play,
  ChevronRight,
  LogOut,
  Radio,
  CheckCircle2,
} from "lucide-react";
import { ReactFlow, Controls, Background } from "@xyflow/react";
import { motion } from "motion/react";
import { Dashboard, Badge, clock, type Row } from "./dashboard";
import "@xyflow/react/dist/style.css";
import "@fontsource-variable/inter";
import "@fontsource/jetbrains-mono";
import "./style.css";
import { Operations } from "./operations";
const pages = [
  "Overview",
  "Infrastructure",
  "Incidents",
  "Investigation",
  "Logs",
  "Metrics",
  "Agents",
  "Knowledge",
  "Recovery",
  "Simulator",
  "Evaluation",
  "Reports",
  "Audit",
  "Settings",
  "Operations",
];
const icons = [
  LayoutDashboard,
  Network,
  TriangleAlert,
  ScanSearch,
  Logs,
  ChartSpline,
  Bot,
  Library,
  ShieldCheck,
  FlaskConical,
  ChartNoAxesCombined,
  Files,
  History,
  Settings,
  Radio,
];
const client = new QueryClient();
const prefix = "/api/v1/";
async function api(path: string, body?: Row) {
  const upload = body instanceof FormData;
  const res = await fetch(
    prefix + path,
    body
      ? {
          method: "POST",
          headers: {
            "x-sentinel": "1",
            ...(upload ? {} : { "Content-Type": "application/json" }),
          },
          body: upload ? body : JSON.stringify(body),
        }
      : {},
  );
  if (!res.ok)
    throw Error(
      (await res.json().catch(() => ({}))).detail ||
        "Request failed " + res.status,
    );
  return res.json();
}
function App() {
  const [, page = "Operations", id] = useLocation().pathname.split("/");
  const tab = page || "Operations",
    nav = useNavigate();
  const {
    data: d,
    refetch,
    error,
  } = useQuery({
    queryKey: ["state"],
    queryFn: () => api("state"),
    refetchInterval: tab === "Operations" ? 60000 : 4000,
  });
  const [live, setLive] = useState(false),
    [msg, setMsg] = useState(""),
    [busy, setBusy] = useState(false),
    [compact, toggle] = useState(false),
    [modal, open] = useState(false),
    [q, search] = useState("");
  useEffect(() => {
    if (!d?.role) return;
    let ws: WebSocket,
      timer: number,
      done = false;
    function connect() {
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          (tab === "Operations" ? "/stream?view=operations" : "/stream"),
      );
      ws.onopen = () => setLive(true);
      ws.onmessage = () => {
        if (tab === "Operations")
          client.invalidateQueries({ queryKey: ["operations"] });
        else refetch();
      };
      ws.onclose = () => {
        setLive(false);
        if (!done) timer = window.setTimeout(connect, 2000);
      };
    }
    connect();
    return () => {
      done = true;
      clearTimeout(timer);
      ws.close();
    };
  }, [d?.role, refetch, tab]);
  useEffect(() => {
    function keys(e: KeyboardEvent) {
      if (e.ctrlKey && e.key === "k") {
        e.preventDefault();
        open(true);
      }
      if (e.key === "Escape") open(false);
    }
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, []);
  useEffect(() => {
    if (msg) {
      const t = setTimeout(() => setMsg(""), 5000);
      return () => clearTimeout(t);
    }
  }, [msg]);
  async function run(path: string, body: Row = {}, confirmText = "") {
    if (busy || (confirmText && !confirm(confirmText))) return;
    setBusy(true);
    try {
      const result = await api(path, body);
      await refetch();
      if (path === "inject" || path.endsWith("/replay"))
        nav("/Investigation/" + result);
      else if (path === "logout" || path === "login") {
        client.removeQueries({ queryKey: ["operations"] });
        nav("/");
      } else
        setMsg(
          path === "provider"
            ? JSON.stringify(result)
            : "Saved · " + path.split("/").at(-1),
        );
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  }
  const brand = (
    <div className="brand">
      <Shield />
      SENTINEL
    </div>
  );
  const toast = msg && <div role="alert">{msg}</div>;
  if (!d)
    return (
      <div className="empty">{error?.message || "Connecting to Sentinel…"}</div>
    );
  if (!d.role)
    return (
      <main className="login">
        {toast}
        <article>
          {brand}
          <h1>Sign in to your workspace</h1>
          <p>
            {d.demo
              ? "Local sandbox · Select a demo role"
              : "Enter your workspace credentials"}
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run("login", Object.fromEntries(new FormData(e.currentTarget)));
            }}
          >
            <select aria-label="Role" name="role">
              <option>Engineer</option>
              <option>Viewer</option>
              <option>Administrator</option>
            </select>
            {!d.demo && (
              <input
                name="password"
                type="password"
                placeholder="Password"
                required
              />
            )}
            <button className="primary" disabled={busy}>
              {d.demo ? "Enter demo" : "Sign in"}
              <ChevronRight />
            </button>
          </form>
        </article>
      </main>
    );
  const edit = d.role !== "Viewer";
  return (
    <div className={compact ? "app mini" : "app"}>
      {toast}
      <aside>
        {brand}
        <Link
          title="Operations"
          className={tab === "Operations" ? "selected" : ""}
          to="/Operations"
        >
          <Radio />
          <span>Operations</span>
        </Link>
        {pages.slice(0, -1).map((p, j) => {
          const Icon = icons[j];
          return (
            <div key={p}>
              {[0, 4, 9, 12].includes(j) && (
                <small>
                  {
                    (
                      {
                        0: "Sandbox",
                        4: "Diagnostics",
                        9: "Training",
                        12: "System",
                      } as Row
                    )[j]
                  }
                </small>
              )}
              <Link
                title={p}
                className={tab === p ? "selected" : ""}
                to={"/" + p}
              >
                <Icon />
                <span>{p}</span>
              </Link>
            </div>
          );
        })}
        <div className="profile">
          <button title="Sign out" onClick={() => run("logout")}>
            <LogOut />
            <span>{d.role} · Sign out</span>
          </button>
        </div>
      </aside>
      <main>
        <header className="line">
          <div className="row">
            <button
              aria-label="Toggle sidebar"
              onClick={() => toggle(!compact)}
            >
              <PanelLeft />
            </button>
            <span className="hide">
              {tab === "Operations" ? "Live monitoring" : "Sandbox"}
            </span>
            <ChevronRight />
            {tab}
          </div>
          <div className="row">
            <button onClick={() => open(true)}>
              <Search />
              <span className="hide">Search　 Ctrl K</span>
            </button>
            <Badge label={live ? "Live" : "Polling"} />
            <Link aria-label="Notifications" to="/Audit">
              <Bell />
            </Link>
          </div>
        </header>
        <motion.section
          key={tab + id}
          initial={{ opacity: 0.7 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.12 }}
        >
          <div className="line title">
            <div>
              <h1>{tab === "Overview" ? "System overview" : tab}</h1>
              <small>
                {tab === "Operations"
                  ? "Measured service data"
                  : d.provider === "offline"
                    ? "RULE-BASED DEMO"
                    : d.provider + " · " + d.model}
                {tab === "Operations" ? "" : " / Simulation"}
              </small>
            </div>
            {edit && tab !== "Operations" && (
              <button
                disabled={busy}
                className="primary"
                onClick={() =>
                  run("inject", { index: 1, severity: "Critical" })
                }
              >
                <Play />
                Run Live Incident Demo
              </button>
            )}
          </div>
          {tab === "Operations" ? (
            <Operations api={api} edit={edit} />
          ) : tab === "Overview" || tab === "Metrics" ? (
            <Dashboard data={d} metrics={tab === "Metrics"} />
          ) : (
            <Workspace {...{ d, tab, id, run, edit, busy }} />
          )}
        </motion.section>
      </main>
      {modal && (
        <div className="shade" onClick={() => open(false)}>
          <article onClick={(e) => e.stopPropagation()}>
            <input
              autoFocus
              placeholder="Find a page, incident or service"
              value={q}
              onChange={(e) => search(e.target.value)}
            />
            {[
              ...pages.map((p) => [p, p]),
              ...d.incidents.map((i: Row) => [
                i.service + " " + i.id,
                "Investigation/" + i.id,
              ]),
              ...Object.keys(d.services).map((s) => [s, "Logs/" + s]),
            ]
              .filter(([name]) => name.toLowerCase().includes(q.toLowerCase()))
              .map(([name, to]) => (
                <Link
                  key={to}
                  className="item line"
                  to={"/" + to}
                  onClick={() => open(false)}
                >
                  {name}
                  <ChevronRight />
                </Link>
              ))}
          </article>
        </div>
      )}
    </div>
  );
}
function Workspace({ d, tab, id, run, edit, busy }: Row) {
  const [q, set] = useState(""),
    [filter, select] = useState(""),
    [page, paginate] = useState(0),
    [reverse, sort] = useState(false),
    [paused, pause] = useState<Row[] | null>(null),
    [hits, show] = useState<Row[] | null>(null),
    [index, choose] = useState(1),
    [severity, level] = useState("High"),
    [duration, seconds] = useState(0),
    [node, inspect] = useState("");
  const admin = d.role === "Administrator";
  const items: Row[] = d.incidents;
  const i = items.find((x) => x.id === id) || items[0];
  const logs: Row[] = d.batches.flatMap((b: Row) => b.logs);
  const current = logs.slice(0, 10);
  const action = (x: Row, name: string, label: string, warning = "") =>
    edit && (
      <button
        disabled={busy}
        className={
          ["approve", "investigate", "report"].includes(name) ? "primary" : ""
        }
        onClick={() =>
          run(
            "incidents/" + x.id + "/" + name,
            { expires: x.expires, action: x.causes?.[0]?.action },
            warning,
          )
        }
      >
        {label}
      </button>
    );
  const downloads = (x: Row) =>
    x.report ? (
      <div className="row">
        {["pdf", "md", "json"].map((f) => (
          <a key={f} href={prefix + "reports/" + x.id + "/" + f}>
            {f.toUpperCase()}
          </a>
        ))}
      </div>
    ) : (
      action(x, "report", "Generate report")
    );
  const empty = <div className="empty">No matching records</div>;
  const search = (options: string[] = []) => (
    <div className="row">
      <input
        placeholder="Search records"
        value={q}
        onChange={(e) => {
          set(e.target.value);
          paginate(0);
        }}
      />
      {options.length > 0 && (
        <select
          aria-label="Filter"
          value={filter}
          onChange={(e) => {
            select(e.target.value);
            paginate(0);
          }}
        >
          <option value="">All</option>
          {options.map((o) => (
            <option key={o}>{o}</option>
          ))}
        </select>
      )}
    </div>
  );
  const matches = (x: Row) =>
    JSON.stringify(x).toLowerCase().includes(q.toLowerCase());
  const timeline = (events: Row[]) => (
    <>
      {!events.length && empty}
      {events.map((e) => (
        <div className="item" key={e.id}>
          <small>
            {clock(e.ts)}　{e.actor}　{e.incident}
          </small>
          {e.event}
        </div>
      ))}
    </>
  );
  const exportData = (v: unknown) => (
    <a
      download={tab + ".json"}
      href={
        "data:application/json;charset=utf-8," +
        encodeURIComponent(JSON.stringify(v))
      }
    >
      Export JSON
    </a>
  );
  const passages = (list: Row[]) =>
    list.map((x, j) => (
      <details key={j}>
        <summary>
          {x.title} · {x.score}
        </summary>
        <small>
          {x.kind} v{x.version} · offset {x.offset}
        </small>
        {x.excerpt}
      </details>
    ));
  if (tab === "Investigation") {
    if (!i) return empty;
    const done = ["Resolved", "Stopped"].includes(i.status);
    const pending = i.status === "Pending" && i.expires > Date.now() / 1000;
    return (
      <div className="trio">
        <article>
          <h2>{i.service}</h2>
          <code>{i.id}</code>
          <p>
            {i.severity} · {clock(i.ts)}
          </p>
          <Badge label={i.status} />
          <p>{i.events.length} workflow events</p>
          <div className="row">
            {done
              ? downloads(i)
              : i.status === "Running"
                ? action(i, "cancel", "Cancel")
                : !pending && action(i, "investigate", "Start investigation")}
            {!done &&
              action(i, "stop", "Stop simulation", "Stop without resolving?")}
          </div>
          <h3>Dependencies</h3>
          {d.services[i.service].join(", ") || "None"}
          <h3>Incident history</h3>
          {items.slice(0, 6).map((x) => (
            <Link
              key={x.id}
              className="item line"
              to={"/Investigation/" + x.id}
            >
              {x.service} <small>{clock(x.ts)}</small>
            </Link>
          ))}
        </article>
        <article>
          <h2>Evidence & timeline</h2>
          {i.evidence.map((x: Row) => (
            <div className="signal" key={x.trace}>
              <b>
                {x.service} · HTTP {x.code}
              </b>
              <p>{x.message}</p>
              <code>{x.trace}</code>
              <small>
                {x.ms} ms · baseline {x.avg} ± {x.sd} ms · z {x.z} · {x.change}%
                change
              </small>
            </div>
          ))}
          {timeline(d.audit.filter((a: Row) => a.incident === i.id).reverse())}
        </article>
        <article>
          <h2>Root cause</h2>
          {!i.causes?.length && <p>Awaiting verified evidence</p>}
          {i.causes?.map((c: Row, j: number) => (
            <div key={j}>
              <h3>
                {j + 1}. {c.cause}
              </h3>
              <code>{c.trace}</code>
              <p>{c.prevent}</p>
              <small>{c.citation}</small>
              <h2>{c.action}</h2>
              <p>
                Low risk · {i.service} sandbox only. Clears the simulated fault.
                Two healthy probes required. Roll back by replaying this
                simulation.
              </p>
            </div>
          ))}
          {pending && (
            <>
              <small>Approval required by {clock(i.expires)}</small>
              <div className="row">
                {action(
                  i,
                  "approve",
                  "Approve recovery",
                  "Execute " + i.causes[0].action + " on " + i.service + "?",
                )}
                {action(i, "reject", "Reject", "Reject this proposal?")}
              </div>
            </>
          )}
          {done && action(i, "replay", "Replay incident")}
          {i.checks?.map((x: Row) => (
            <p key={x.trace}>
              {x.bad ? "Failed" : <CheckCircle2 />} {x.service} · {x.code} ·{" "}
              {x.ms} ms
            </p>
          ))}
          {i.model && (
            <p>
              {i.model.provider} · {i.model.summary || i.model.error}
            </p>
          )}
          <h3>Retrieved knowledge</h3>
          {passages(i.matches || [])}
        </article>
      </div>
    );
  }
  if (tab === "Simulator")
    return (
      <>
        <article>
          <div className="line">
            <h2>Inject a fault</h2>
            <button onClick={() => choose(Math.floor(Math.random() * 12))}>
              Random scenario
            </button>
          </div>
          <div className="scenarios">
            {d.scenarios.map(([s, name]: string[], j: number) => (
              <button
                key={name}
                className={index === j ? "selected" : ""}
                onClick={() => choose(j)}
              >
                <Radio />
                <div>
                  {name}
                  <small>{s}</small>
                </div>
              </button>
            ))}
          </div>
          <div className="row">
            <select
              aria-label="Severity"
              value={severity}
              onChange={(e) => level(e.target.value)}
            >
              {["Critical", "High", "Medium"].map((o) => (
                <option key={o}>{o}</option>
              ))}
            </select>
            <select
              aria-label="Duration"
              value={duration}
              onChange={(e) => seconds(+e.target.value)}
            >
              {[0, 60, 300, 900].map((n) => (
                <option key={n} value={n}>
                  {n ? n + " seconds" : "Until stopped"}
                </option>
              ))}
            </select>
            {edit && (
              <button
                disabled={busy}
                className="primary"
                onClick={() => run("inject", { index, severity, duration })}
              >
                Start simulation
              </button>
            )}
            {admin && (
              <button onClick={() => run("reset", {}, "Stop all simulations?")}>
                Reset sandbox
              </button>
            )}
          </div>
        </article>
        <h2>Active simulations</h2>
        {items
          .filter((x) => !["Resolved", "Stopped"].includes(x.status))
          .map((x) => (
            <article key={x.id} className="line">
              <Link to={"/Investigation/" + x.id}>{x.service}</Link>
              {action(x, "stop", "Stop", "Stop fault?")}
            </article>
          ))}
      </>
    );
  if (tab === "Infrastructure")
    return (
      <article style={{ height: "65vh" }}>
        {node && <Link to={"/Logs/" + node}>{node} · Inspect logs →</Link>}
        <ReactFlow
          fitView
          className="dark"
          onNodeClick={(_, n) => inspect(n.id)}
          nodes={current.map((x, j) => ({
            id: x.service,
            position: {
              x: [350, 0, 260, 560, 500, 260, 760, 260, 0, 500][j],
              y: [0, 140, 140, 140, 280, 280, 280, 420, 420, 420][j],
            },
            data: { label: x.service + " · " + x.ms + " ms" },
            style: { width: 200, borderColor: x.bad ? "#f05252" : "#2ecc91" },
          }))}
          edges={current.flatMap((x) =>
            d.services[x.service].map((s: string) => ({
              id: x.service + s,
              source: x.service,
              target: s,
              animated: true,
            })),
          )}
        >
          <Controls />
          <Background />
        </ReactFlow>
      </article>
    );
  if (tab === "Logs") {
    const list = (paused || logs).filter(
      (l) =>
        (!id || l.service === id) &&
        matches(l) &&
        (!filter || l.service === filter),
    );
    return (
      <article>
        <div className="row">
          {search(Object.keys(d.services))}
          <button onClick={() => pause(paused ? null : logs)}>
            {paused ? "Resume" : "Pause"}
          </button>
          {exportData(list)}
          {id && <Link to="/Logs">Clear {id}</Link>}
        </div>
        {list.slice(0, 100).map((l) => (
          <details key={l.trace}>
            <summary>
              <code>
                {clock(l.ts)}　{l.code}　{l.service}　{l.message}　{l.ms} ms
              </code>
            </summary>
            <pre>{JSON.stringify(l, null, 2)}</pre>
            <button
              onClick={() => navigator.clipboard.writeText(JSON.stringify(l))}
            >
              Copy
            </button>
          </details>
        ))}
        {!list.length && empty}
      </article>
    );
  }
  if (tab === "Audit")
    return (
      <article>
        {search()}
        {timeline(d.audit.filter(matches))}
      </article>
    );
  if (tab === "Agents" || tab === "Settings")
    return (
      <div className="split">
        <article>
          <h2>Execution history</h2>
          {timeline(
            d.audit.filter(
              (a: Row) =>
                !["Engineer", "Viewer", "Administrator"].includes(a.actor),
            ),
          )}
        </article>
        <div>
          <article>
            <h2>Model & permissions</h2>
            <p>
              {d.role} ·{" "}
              {admin
                ? "Manage sandbox and documents"
                : edit
                  ? "Investigate and approve"
                  : "Read only"}
            </p>
            <p>
              {d.provider} {d.model} · {d.budget} token limit · 25 second
              timeout
            </p>
            <p>
              Latency threshold {d.threshold} ms · 1 hour telemetry retention
            </p>
            {admin && (
              <button onClick={() => run("provider")}>Test provider</button>
            )}
          </article>
          <article>
            <h2>Sentinel MCP · Read only</h2>
            {d.tools.map((t: string) => (
              <p key={t}>
                <code>{t}</code> ·{" "}
                {d.audit.filter((a: Row) => a.event === t).length} calls
              </p>
            ))}
          </article>
        </div>
      </div>
    );
  if (tab === "Knowledge")
    return (
      <article>
        <h2>Hybrid index · lexical + hashed vectors</h2>
        <div className="row">
          {search(["Runbook", "History", "Upload"])}
          <button
            onClick={async () =>
              show(
                await api(
                  "search?q=" + encodeURIComponent(q) + "&kind=" + filter,
                ),
              )
            }
          >
            Retrieve
          </button>
          <button onClick={() => show(null)}>Library</button>
          {admin && (
            <input
              type="file"
              accept=".pdf,.txt,.md,.json"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) {
                  const f = new FormData();
                  f.set("file", file);
                  run("upload", f);
                }
              }}
            />
          )}
        </div>
        {hits
          ? hits.length
            ? passages(hits)
            : empty
          : d.docs
              .filter((x: Row) => matches(x) && (!filter || x.kind === filter))
              .map((x: Row) => (
                <details key={x.id}>
                  <summary>
                    {x.title} · v{x.version} · {x.kind}
                  </summary>
                  <p>{x.text}</p>
                  {admin && (
                    <div className="row">
                      <button
                        onClick={() => run("documents/" + x.id + "/index")}
                      >
                        Re-index
                      </button>
                      <button
                        onClick={() =>
                          run(
                            "documents/" + x.id + "/delete",
                            {},
                            "Delete document?",
                          )
                        }
                      >
                        Delete
                      </button>
                    </div>
                  )}
                </details>
              ))}
      </article>
    );
  if (tab === "Evaluation")
    return (
      <article>
        <h2>Offline diagnostic benchmark</h2>
        <p>Isolated fixture replay · Detection, ranking and retrieval</p>
        {edit && (
          <button disabled={busy} onClick={() => run("evaluate")}>
            Run benchmark
          </button>
        )}
        {d.runs.map((r: Row) => (
          <div className="item" key={r.id}>
            {clock(r.ts)}　{exportData(r)}
            <pre>{JSON.stringify(r, null, 2)}</pre>
          </div>
        ))}
      </article>
    );
  const filtered = items.filter(
    (x) =>
      matches(x) &&
      (!filter || x.severity === filter) &&
      (tab !== "Reports" || ["Resolved", "Stopped"].includes(x.status)) &&
      (tab !== "Recovery" || x.causes?.length),
  );
  return (
    <article>
      <div className="row">
        {search(["High", "Critical", "Medium"])}
        <button onClick={() => sort(!reverse)}>
          {reverse ? "Oldest first" : "Newest first"}
        </button>
      </div>
      {!filtered.length && empty}
      {(reverse ? filtered.reverse() : filtered)
        .slice(page * 10, page * 10 + 10)
        .map((x) => (
          <div className="item line" key={x.id}>
            <Link to={"/Investigation/" + x.id}>
              {x.service} · {x.id}
              <small>
                {new Date(x.ts * 1000).toLocaleString()} ·{" "}
                {Math.round((x.end || Date.now() / 1000) - x.ts)} s
              </small>
              {x.causes?.[0]?.action}
            </Link>
            <Badge label={x.severity} />
            <Badge label={x.status} />
            {tab === "Reports" ? (
              downloads(x)
            ) : (
              <Link to={"/Investigation/" + x.id}>Review →</Link>
            )}
          </div>
        ))}
      <div className="row">
        <button disabled={!page} onClick={() => paginate(page - 1)}>
          Previous
        </button>
        {page + 1}
        <button
          disabled={filtered.length <= (page + 1) * 10}
          onClick={() => paginate(page + 1)}
        >
          Next
        </button>
      </div>
    </article>
  );
}
class Boundary extends Component<{ children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <button onClick={() => location.reload()}>Reload console</button>
    ) : (
      this.props.children
    );
  }
}
createRoot(document.getElementById("root")!).render(
  <Boundary>
    <QueryClientProvider client={client}>
      <HashRouter>
        <App />
      </HashRouter>
    </QueryClientProvider>
  </Boundary>,
);
