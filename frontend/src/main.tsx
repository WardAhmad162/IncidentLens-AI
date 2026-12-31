import { confidence, explain, comparison, download } from "./review";
import { ImportPanel, type Upload } from "./Import";
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Brief = { id: string; title: string };
type Signal = {
  timestamp: string;
  id: string;
  service: string;
  kind: string;
  severity: string;
  message: string;
};
export type Incident = Brief & {
  service: string;
  description: string;
  events: Signal[];
};
export type Report = {
  mode: string;
  status: string;
  elapsed_ms: number;
  warnings: string[];
  providers: Record<string, string>;
  steps: string[];
  sources: (Brief & { url: string; excerpt: string })[];
  curated: string;
  hypotheses: {
    title: string;
    supporting_event_ids: string[];
    contradicting_event_ids: string[];
    missing_evidence: string;
    source_ids: string[];
  }[];
};

async function api<T>(path: string, body?: object): Promise<T> {
  const r = await fetch("/api/" + path, {
    signal: AbortSignal.timeout(35000),
    ...(body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {}),
  });
  if (!r.ok) throw Error();
  return r.json();
}
function App() {
  const [editing, edit] = useState(false);
  const [list, setList] = useState<Brief[]>([]),
    [incident, setIncident] = useState<Incident>();
  const [report, setReport] = useState<Report>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(false);
  const [filter, setFilter] = useState(""),
    [focus, setFocus] = useState(""),
    [checks, setChecks] = useState<number[]>([]);
  const [original, save] = useState<Report>();
  const [upload, store] = useState<Upload>();
  const [excluded, exclude] = useState("");
  const [failure, fail] = useState(false);
  const release = incident && comparison(incident, excluded);
  async function simulate(id: string) {
    if (!incident || !original) return;
    setBusy(true);
    fail(false);
    try {
      const updated = id
        ? await api<Report>(
            upload
              ? "analyze/custom?exclude=" + id
              : "scenarios/" + incident.id + "/sensitivity?exclude=" + id,
            upload,
          )
        : original;
      setReport(updated);
      exclude(id);
      setFocus("");
      setChecks([]);
      setFilter("");
    } catch {
      fail(true);
    } finally {
      setBusy(false);
    }
  }
  async function load(id: string, live = false) {
    setBusy(true);
    setError(false);
    setReport(undefined);
    save(undefined);
    store(undefined);
    exclude("");
    fail(false);
    setFilter("");
    setFocus("");
    setChecks([]);
    try {
      if (!list.length) setList(await api<Brief[]>("scenarios"));
      setIncident(await api<Incident>("scenarios/" + id));
      const result = await api<Report>("analyze", { scenario_id: id, live });
      setReport(result);
      save(result);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void load("deploy");
  }, []);
  function chips(ids: string[]) {
    return ids.map((id) => (
      <button
        className="chip"
        key={id}
        onClick={() => {
          setFilter("");
          setFocus(id);
          requestAnimationFrame(() =>
            document.getElementById(id)?.scrollIntoView({ block: "nearest" }),
          );
        }}
      >
        {id}
      </button>
    ));
  }
  const events =
    incident?.events.filter(
      (e) => !filter || [e.service, e.severity].includes(filter),
    ) || [];
  const custom = incident?.id === "custom";
  const severity = custom
    ? ["critical", "error", "warning", "info", "unknown"].find((x) =>
        incident.events.some((e) => e.severity === x),
      )
    : incident?.events.find((e) => e.kind === "alert")?.severity;
  return (
    <>
      <header>
        <strong>
          <i>◎</i> IncidentLens <em>AI</em>
        </strong>
        <span>Team Navy</span>
        <small>{custom ? "Imported · Local only" : "Synthetic demo"}</small>
      </header>
      <main>
        <div className="row">
          <div>
            <label>MIDNIGHT DEPLOY　/　INCIDENT REVIEW</label>
            <h1>{incident?.title || "Incident triage"}</h1>
          </div>
          <div
            className="controls"
            hidden={editing}
            style={editing ? { display: "none" } : undefined}
          >
            <button disabled={busy} onClick={() => edit(true)}>
              Import incident
            </button>
            <select
              aria-label="Scenario"
              disabled={busy}
              value={incident?.id || ""}
              onChange={(e) => load(e.target.value)}
            >
              {custom && <option value="custom">Imported incident</option>}
              {list.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.title}
                </option>
              ))}
            </select>
            <button
              className="primary"
              hidden={custom}
              disabled={busy || !incident || custom}
              onClick={() => load(incident!.id, true)}
            >
              {busy ? "Analyzing…" : "✦  Analyze live"}
            </button>
          </div>
        </div>
        {error && (
          <p role="alert">
            Could not load analysis. Check API connection.{" "}
            <button onClick={() => load(incident?.id || "deploy")}>
              Retry demo
            </button>
          </p>
        )}
        {editing && (
          <ImportPanel
            close={() => edit(false)}
            apply={(i, r, data) => {
              save(r);
              store(data);
              exclude("");
              fail(false);
              setIncident(i);
              setReport(r);
              setChecks([]);
              setFocus("");
              setFilter("");
              setError(false);
              edit(false);
            }}
          />
        )}
        {!editing && incident && (
          <>
            <div className="stats">
              {[
                ["Severity", severity],
                ["Service", incident.service],
                ["Observed impact", incident.description],
                ["Analysis", report?.mode || "—"],
              ].map(([key, value]) => (
                <div key={key}>
                  <label>{key}</label>
                  <b className={key === "Severity" ? severity : ""}>{value}</b>
                </div>
              ))}
            </div>
            {report && (
              <div className="tools">
                {report.mode !== "Nebius live" && (
                  <>
                    <strong>What if?</strong>
                    <select
                      aria-label="Exclude evidence"
                      disabled={busy}
                      value={excluded}
                      onChange={(e) => simulate(e.target.value)}
                    >
                      <option value="">All evidence</option>
                      {incident.events.map((e) => (
                        <option key={e.id} value={e.id}>
                          Exclude {e.id} · {e.kind}
                        </option>
                      ))}
                    </select>
                    {excluded && (
                      <button disabled={busy} onClick={() => simulate("")}>
                        Restore all
                      </button>
                    )}
                  </>
                )}
                <button
                  className="export"
                  disabled={busy}
                  onClick={() => download(incident, report, excluded, checks)}
                >
                  Export Markdown ↓
                </button>
              </div>
            )}
            {failure && (
              <p role="alert">
                Could not recalculate. Previous results retained.
              </p>
            )}
            {excluded && original && report && (
              <div role="status" className="delta">
                Excluding {excluded} · Original observations retained. Leading
                finding before and after
                {[original, report].map((r, i) => (
                  <div key={i}>
                    {i ? "Revised" : "Baseline"} ·{" "}
                    {r.hypotheses[0]
                      ? r.hypotheses[0].title +
                        " / " +
                        confidence(r.hypotheses[0]) +
                        " confidence"
                      : "Insufficient evidence"}
                  </div>
                ))}
              </div>
            )}
            {release && report && (
              <div className="insight">
                <strong>Release comparison</strong>
                {chips([release.change.id])}
                <span>
                  {release.change.service} · Error or critical observations
                  within 5 min
                </span>
                <b>Before · {release.before}</b>
                <b>After · {release.after}</b>
                <span>First error · {release.delay}</span>
                {release.first && chips([release.first.id])}
              </div>
            )}
            {report?.warnings.map((w) => (
              <p role="alert" key={w}>
                {w}
              </p>
            ))}
            <div className="grid">
              <section>
                <h2>
                  <em>◎</em> Evidence timeline <small>UTC</small>
                </h2>
                <select
                  aria-label="Filter evidence"
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                >
                  <option value="">
                    All signals ({incident.events.length})
                  </option>
                  {[
                    ...new Set(
                      incident.events.flatMap((e) => [e.service, e.severity]),
                    ),
                  ].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
                {events.map((e) => (
                  <article
                    key={e.id}
                    id={e.id}
                    className={
                      excluded === e.id
                        ? "excluded"
                        : focus === e.id
                          ? "focus"
                          : ""
                    }
                  >
                    <code>
                      {e.id}　{custom ? e.timestamp : e.timestamp.slice(11, 19)}
                      　<span className={e.severity}>{e.kind}</span>
                    </code>
                    <div>{e.message}</div>
                    <sub>
                      {e.service}
                      {excluded === e.id ? " · EXCLUDED" : ""}
                    </sub>
                  </article>
                ))}
              </section>
              <section>
                <h2>
                  <em>◇</em> Ranked hypotheses
                </h2>
                {report && !report.hypotheses.length && (
                  <p>
                    Insufficient evidence to rank a cause. Missing traces and
                    change history.
                  </p>
                )}
                {report?.hypotheses.map((h, i) => (
                  <aside key={i}>
                    <label>
                      0{i + 1}　/　
                      {confidence(h)} confidence
                    </label>
                    <h3>{h.title}</h3>
                    <p>{explain(h)}</p>
                    <details>
                      <summary>Why this finding?</summary>
                      <p>
                        {custom
                          ? "Local rules group matching signals within five minutes on one service."
                          : report.mode === "Nebius live"
                            ? "The model selected these observations. Verify their relevance."
                            : "This example uses authored evidence links."}
                      </p>
                      {incident.events
                        .filter(
                          (e) =>
                            h.supporting_event_ids.includes(e.id) ||
                            h.contradicting_event_ids.includes(e.id),
                        )
                        .map((e) => (
                          <p key={e.id}>
                            <b>
                              {h.supporting_event_ids.includes(e.id)
                                ? "Supports"
                                : "Challenges"}{" "}
                              · {e.id}
                            </b>{" "}
                            {e.message}
                          </p>
                        ))}
                    </details>
                    <p>Supporting facts {chips(h.supporting_event_ids)}</p>
                    <p>
                      Counterevidence{" "}
                      {h.contradicting_event_ids.length
                        ? chips(h.contradicting_event_ids)
                        : "· None cited"}
                    </p>
                    <div className="note">Missing · {h.missing_evidence}</div>
                    {h.source_ids.map((id) => (
                      <a key={id} href={"#" + id}>
                        {id}
                      </a>
                    ))}
                  </aside>
                ))}
                <p>
                  Confidence reflects citation count and conflicts. Causality
                  remains unconfirmed.
                </p>
              </section>
              <section>
                <h2>
                  <em>✓</em> Verification
                </h2>
                <p>
                  Read-only guidance · {checks.length}/{report?.steps.length}{" "}
                  reviewed
                </p>
                {report?.steps.map((s, i) => (
                  <label className="step" key={s}>
                    <input
                      type="checkbox"
                      checked={checks.includes(i)}
                      onChange={(e) =>
                        setChecks(
                          e.target.checked
                            ? [...checks, i]
                            : checks.filter((n) => n !== i),
                        )
                      }
                    />
                    {s}
                  </label>
                ))}
                {!custom && <h2>References</h2>}
                {report &&
                  !custom &&
                  (report.sources.length ? (
                    report.sources.map((s) => (
                      <div key={s.id} id={s.id}>
                        <a href={s.url} target="_blank" rel="noreferrer">
                          {s.id} · {s.title} →
                        </a>
                        <p>{s.excerpt}</p>
                      </div>
                    ))
                  ) : (
                    <a href={report.curated} target="_blank" rel="noreferrer">
                      Curated · {new URL(report.curated).hostname} →
                    </a>
                  ))}
                {!custom && <p>Documentation guides checks only.</p>}
                {report && (
                  <footer>
                    {Object.entries(report.providers).map(([k, v]) => (
                      <div key={k}>
                        {k} · {v.replaceAll("_", " ")}
                      </div>
                    ))}
                    {report.status} · {report.elapsed_ms} ms
                  </footer>
                )}
                <button
                  disabled={busy}
                  onClick={() => load(custom ? "deploy" : incident.id)}
                >
                  Reset to demo
                </button>
              </section>
            </div>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
