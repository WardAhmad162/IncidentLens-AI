# Final evaluation · Round 3
Cloud Linux, Python 3.12.14, Node 24.22.3, Chromium 156. Tests ran December 31, 2026 UTC, spanning midnight in Palestine. See README for startup.

| Command | Observed |
|---|---|
| .venv/bin/python -m pytest -q | 44 passed, zero failed. Starlette warns about its TestClient transport. |
| npm --prefix frontend run build | TypeScript and Vite production build passed |
| python docs/smoke.py | Checkout citations and timing, worker scenario, sparse abstention and mobile width passed |
| python docs/import_smoke.py | 1440 and 390 px passed. Invalid input, CSV file, preview, local report, filtered navigation, JSON replacement and reset. |

Five walkthrough cases, three ranked as expected and two abstentions as expected. Zero unexpected outcomes in this set. These are regression checks, not an independent benchmark.

| Input | Expected | Observed |
|---|---|---|
| Checkout fixture | Invalid hostname, E02 E03 E04 E07 | Matched, E05 conflicts with outage |
| Mail fixture | Worker saturation, E02 E03 E04 | Matched |
| Single 500 fixture | Abstain | No finding |
| Imported rotation CSV | Identity TLS or authentication, E01 E02 E04 with E05 against | Matched, database E03 excluded |
| Imported single 500 JSON | Abstain | No finding |

The 12 baseline tests passed before changes. Additional tests cover malformed rows, limits, service separation, time windows, saturation, regression, duplicate IDs and mocked HTTP errors. Sparse and negative cases test abstention. Tests are not additive across reruns.

**Providers.** No configured Nebius credentials or model. Tavily keyless search and official documentation requests hit a proxy CONNECT 403. A synthetic live-mode checkout returned partial status, no retrieved sources, explicit fixture fallback and a curated link. Mocked successes, 403/429, malformed output and timeouts exercise control flow only. No measured live inference quality, provider latency, production performance or user outcomes.

## Sensitivity checks
Five additional backend tests cover immutable baselines, abstention after removal, invalid exclusions, fixture isolation and a changed leader across competing services. The total above includes these tests. Running python docs/sensitivity_smoke.py at 1440 and 390 px confirmed that excluding E03 removes the unsupported checkout alternative. Excluding E05 in the rotation import changed low to moderate confidence. Restore returned the baseline. The downloaded Markdown listed the exclusion and remaining evidence without the original log message. These results concern deterministic behavior only.
