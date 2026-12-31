# Evaluation and release status
On the onboarding machine, from the project root

| Check | Observed |
| --- | --- |
| .venv/bin/python -m pytest -q | 12 passed, one Starlette TestClient deprecation warning |
| npm --prefix frontend run build | TypeScript and Vite passed |
| python docs/smoke.py | Headless Chromium passed, generated both screenshots |
| GET /health and proxied GET /api/scenarios | OK and three scenarios |
| Live checkout request | Tavily failed (direct keyless probe received HTTP 403), Nebius not configured, partial report with explicit fallback |

The browser script requires Playwright and Chromium. On a clean machine install them separately with python -m pip install playwright and python -m playwright install chromium. It checks the checkout timing, both confidence labels, severity filter, every checkout hypothesis citation, review reset, worker scenario, abstention and 390px horizontal overflow.

The deterministic first hypothesis matched the expected invalid hostname and worker saturation in 2/2 predefined cases. The isolated alert produced zero hypotheses in 1/1 case. These are fixture regression checks, not model accuracy. Four invalid citation cases were rejected. Simulated provider tests cover valid JSON, timeout, malformed JSON, invented evidence, lookalike domains and keyless headers. No measured live accuracy or live latency. The official documentation hosts returned 403 here. Keyless header verified against the official @tavily/core 1.1.0 distribution. Curated links and model support remain unverified on this network.
