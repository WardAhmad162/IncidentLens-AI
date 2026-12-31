import { useState } from "react";
import type { Incident, Report } from "./main";

export type Upload = { format: "json" | "csv"; content: string };
async function send<T>(route: string, data: Upload): Promise<T> {
  const body = JSON.stringify(data);
  if (new Blob([body]).size > 100000)
    throw Error("Request exceeds 100,000 bytes after JSON encoding.");
  const r = await fetch("/api/" + route, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    signal: AbortSignal.timeout(15000),
  });
  const result = await r.json();
  if (!r.ok)
    throw Error(
      typeof result.detail === "string" ? result.detail : "Invalid incident.",
    );
  return result;
}
export function ImportPanel({
  apply,
  close,
}: {
  apply: (i: Incident, r: Report, data: Upload) => void;
  close: () => void;
}) {
  const [data, set] = useState<Upload>({ format: "json", content: "" });
  const [preview, show] = useState<Incident>();
  const [error, warn] = useState("");
  const [busy, wait] = useState(false);
  function replace(next: Upload) {
    set(next);
    show(undefined);
    warn("");
  }
  async function run(action: () => Promise<void>) {
    wait(true);
    warn("");
    try {
      await action();
    } catch (e) {
      warn(e instanceof Error ? e.message : "Import failed.");
    } finally {
      wait(false);
    }
  }
  return (
    <section className="importer">
      <h2>
        Import incident <small>Local only</small>
      </h2>
      <p>
        JSON array or CSV · 1–100 events · 800 characters per message · 100 KB
        request limit. Use ISO timestamps with a time zone. No provider calls.
      </p>
      <div className="controls">
        <a download href="/rotation.csv">
          Download example CSV
        </a>
        <button
          disabled={busy}
          onClick={() =>
            run(async () => {
              const r = await fetch("/rotation.csv");
              if (!r.ok) throw Error("Example unavailable");
              replace({ format: "csv", content: await r.text() });
            })
          }
        >
          Load example
        </button>
        <input
          aria-label="Incident file"
          type="file"
          accept=".json,.csv"
          disabled={busy}
          onChange={(e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (!file) return;
            replace({ format: "json", content: "" });
            run(async () => {
              if (!/\.(json|csv)$/i.test(file.name) || file.size > 100000)
                throw Error("Choose JSON or CSV up to 100 KB.");
              replace({
                format: file.name.toLowerCase().endsWith(".csv")
                  ? "csv"
                  : "json",
                content: new TextDecoder("utf-8", { fatal: true }).decode(
                  await file.arrayBuffer(),
                ),
              });
            });
          }}
        />
      </div>
      <textarea
        aria-label="Incident content"
        placeholder="Paste JSON or choose a file above"
        disabled={busy}
        value={data.content}
        onChange={(e) => replace({ ...data, content: e.target.value })}
      />
      <div className="controls">
        <select
          disabled={busy}
          aria-label="Format"
          value={data.format}
          onChange={(e) =>
            replace({
              format: e.target.value as Upload["format"],
              content: data.content,
            })
          }
        >
          <option value="json">JSON</option>
          <option value="csv">CSV</option>
        </select>
        {preview ? (
          <button
            className="primary"
            disabled={busy}
            onClick={() =>
              run(async () => {
                const result = await send<Report & { incident: Incident }>(
                  "analyze/custom",
                  data,
                );
                apply(result.incident, result, data);
              })
            }
          >
            Analyze locally
          </button>
        ) : (
          <button
            className="primary"
            disabled={busy || !data.content}
            onClick={() =>
              run(async () => show(await send<Incident>("preview", data)))
            }
          >
            Preview events
          </button>
        )}
        <button disabled={busy} onClick={close}>
          Cancel
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {preview && (
        <p role="status">
          {preview.events.length} events · {preview.service} ·{" "}
          {preview.events[0].timestamp} → {preview.events.at(-1)?.timestamp}
        </p>
      )}
    </section>
  );
}
