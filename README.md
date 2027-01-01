# IncidentLens AI · Team Navy
**Hack The New Year 2027 / Midnight Deploy / Round 3**

IncidentLens helps on-call engineers trace a plausible explanation back to observed events and choose a safe first check. When a change and several alerts arrive together, it separates matching observations from conflicting signals and highlights missing information. Operators make every decision.

[Offline demo MP4](docs/demo.mp4) · [Final presentation](docs/Round-3.pptx) · [Demo script and handoff](docs/final.md) · [Evaluation](docs/final-evaluation.md) · [Example data](frontend/public/rotation.csv)

> **Integration status (hackathon):** We implemented the Nebius Token Factory and Tavily adapters, but could not complete live integration during the hackathon. Nebius account activation was blocked at billing/promo-code setup, and Tavily live search returned an access error (HTTP 403). Team Navy contacted the organizers to request assistance with both integrations; these issues remained unresolved at the time of submission preparation. For Round 2, the organizers confirmed that a demo or alternative could be used while Nebius access was pending. We therefore provide a working local, evidence-based analysis and explicitly labeled fallback demonstration. Neither provider is represented as successfully operating live; the planned integration and limitations are documented below.

![Imported certificate incident](docs/rotation.png)

## Start locally
Use Python 3.12 and Node 24. Run from the project root. Dependencies are pinned in requirements.txt and frontend/package-lock.json. No credentials are needed for the demo.

Linux / macOS, terminal 1
~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn backend.app.main:app --port 8100 --no-access-log
~~~
Windows PowerShell, terminal 1
~~~powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8100 --no-access-log
~~~
Terminal 2 on either platform
~~~sh
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend run dev -- --host 127.0.0.1
~~~
Open http://127.0.0.1:5173 and keep both terminals running. Check http://127.0.0.1:8100/health and http://127.0.0.1:5173/api/scenarios if the UI cannot load. Vite proxies /api to FastAPI. A static production build requires equivalent routing. Keep this unauthenticated prototype on loopback.

Optional browser checks, terminal 3 with Python 3 on PATH (Windows can substitute py -3.12 for python)
~~~sh
python -m pip install playwright
python -m playwright install chromium
python docs/smoke.py
python docs/import_smoke.py
python docs/sensitivity_smoke.py
~~~

## Two-minute walkthrough
1. **0:00–0:15** Open Checkout outage. Inspect the seven seconds between the hostname change and DNS error.
2. **0:15–0:45** Choose Import incident → Load example → Preview events. The five rows include two time zones and two services. Click Analyze locally.
3. **0:45–1:15** Filter critical alerts. Click E02 to clear the filter and inspect the TLS failure. E01, E02 and E04 support the identity hypothesis. E05 weakens it. The unrelated database event E03 contributes nothing. Review the replica check.
4. **1:15–1:40** Import the JSON below. A single error yields no ranked cause. Reset to demo to return to the fixtures.
5. **1:40–2:00** Show provider states and the citation checks in backend/app/main.py. Keep the offline demo disconnected from providers.

~~~json
[{"timestamp":"2027-01-01T00:00:00Z","service":"web","kind":"alert","severity":"error","message":"HTTP 500"}]
~~~

## Input and analysis contract
POST /api/preview and /api/analyze/custom accept an object with format (json or csv) and content (UTF-8 text). JSON content is an array or an object containing only events. CSV needs the five field names above. Optional id is replaced after stable UTC sorting. Use ISO timestamps with seconds and Z or a numeric offset. Services accept 1–64 ASCII letters, digits and . _ : - . Kinds are log, alert, metric, deploy and runbook. Severities are info, warning, error, critical and unknown. Limits are 1–100 events, 800 characters per message and 100,000 bytes for the entire encoded request. Errors reject the batch.

~~~mermaid
flowchart LR
  UI[React + Vite] -->|CSV or JSON| N[FastAPI normalization]
  N --> R[Same-service time windows]
  R --> V[Citation validation]
  UI -->|Scenario ID| F[Synthetic fixtures]
  F --> D[Authored answers]
  F -->|Optional generic query| T[Tavily official hosts]
  F -->|Optional synthetic events| B[Nebius JSON]
  T -->|Filtered sources if available| B
  B --> V
  V -->|Invalid model output| D
  D --> V
  V -->|Valid report| UI
~~~

- **Rule-based analysis** runs only on the local backend. No provider request, database, raw upload storage or remediation. Use authorized synthetic or sanitized data. The server sees the text. Avoid secrets. Within five minutes of a symptom on the same service, rules seek authentication/TLS or DNS/connectivity clusters, delays with saturation, or errors after a deployment. Each needs corroboration. At most three findings are ranked by supporting IDs minus conflicting observations. Up to eight IDs per side are displayed. Runbook text cannot trigger a finding.
- **Deterministic fixture demo** uses three authored cases. POST /api/analyze accepts scenario_id (deploy, queue, sparse) and optional live flag. GET /api/scenarios/{key} returns evidence.
- **Nebius live** requires a successful validated inference. Analyze live is available only for fixtures. The sparse case skips inference. Unknown IDs, overlapping and duplicate citations or malformed JSON cause explicit fallback. Moderate confidence needs at least three distinct supporting IDs and no conflict. Otherwise confidence is low. Neither label is a probability. Rules can miss unfamiliar terminology, confuse coincident changes or count repeated messages. ID checks cannot prove semantic relevance.

## Optional integrations and limits
Copy .env.example to .env at the root without replacing existing values. Configure NEBIUS_API_KEY and an account-supported JSON-capable NEBIUS_MODEL privately. Keep NEBIUS_BASE_URL at https://api.tokenfactory.nebius.com/v1/ and restart FastAPI. The adapter requests structured chat completions from Token Factory with synthetic evidence and untrusted retrieved context. Tavily uses rate-limited keyless search or optional TAVILY_API_KEY. It sends fixed generic queries, filters HTTPS results to the selected official host and labels curated fallback links. Live calls may consume credits. Obtain team authorization first. Never put credentials in VITE_ variables.

In the final check Nebius was unconfigured and Tavily access was blocked. No live quality or latency is established. Before judging, confirm provider rules and test authorized access, verifying model, elapsed time, cited IDs and returned links. [Nebius](https://docs.tokenfactory.nebius.com/quickstart) · [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) · [Keyless](https://docs.tavily.com/documentation/keyless)

[Round 2 PDF](docs/Round-2.pdf) · [Round 2 slides](docs/IncidentLens-AI-Round-2.pptx) · [Previous evaluation](docs/evaluation.md)

## Evidence sensitivity
[Engineering prompt and implementation plan](docs/engineering-prompt.md) · [Sensitivity screenshot](docs/sensitivity.png)

Import the rotation example, then exclude E05 in **What if?**. The server reruns local rules on the original upload minus that observation, preserving IDs. Confidence changes from low to moderate only because a conflict disappeared. Restore all before making decisions. A missing signal cannot establish causality.

Select one exclusion at a time. Fixture mode rescores surviving authored candidates by support minus conflicts. Live model reports do not offer this control. Original facts remain visible in the timeline and summary. The latest active deployment sets the comparison anchor for that service. Counts cover non-runbook observations within five minutes on either side, stopping at the previous release. They are neither traffic rates nor proof of impact. Missing coverage appears explicitly.

Expand **Why this finding?** to inspect the evidence. Export Markdown saves a local review of the selected state. It omits raw log bodies but includes service names and timestamps. Review the file before sharing. Changes to the analysis reset checklist marks.
