# Phase 0 — Recommendations for V2

- Claude (Web), 2026-12-31. **A proposal: nothing here is built or decided.** Scope and rules stay in [V2_7_WEB.md](../../V2_7_WEB.md).

## Direction in one sentence

**A dark market workstation: V1's frame and identity, with the chart as the centre and the explanation beside it.** Not the two designs of 2026-12-30, which the owner rejected.

## Visual

| Decision | Proposal |
| --- | --- |
| Identity | V1's graphite and left menu. One accent colour for what can be pressed; green and red only for the market |
| Hierarchy | The chart takes about 70% of the width; beside it, condition, volume, zones and signal |
| Text | 14 to 16 px, every grey at 4.5:1 or more. One sentence for each idea; the source one click away |
| Labels | State and verification, always both and in words. Limits always visible |
| Phone | Menu that opens; the chart first, the explanation below |

```
+----------+--------------------------------------------+----------------+
| SULTAN   | BTC   60,000   [4h] [1D]   1M 3M 1Y All     | Condition      |
| Market   |                                            | Volume         |
| Assets   |          candles, zones, signals           | Zones          |
| Signals  |                                            | Signal, and    |
| Method   |--------------------------------------------| why            |
| Results  |          volume and its mean               | Last update    |
| Data     |                                            |                |
+----------+--------------------------------------------+----------------+
```

## Retain, improve, expand, replace

| | What |
| --- | --- |
| **Retain** | Next.js, React, TypeScript, Tailwind, ECharts, colours, base components, honesty about what is missing |
| **Improve** | Text size and contrast, menu, phone, amount of text |
| **Expand** | The chart: 29 assets, volume mean, zones, trend, signals. The evidence model |
| **Replace** | Fixtures and public files, by a backend. Sections P1 to P10, by Market, Assets, Signals, Method, Results and Data |
| **Leave out** | Paper, live, portfolio, risk and news: outside V2.7 |

## What Build already gives

| V2 section | Source of Build |
| --- | --- |
| Market | `market.signals_now`, 29 assets in 4h and 1D |
| Asset and chart | `market.candles`, `market.structure_final`, `market.indicators_final` |
| Signals | `market.signals`, `market.signal_events` |
| Method | `V2_D2_RULE_1_0.md`, read and not copied |
| Data | `market.coverage`, `market.runs` |
| Results | V2.4. Empty until it is accepted and authorized |

## Technical

`Chrome → Next.js server on the Mac → read-only functions → PostgreSQL`

| Part | Proposal | Why |
| --- | --- | --- |
| Frontend | The same base as V1, copied to its own place | Proven here, and the owner knows it |
| Charts | Stay with ECharts | It already draws the candles and can draw zones and signals. Lightweight Charts is made by TradingView, which is out of the scope |
| Backend | The server of Next.js, with one typed read-only API | One application to start and maintain. A separate FastAPI adds a second one without need today |
| Database | Only the server asks, with a user that can only execute functions | Decision W-1, already approved |
| Data before the authorization | The same API, answered by an invented source that says DATOS INVENTADOS | The pages do not change when the real one is connected |
| Series | By parts, and not the whole history at once | Today 4h weighs 1.2 MB for one asset |
| Tests | Types, API and browser in each phase | V1 has only one script |

The functions and the filter of the reserve built on 2026-12-30 (`V2/10 Web/database/`) can serve this backend. **They are not audited.** The designs in `V2/10 Web/design/` and the list in `WEB_STEPS/` are discarded; they stay there until the owner says what to do.

## Risks

| Risk | How it is avoided |
| --- | --- |
| The reserve of 2026 is revealed | The filter stays in the database, never in the page |
| Too much text again | Each page is seen by the owner in Chrome before the next one |
| Invented data taken as real | Permanent band, and never mixed with real data |

## For the owner to decide in Phase 1

1. Dark only, as V1, or also a light version? Recommended: dark first.
2. Is Market the first page? Recommended: yes.
3. The rule is written in English. Is it shown so, with its explanation in Spanish? Recommended: yes.
