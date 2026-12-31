# Phase 0 — V1 technical analysis

- Claude (Web), 2026-12-31. Read from the code, and measured on a copy built and started apart. V1 was not changed.

## What it is made of

| Part | V1 | Assessment |
| --- | --- | --- |
| Frontend | Next.js 16.5.0, React 19.3.1, TypeScript 5.9.3, strict versions in the lock file | Good base. Clean build and no type error |
| Style | Tailwind 4.3.5, with the colours as named variables in `globals.css` | Good: the identity changes in one file |
| Charts | Apache ECharts 6.1.0, on canvas | Good. Loaded only where there is a chart |
| Icons | lucide-react 1.87.0 | Good |
| Backend | **None.** The server only delivers pages and files | To be made |
| Database | **None** | To be made, when it is authorized |
| Tests | One browser script, `qa/browser_check.py` | Not enough |

| Measured | Result |
| --- | --- |
| Pages that open | 8 of 8 on desktop and phone, HTTP 200 |
| Errors in the browser console, or requests to other sites | 0 |
| JavaScript received by the browser | 156 KB; 613 KB on the page with the chart |
| Known vulnerabilities in what it uses (`npm audit`, production) | 0 |
| Newer version of Next.js in the registry today | 16.5.3 |

## Where the data comes from

| Data | Origin | Limit |
| --- | --- | --- |
| Texts and states | `src/fixtures/*.ts`, written by hand | Not to be copied to V2 |
| BTC and ETH, 4h and 1D | Four JSON files exported on 2026-12-05 from the V1 Parquet files | Stopped at 2026-12-04. 3,397 candles in 1D and 20,365 in 4h, each asset |
| Gaps in 4h | 16 candles missing in 8 places, for each asset | Shown, not filled: right |

The files are in `public/`: **whatever is there is delivered without passing any filter.** That is why it cannot be the way of V2.

## The chart

| It has (tested unless said) | It does not have |
| --- | --- |
| Candles and volume on the same time axis | Mean of volume and ratio |
| Zoom with the wheel, and a lower bar to move in history | Buttons of range (1 month, 1 year, all) |
| Cross and box with open, high, low, close, volume and UTC hour | Costa Rica hour |
| Gaps marked in amber, seen in the code | A text on the gap itself |
| Refuses a file with a different number of candles than declared, seen in the code | Supports, resistances, trend, signals |
| BTC / ETH and 4h / 1D, kept in the address | The other 27 assets |

**Costs to know:** the browser receives the whole series, 1.2 MB in 4h; and the colours are written inside the component, outside the named variables.

## Reusable components

| Component | Lines | Decision | Why |
| --- | --- | --- | --- |
| `ohlcv-chart.tsx` | 208 | **Expand** | The heart of V2. Separate reading, preparing and drawing, and add layers: volume, zones, signals |
| `app-shell.tsx` | 89 | **Improve** | Frame and menu. New sections, menu for the phone, without paper and live |
| `evidence.tsx` | 202 | **Improve** | Labels and "detail and source". Its states have to be those of V2 |
| `lib/evidence.ts` | 166 | **Expand** | Its idea is right: a missing value cannot become a number. V2 also needs state and verification, always apart |
| `ui/badge`, `button`, `card` | 102 | **Retain** | Simple and correct |
| `panels.tsx` | 173 | **In part** | `PageHeader`, `SectionCard` and `NavLinkCard`, yes. `QuestionHeader` and `ProducerPanel` belong to V1 |
| `trace.tsx` and its page | 35 + 276 | **Only the idea** | Its steps can explain a signal |
| `lib/ohlcv.ts` | 68 | **Replace** | It reads files; V2 reads its backend |
| `echart.tsx` | 40 | **Replace** | A small line chart, never used with data |
| `src/fixtures/`, `public/data/` | — | **Leave in V1** | Their data and texts are of another product |

**One link to cut:** `app-shell`, `panels` and `trace` take types or addresses from `src/fixtures`.
