# Round 2 · 90-second showcase
Open the running dashboard on Checkout outage, the PDF and backend/app/main.py at validate(). Keep the demo in deterministic mode. If the projector loses the browser, use slide 2 and identify it as a screenshot.

**0–12 s · Slide 1**

“Imagine a midnight release. Thirty-eight percent of checkout requests now return 503. A database connection error appears. Should the team roll back? IncidentLens puts the evidence behind that decision in one view.”

**12–52 s · Switch to the live dashboard**

“This is a synthetic incident with deterministic rankings. Watch what changes between releases.” Click E02 and E03. “The host changed to db-invalid. Seven seconds later DNS failed for that exact name. The database accepts connections at E05, and E07 shows v1 still serving. That weakens the outage theory. Moderate confidence means we still need the actual pod configuration.” Check the first review box. “The operator checks capacity and schema compatibility before considering a rollback. This checkbox runs nothing.”

**52–65 s · Change scenarios**

Select Delayed receipts. “Here all sixteen workers are busy. The storefront release is a distraction.” Select Isolated server error. “One 500 gives us too little evidence. We ask for traces.”

**65–78 s · Show actual source**

Open backend/app/main.py at validate(). “The server checks every citation against the incident and the retrieved sources. A claim cannot use the same event for and against itself. Engineers still assess relevance.”

**78–90 s · Slide 3**

“Once credits activate, we’ll test our Nebius adapter against these same cases. Round 3 adds redacted telemetry import and blinded evaluation of ranking and abstention. Our aim is a defensible first check when every minute counts.”
