import { useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useQuery } from "@tanstack/react-query";
import { Badge, clock, type Row } from "./dashboard";

export function Operations({
  api,
  edit,
}: {
  api: (path: string, body?: Row) => Promise<Row>;
  edit: boolean;
}) {
  const [probe, setProbe] = useState<Row | null>(null);
  const [metric, select] = useState("p95");
  const [pending, setPending] = useState("");
  const [message, setMessage] = useState("");
  const { data, error, refetch } = useQuery({
    queryKey: ["operations"],
    queryFn: () => api("operations"),
    refetchInterval: 5000,
    retry: 1,
  });
  if (!data)
    return (
      <article>
        {error
          ? "Monitor unavailable. Check your sign-in and connection."
          : "Reading live telemetry…"}
      </article>
    );
  const h: Row[] = data.history;
  const last = h[0];
  if (!last) return <article>Waiting for the first runtime sample</article>;
  const model = last.model;
  const stale = Date.now() / 1000 - last.ts > 35 || !!error;
  const open = data.cases.filter((c: Row) => c.status === "Open");
  const labels: Record<string, string> = {
    p95: "HTTP p95 · ms",
    volume: "Requests",
    errors: "5xx errors",
    cpu: "CPU · %",
    rss: "Memory · MiB",
    disk: "Disk · %",
    db: "DB ping · ms",
  };
  async function testRequest() {
    setPending("probe");
    const start = performance.now();
    try {
      const result = await api("operations/check");
      setProbe({ ...result, ms: (performance.now() - start).toFixed(1) });
      await refetch();
    } catch {
      setProbe({ error: true });
    } finally {
      setPending("");
    }
  }
  async function analyze(id: string) {
    setPending(id);
    setMessage("");
    try {
      await api("operations/" + id + "/investigate", {});
      await refetch();
    } catch (e) {
      setMessage(String(e));
    } finally {
      setPending("");
    }
  }
  return (
    <>
      <div className="line mb-4">
        <div className="row">
          <Badge
            label={
              stale
                ? "Stale"
                : last.startup
                  ? "Starting"
                  : last.bad
                    ? "Degraded"
                    : "Healthy"
            }
          />
          Sentinel runtime · {clock(last.ts)} · ~10 s samples
        </div>
        <small>
          {data.storage} · {data.slack ? "Slack configured" : "In-app alerts"} ·{" "}
          {open.length} open
        </small>
      </div>
      <article className="line">
        <div>
          <h2>Live request check</h2>
          {!probe ? (
            <small>
              Send an authenticated request to this server and read the latest
              sample from the database.
            </small>
          ) : probe.error ? (
            <p>Check failed. Verify the service and your session.</p>
          ) : (
            <>
              <small>
                HTTP 200 · {probe.ms} ms round trip · {probe.db_ms} ms database
                read · {clock(probe.ts)}
              </small>
              <code>Request ID · {probe.trace}</code>
            </>
          )}
        </div>
        <button className="primary" disabled={!!pending} onClick={testRequest}>
          Test live request
        </button>
      </article>
      <div className="cards">
        {[
          ["Process CPU", last.cpu + "%", "100% = one logical core"],
          ["Resident memory", last.rss + " MiB", "Process RSS"],
          ["Filesystem", last.disk + "%", "Temporary storage volume"],
          [
            "HTTP p95",
            last.p95 === null ? "—" : last.p95 + " ms",
            last.volume + " requests · " + last.errors + " server errors",
          ],
        ].map(([label, value, hint]) => (
          <article key={label}>
            <small>{label}</small>
            <strong>{value}</strong>
            <small>{hint}</small>
          </article>
        ))}
      </div>
      <div className="split">
        <article>
          <div className="line">
            <h2>Runtime history</h2>
            <select
              aria-label="Runtime metric"
              value={metric}
              onChange={(e) => select(e.target.value)}
            >
              {Object.entries(labels).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </div>
          <ResponsiveContainer width="100%" height={215}>
            <AreaChart
              data={[...h].reverse().map((x) => ({ ...x, time: clock(x.ts) }))}
              margin={{ top: 20, right: 12, left: -12 }}
            >
              <CartesianGrid vertical={false} stroke="#252b38" />
              <XAxis dataKey="time" minTickGap={46} />
              <YAxis domain={[0, "auto"]} />
              <Tooltip
                contentStyle={{ background: "#151a24", borderColor: "#252b38" }}
              />
              <Area
                isAnimationActive={false}
                dataKey={metric}
                name={labels[metric]}
                dot={h.length < 2}
                stroke="#5688ff"
                fill="#5688ff25"
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
          <small>
            Incoming HTTP requests include dashboard refreshes and health
            checks. Times cover server processing through response headers.
          </small>
        </article>
        <article>
          <h2>Local anomaly detection</h2>
          <strong>
            {model ? model.score + " distance" : "Learning baseline"}
          </strong>
          <p>
            {model
              ? "3 nearest neighbors · " +
                model.trained +
                " clean samples · highest signed deviation: " +
                model.driver
              : "Collecting 18 clean samples (about 3 minutes). Fixed thresholds are active now."}
          </p>
          <div className="signal">{last.signal}</div>
          <small>Database round trip · {last.db} ms</small>
          <small>
            {data.provider === "offline"
              ? "Generative AI off · local detection active"
              : "AI summaries · " + data.provider}
          </small>
        </article>
      </div>
      <article>
        <div className="line">
          <h2>External HTTPS checks</h2>
          <small>
            Every ~{data.interval} s · {data.latency} ms budget
          </small>
        </div>
        {!data.targets.length && (
          <p>
            No external endpoints configured. Set MONITOR_TARGETS in the server
            environment to monitor your own HTTPS health endpoints.
          </p>
        )}
        {data.targets.map((name: string) => {
          const checks = data.checks.flatMap((b: Row) =>
            b.checks.filter((c: Row) => c.name === name),
          );
          const x = checks[0];
          return (
            <div key={name} className="item">
              <div className="line">
                <b>{name}</b>
                {x && (
                  <code>
                    {x.signal} · {x.ms} ms · {clock(x.ts)}
                  </code>
                )}
                <Badge
                  label={
                    !x
                      ? "Waiting"
                      : Date.now() / 1000 - x.ts > data.interval * 2 + 20
                        ? "Stale"
                        : x.bad
                          ? "Degraded"
                          : "Healthy"
                  }
                />
              </div>
              <div className="strip">
                {checks.reverse().map((c: Row) => (
                  <span
                    className={c.bad ? "red" : ""}
                    title={
                      clock(c.ts) + " · " + c.signal + " · " + c.ms + " ms"
                    }
                    key={c.trace}
                  />
                ))}
              </div>
            </div>
          );
        })}
      </article>
      <article>
        <h2>Live incidents</h2>
        <p>
          Two consecutive failures open an incident. Two healthy observations
          verify recovery. This monitor has read-only access to your services.
        </p>
        {!data.cases.length && <small>No incidents recorded.</small>}
        {message && <p>{message}</p>}
        {data.cases.map((c: Row) => (
          <details key={c.id}>
            <summary>
              {c.name} · {c.status} · {new Date(c.ts * 1000).toLocaleString()} ·{" "}
              {c.evidence[1].signal}
            </summary>
            <p>{c.finding}</p>
            {c.analysis && (
              <div className="signal">
                {c.analysis.summary || c.analysis.error}
                {c.analysis.hypothesis && (
                  <>
                    <p>Hypothesis · {c.analysis.hypothesis}</p>
                    <p>Next check · {c.analysis.next_check}</p>
                  </>
                )}
                <small>
                  {c.analysis.provider} · {c.analysis.trace}
                </small>
              </div>
            )}
            {edit && data.provider !== "offline" && !c.analysis?.summary && (
              <button disabled={!!pending} onClick={() => analyze(c.id)}>
                {pending === c.id
                  ? "Analyzing…"
                  : "Analyze evidence with " + data.provider}
              </button>
            )}
            <pre>
              {JSON.stringify(
                { detection: c.evidence, recovery: c.verification },
                null,
                2,
              )}
            </pre>
          </details>
        ))}
      </article>
      <article>
        <h2>Incoming requests</h2>
        {data.logs.map((e: Row) => (
          <details key={e.trace}>
            <summary>
              <code>
                {clock(e.ts)}　{e.code}　{e.method} {e.route}　{e.ms} ms
              </code>
            </summary>
            <small>Request ID · {e.trace}</small>
          </details>
        ))}
      </article>
    </>
  );
}
