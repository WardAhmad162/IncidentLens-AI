# IncidentLens AI · Team Navy
Hack The New Year 2027 · Midnight Deploy

**Pitch** — At midnight a checkout release starts returning 503s. Is the database down, or did the new version lose its route to it? IncidentLens turns synthetic telemetry into ranked explanations. Jump from a claim to the exact signal, inspect what contradicts it and decide what to check before considering rollback. All decisions stay with the operator.

![Checkout investigation](docs/dashboard.png)

## Round 2 showcase
[Three-slide presentation](docs/Round-2.pdf) · [90-second script](docs/pitch.md) · [Test results](docs/evaluation.md)

The organizer confirmed that demo mode is permitted during the Nebius credit delay. No credentials or external API calls are needed for the main showcase after installation. Start with **Checkout outage**. A release comparison calculates the seven-second gap between the configuration change and DNS failure. Click an evidence ID to clear filters and highlight the exact event. Compare the two explanations, inspect missing evidence and mark a verification step reviewed. Then try worker saturation and the single-error case.

The rankings and guidance in this mode are authored for three fixed examples. The timeline, filters, links, confidence labels, request validation and checklist are working application features. No model generated these demo conclusions. There is no automatic remediation or persistence.

## Run locally
Tested with Python 3.12 and Node 24. From the project root on Linux or macOS run

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn backend.app.main:app --port 8100 --no-access-log
~~~

On Windows PowerShell use py -3.12 instead of python3 and .venv\Scripts\python.exe instead of .venv/bin/python. In a second terminal from the root run

~~~sh
npm --prefix frontend run dev -- --host 127.0.0.1
~~~

Open 127.0.0.1 on port 5173. Keep both terminals running. The Vite development proxy forwards /api to port 8100. No CORS exceptions are needed. If data fails to load check the API and port availability. The static build needs an equivalent proxy when hosted. This unauthenticated prototype is intended for local use only.

~~~sh
curl -fsS http://127.0.0.1:8100/health
curl -fsS http://127.0.0.1:5173/api/scenarios/deploy
curl -fsS http://127.0.0.1:8100/api/analyze -H 'Content-Type: application/json' -d '{"scenario_id":"deploy"}'
~~~

## Planned Nebius Token Factory integration

The server adapter is implemented in [infer() and analyze()](backend/app/main.py). Account activation and end-to-end live validation are pending. When credits arrive, select a JSON-capable model from the account catalog and configure the backend as below. The adapter sends synthetic events and filtered documentation to the OpenAI-compatible chat completions endpoint. Pydantic parses the ranked findings. The server rejects unknown or conflicting citations before display. A rejected response activates the clearly labeled demo. Verification instructions remain under local control.

Before enabling live analysis for a showcase, run all three cases, check provider status and inspect the citations manually. The sparse case intentionally skips inference. Compare the two ranked outputs against expected causes and record actual latency. Round 3 will target redacted telemetry import, a larger blinded evaluation set and confidence calibration.

### Optional live setup
The initial view and scenario changes always use a local deterministic report. To enable live inference copy .env.example to .env at the root without overwriting an existing file. Set NEBIUS_API_KEY and NEBIUS_MODEL privately using a model from your Token Factory account supporting JSON object output. Keep NEBIUS_BASE_URL at the supplied official endpoint. Restart the backend. Never use VITE_ variables for secrets. No credentials belong in chat, screenshots or source control.

**Analyze live** sends a generic fixed query to Tavily (rate-limited keyless mode by default, optional TAVILY_API_KEY) and requests one Nebius completion if configured and enough observations exist. This can use credits. Check individual provider states. Failed search shows a curated link. Missing credentials, timeouts or invalid model data produce a labeled deterministic fallback. A single 500 always triggers abstention. A blocked network requires permission for api.tavily.com and api.tokenfactory.nebius.com over HTTPS. HTTP 403 may indicate network policy. Check the account model and JSON support if inference fails.

[Token Factory quickstart](https://docs.tokenfactory.nebius.com/quickstart) · [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) · [Keyless](https://docs.tavily.com/documentation/keyless)

## Architecture
~~~mermaid
flowchart LR
  UI[React + Vite] -->|Scenario ID and live flag| API[FastAPI]
  Fixtures[Synthetic events] --> API
  API -->|Generic query| T[Tavily]
  T --> Filter[Official host filter]
  Filter --> N[Nebius JSON analysis]
  API -->|Synthetic facts| N
  N --> V[Pydantic and citation checks]
  API --> D[Deterministic reports]
  D --> V
  V --> UI
~~~

Only deploy, queue and sparse IDs are accepted. Custom uploads are deliberately excluded. The server owns all evidence, URLs, verification and rollback guidance. Retrieved text and logs are untrusted. The model receives no tools. React renders text, and checkboxes only record local review. Citation checks verify membership and disjointness, not meaning. Moderate confidence requires at least three distinct supporting IDs and no cited conflicts. Other ranked findings receive low confidence. This heuristic is uncalibrated. Inspect all claims manually.

## Demo walkthrough
1. Start on Checkout outage. Show the 38% failure rate. Filter to critical events, then click E02 under the first hypothesis to expose the changed hostname. Compare E03 with E05 and E07.
2. Review DNS and rollback prerequisites. Check a box to mark review. No operation runs.
3. Switch to Delayed receipts to show the unrelated storefront deployment. Switch to Isolated server error to show abstention. See [mobile screenshot](docs/mobile.png).
4. If providers are available, return to checkout and select Analyze live. Show statuses and actual retrieved sources. Disclose any fallback.

See [evaluation](docs/evaluation.md). Verify current organizer rules, deadline, video requirements, licensing and repository visibility before submission.
