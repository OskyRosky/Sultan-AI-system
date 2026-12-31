# Phase 0 — Delivery and evidence

- Claude (Web), 2026-12-31. Authorized by the owner the same day, only this phase. **Not audited.**

## Open V1

| | |
| --- | --- |
| Start or restart | Double click on [START_V1.command](START_V1.command) |
| Address | http://127.0.0.1:3000 |
| Close | Close its window |
| What it does | Starts the version of V1 already compiled on 2026-12-05. It installs nothing, compiles nothing, and only this Mac can reach it. If another program uses the port, it says so and does not close it |

The same from a terminal, inside `V1/10 Dashboard + Monitoreo/prototype`: `node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3000`

## Conditions of the phase

| Condition | State |
| --- | --- |
| V1 opens in Chrome on the owner's Mac | Yes, 2026-12-31 10:06 Costa Rica: started with that file, and the 8 pages opened in his Chrome. [Picture from his Mac](screenshots/10_mac_chrome_history_4h.jpg) |
| Every existing page reviewed | 8 of 8: [01](01_V1_VISUAL_ANALYSIS.md) |
| Reusable components identified | [02](02_V1_TECHNICAL_ANALYSIS.md) |
| V2 direction proposed | [03](03_V2_RECOMMENDATIONS.md) |
| Documents and evidence in the repository | This folder, with 18 pictures |

## Evidence

| Check | Where | Result |
| --- | --- | --- |
| Install, types and build from the lock file | Copy of V1, Linux, Node 22.24.0 | Correct |
| 8 pages, at 1440 × 900 and 390 × 844 | The same copy, Chromium | 16 of 16 with HTTP 200, no console error, no request to another site |
| Chart in 4h: box with values, and zoom with the wheel | The same copy | Both work |
| V1 intact | Fingerprints of its 409 files, without `node_modules`, before and after | The same, with V1 running and after visiting the 8 pages |

Pictures 01 to 09 come from that copy, with the same files. Picture 10 comes from the owner's Mac.

**Not tested:** Safari, a real phone, a screen reader, the chart with a finger, and the empty and error states of the chart.

## Git

No commit nor push by Claude (Web) when this page was written. No production change and no connection to a database.

## For ChatGPT

- Judge: is each page described as it is? Is any component wrongly kept or discarded? Does the direction fit V2_7_WEB.md?
- Repeat: open V1 as above and compare it with the pictures.
- Pending: the owner's decision on Phase 1.
