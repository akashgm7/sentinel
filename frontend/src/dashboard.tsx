import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { useState } from "react";
import {
  Server,
  Activity,
  TriangleAlert,
  Timer,
  ArrowUpRight,
} from "lucide-react";
import { Link } from "react-router-dom";
export type Row = Record<string, any>;
export const clock = (n: number) =>
  new Date(n * 1000).toLocaleTimeString("en-GB");
export function percentile(v: number[], p: number) {
  return (
    [...v].sort((a, b) => a - b)[Math.max(0, Math.ceil(v.length * p) - 1)] || 0
  );
}
export function Badge({ label }: { label: string }) {
  return (
    <span className={"badge " + label}>
      <i />
      {label}
    </span>
  );
}
export function Dashboard({
  data,
  metrics = false,
}: {
  data: Row;
  metrics?: boolean;
}) {
  const [range, setRange] = useState(60),
    [service, setService] = useState(""),
    [key, setKey] = useState("Latency");
  const batches: Row[] = data.batches.slice(0, range).reverse();
  const series = batches.map((b) => {
    const logs: Row[] = b.logs.filter(
      (l: Row) => !service || service === l.service,
    );
    return {
      time: clock(b.ts),
      Latency: percentile(
        logs.map((l) => l.ms),
        0.95,
      ),
      Errors: (logs.filter((l) => l.code >= 400).length * 100) / logs.length,
      Requests: logs.length,
      logs,
    };
  });
  const logs = series.flatMap((b) => b.logs),
    values = logs.map((l) => l.ms),
    last = series.at(-1)!.logs;
  const active: Row[] = data.incidents.filter(
    (i: Row) => !["Stopped", "Resolved"].includes(i.status),
  );
  const mean = (v: number[]) =>
    v.length ? (v.reduce((a, b) => a + b, 0) / v.length).toFixed(1) : "—";
  const healthy = last.filter((l) => !l.bad).length;
  const cards = [
    [
      "Healthy services",
      healthy + " / " + last.length,
      Server,
      healthy === last.length ? "All operational" : "Degraded",
    ],
    [
      "Active incidents",
      active.length,
      TriangleAlert,
      active.filter((i) => i.severity === "Critical").length + " critical",
    ],
    [
      "Availability",
      (
        (1 - logs.filter((l) => l.code >= 400).length / logs.length) *
        100
      ).toFixed(2) + "%",
      Activity,
      logs.length + " requests",
    ],
    [
      "Avg. response",
      mean(values) + " ms",
      Timer,
      "P95 · " + percentile(values, 0.95) + " ms",
    ],
  ] as const;
  return (
    <>
      <div className="cards">
        {cards.map(([name, v, Icon, hint]) => (
          <article key={name}>
            <div className="line">
              {name}
              <Icon />
            </div>
            <strong>{v}</strong>
            <small>{hint}</small>
          </article>
        ))}
      </div>
      <div className={metrics ? "" : "split"}>
        <article>
          <div className="line">
            <h2>Request performance</h2>
            <select
              aria-label="Samples"
              value={range}
              onChange={(e) => setRange(+e.target.value)}
            >
              {[15, 30, 60].map((n) => (
                <option key={n} value={n}>
                  Last {n} probes
                </option>
              ))}
            </select>
          </div>
          <div className="row tabs">
            {["Latency", "Errors", "Requests"].map((k) => (
              <button
                key={k}
                className={key === k ? "selected" : ""}
                onClick={() => setKey(k)}
              >
                {k}
              </button>
            ))}
            <small>
              {key === "Latency"
                ? "P95 · ms"
                : key === "Errors"
                  ? "%"
                  : "count"}
            </small>
          </div>
          <ResponsiveContainer width="100%" height={204}>
            <AreaChart data={series} margin={{ left: -18, right: 10, top: 8 }}>
              <defs>
                <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                  <stop stopColor="#5688ff" stopOpacity=".35" />
                  <stop offset="100%" stopColor="#5688ff" stopOpacity=".02" />
                </linearGradient>
              </defs>
              <CartesianGrid
                vertical={false}
                stroke="#252b38"
                strokeDasharray="4 4"
              />
              <XAxis dataKey="time" minTickGap={40} tickMargin={10} />
              <YAxis axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: "#151a24", borderColor: "#252b38" }}
              />
              <Area
                isAnimationActive={false}
                type="monotone"
                dataKey={key}
                stroke="#5688ff"
                fill="url(#fill)"
                strokeWidth={2}
                dot={series.length === 1}
              />
            </AreaChart>
          </ResponsiveContainer>
        </article>
        {!metrics && (
          <article>
            <div className="line">
              <h2>Recent incidents</h2>
              <Link to="/Incidents">
                <ArrowUpRight />
              </Link>
            </div>
            {data.incidents.slice(0, 5).map((i: Row) => (
              <Link
                className="line item"
                key={i.id}
                to={"/Investigation/" + i.id}
              >
                <div>
                  {i.service}
                  <small>
                    {clock(i.ts)} · {i.severity}
                  </small>
                </div>
                <Badge label={i.status} />
              </Link>
            ))}
            {!data.incidents.length && (
              <div className="empty">
                <Activity />
                No incidents recorded
                <Link to="/Simulator">Open simulator →</Link>
              </div>
            )}
          </article>
        )}
      </div>
      <article>
        <div className="line">
          <h2>Infrastructure health</h2>
          {metrics ? (
            <select
              value={service}
              onChange={(e) => setService(e.target.value)}
            >
              <option value="">All services</option>
              {Object.keys(data.services).map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          ) : (
            <Link to="/Infrastructure">View map →</Link>
          )}
        </div>
        <div className="services">
          {last.map((l) => (
            <Link to={"/Logs/" + l.service} key={l.service}>
              <div className="line">
                <b>
                  <i className={l.bad ? "red" : ""} />
                  {l.service}
                </b>
                <code>{l.ms} ms</code>
              </div>
              <div className="strip">
                {series.slice(-30).map((b, j) => (
                  <span
                    key={j}
                    className={
                      b.logs.find((x) => x.service === l.service)?.bad
                        ? "red"
                        : ""
                    }
                  />
                ))}
              </div>
              {metrics && (
                <small>
                  CPU {l.cpu}% · RAM {l.memory}% · Pool {l.pool}% · Queue{" "}
                  {l.queue} · {l.version}
                </small>
              )}
            </Link>
          ))}
        </div>
      </article>
      <article className="row">
        P50 {percentile(values, 0.5)} ms · P99 {percentile(values, 0.99)} ms ·{" "}
        {series.length > 1
          ? (
              (logs.length - last.length) /
              (batches.at(-1)!.ts - batches[0].ts)
            ).toFixed(1)
          : "—"}{" "}
        req/s · MTTD {mean(data.incidents.map((i: Row) => i.ts - i.start))} s ·
        MTTR{" "}
        {mean(
          data.incidents
            .filter((i: Row) => i.status === "Resolved")
            .map((i: Row) => i.end - i.ts),
        )}{" "}
        s · {active.filter((i) => i.status === "Running").length} running · $
        {data.incidents
          .reduce((a: number, i: Row) => a + (i.model?.cost || 0), 0)
          .toFixed(4)}{" "}
        estimated
      </article>
      {metrics && (
        <small>
          HTTP timings measured in process. Resource counters simulated. Pool
          applies to PostgreSQL, queue to Notification.
        </small>
      )}
    </>
  );
}
