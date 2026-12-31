# Phase 1 — Architecture

- Claude (Web), 2026-12-31. Code: `V2/10 Web/platform/`. V1 is not used nor changed.

`Chrome → pages (React) → /api/v1 (server of Next.js) → one source → synthetic files today; PostgreSQL when it is authorized`

| Part | Where | What it does |
| --- | --- | --- |
| Frontend | `src/app`, `src/components` | Next.js 16.5.0, React 19.3.1, TypeScript 5.9.3 strict, Tailwind 4.3.5, ECharts 6.1.0 |
| Contract | `src/lib/contract.ts` | What the backend answers, the same for both views |
| Backend | `src/app/api/v1`, `src/server` | Five questions, only reading: `overview`, `market`, `series`, `health`, `methodology` |
| Sources | `src/server/source.ts` | `demo` and `operational`, behind the same questions |
| Counts | `src/server/calculate.ts` | Counts, gaps and change of 24 hours. No rule of trading |
| Methodology | `src/server/methodology.ts` | Reads the official documents each time, and compares the fingerprint of the rule |

## Reusable components

`Shell` (frame, menu, view, mode), `PriceChart` (all the layers), `Picker` (29 assets, 4h and 1D), `Seg`, `Tags`, `ConditionMark`, `SideMark`, `DataNote`, `Off`, `Blank`, `Wait`, and `useAnswer`, the only one that asks the backend.

## Protections

| Matter | How |
| --- | --- |
| Only this Mac | It listens on 127.0.0.1, and refuses another host name with 404 |
| Only reading | Anything that is not GET or HEAD: 405 |
| Closed lists | Asset, timeframe and view. Anything else, the same 404 |
| Nothing is kept | `no-store` in every answer |
| Errors | "Not available". The detail stays in the server |
| Other sites | None: the policy of the page only allows its own address. The typeface is inside |
| By default | An address without `view` is operational, and gives no data |

## The invented market

`scripts/make_demo.py` makes 29 random series and gives them to **a copy of the engine of Build, without changing it**, on a disposable PostgreSQL that is removed at the end. Conditions, zones and signals are what the approved rule says of those invented prices. The history of runs is invented apart.

## To connect PostgreSQL, when it is authorized

1. Write `src/server/operational/source.ts` with the functions of `V2/10 Web/database/web.sql`, as `sultan_web`. They are not audited yet.
2. Three answers need more than those functions give today: the condition of each past candle, the history of runs, and the first candle of each series.
3. The pages do not change, except for what `on_chart` and `can_be_shown` order.
