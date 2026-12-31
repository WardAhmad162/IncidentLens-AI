# Midnight Deploy · Team Navy · Final jury handoff

## Live pitch and recording cues
Open the dashboard, [slides](Round-3.pptx), backend/app/imports.py and backend/app/main.py. Keep the offline recording available. Use synthetic data throughout.

**0:00–0:20** “Checkout is failing. A database error appears seven seconds after a release. Before deciding to roll back, we need to know which observations support that explanation and which contradict it. IncidentLens helps the on-call engineer make that first check.”

**0:20–1:15** Import incident → Load example → Preview events → Analyze locally. “This incident wasn't one of the three built-in reports. We normalize the timestamps, assign IDs and group by service. Identity rotated a certificate. Replica A then failed TLS and authentication failures followed.” Filter critical and click E02. “This citation takes us to the exact failed handshake. The database signal is from a different service.”

**1:15–1:40** Click E05. “Replica B passed its check. That lowers confidence, so compare certificate chains before considering any change.” Exclude E05 and show the shift to moderate confidence. “We lost conflicting evidence. We learned nothing new about the cause.” Export Markdown, restore all evidence and mark the review box. Select Isolated server error. “One 500 is insufficient. Ask for traces.”

**1:40–2:10** Show the status panel and validate() in the code. “Imports stay local. The optional fixture path filters Tavily sources and validates Nebius responses. Unknown IDs or conflicting citations fail validation. Our last search was blocked and Nebius lacked credentials, so we demonstrate local rules and clearly labeled fixture answers.”

**2:10–2:30** “We tested parsing, correlation, fallback and browser interaction. Next we need blinded incidents and authorized live evaluation. The operator keeps control. No checklist action executes a command.”

## Before submission
- Confirm the latest Unstop form and organizer messages. The team brief reports January 1, 2027, 06:30–09:30 Palestine time (UTC+02). The window, exact fields and Round 3 sponsor criteria were not independently verified. Do not assume the Round 2 waiver carries over.
- Ask whether both providers must run live. Obtain authorized credentials, model access and network permission if needed. Check [test evidence](final-evaluation.md). Never claim live success from simulated tests.
- Review and publish the feature branch only with authorization. [Team repository](https://github.com/WardAhmad162/IncidentLens-AI) currently references the previous release until published. Verify judge access and the final commit.
- Rehearse the working demo, project README and jury presentation. Keep the [example](../frontend/public/rotation.csv) and local recording handy. Check permitted file types, video requirements, duration and upload limits before submitting. The team must submit and confirm receipt.

[Offline demo](demo.mp4) · 2:21, captioned English, no audio. Recorded in Chromium using automated interactions and retimed for readability. The imported incident uses synthetic telemetry. This is an offline backup of a real app session.
