import type { Incident, Report } from "./main";
type Finding = Report["hypotheses"][number];
export function confidence(h: Finding) {
  return h.supporting_event_ids.length >= 3 && !h.contradicting_event_ids.length
    ? "Moderate"
    : "Low";
}
export function explain(h: Finding) {
  const s = h.supporting_event_ids.length,
    c = h.contradicting_event_ids.length;
  return (
    s +
    " supporting, " +
    c +
    " conflicting. " +
    (c
      ? "Conflicts limit confidence."
      : s < 3
        ? "Fewer than three supporting signals."
        : "Three or more signals agree without a cited conflict.")
  );
}
export function comparison(incident: Incident, excluded: string) {
  const events = incident.events.filter((e) => e.id !== excluded);
  const change = events.filter((e) => e.kind === "deploy").at(-1);
  if (!change) return;
  const same = events.filter((e) => e.service === change.service);
  const pos = same.indexOf(change);
  const delta = (e: typeof change) =>
    (Date.parse(e.timestamp) - Date.parse(change.timestamp)) / 1000;
  const before = same.slice(0, pos);
  const last = before.map((e) => e.kind).lastIndexOf("deploy");
  const observable = (e: typeof change) =>
    e.kind !== "runbook" && Math.abs(delta(e)) <= 300;
  const previous = before.slice(last + 1).filter(observable);
  const after = same.slice(pos + 1).filter(observable);
  const errors = (rows: typeof same) =>
    rows.filter((e) => ["error", "critical"].includes(e.severity));
  const counts = (rows: typeof same) =>
    rows.length
      ? errors(rows).length + " of " + rows.length
      : "No observations";
  const first = errors(after)[0];
  return {
    change,
    first,
    before: counts(previous),
    after: counts(after),
    delay: first ? delta(first) + " seconds" : "No observed error",
  };
}
export function download(
  incident: Incident,
  r: Report,
  excluded: string,
  checks: number[],
) {
  const c = comparison(incident, excluded);
  const lines = [
    "# IncidentLens AI | Incident review",
    new Date().toISOString(),
    incident.title,
    r.mode + " / " + r.status,
    "Excluded evidence: " + (excluded || "none"),
    ...r.warnings,
    ...Object.entries(r.providers).map(([k, v]) => k + " / " + v),
    "## Release comparison",
    c
      ? c.change.id +
        " · " +
        c.change.service +
        " · errors or critical within 5 min · before " +
        c.before +
        " · after " +
        c.after +
        " · " +
        c.delay
      : "No active deployment",
    "## Findings",
  ];
  if (!r.hypotheses.length) lines.push("Insufficient evidence");
  r.hypotheses.forEach((h, i) =>
    lines.push(
      "### " + (i + 1) + ". " + h.title,
      confidence(h) + " confidence · " + explain(h),
      "Support: " + h.supporting_event_ids.join(", "),
      "Conflicts: " + (h.contradicting_event_ids.join(", ") || "None cited"),
      h.missing_evidence,
    ),
  );
  lines.push(
    "## Human verification",
    ...r.steps.map(
      (s, i) => "- [" + (checks.includes(i) ? "x" : " ") + "] " + s,
    ),
    "## Active evidence · log messages omitted",
    ...incident.events
      .filter((e) => e.id !== excluded)
      .map((e) =>
        [e.id, e.timestamp, e.service, e.kind, e.severity].join(" · "),
      ),
    "## References",
    ...r.sources.map((s) => s.id + " " + s.url),
  );
  if (!r.sources.length && r.curated) lines.push("Curated: " + r.curated);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([lines.join("\n\n")], { type: "text/markdown" }),
  );
  a.download = "IncidentLens-review.md";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
