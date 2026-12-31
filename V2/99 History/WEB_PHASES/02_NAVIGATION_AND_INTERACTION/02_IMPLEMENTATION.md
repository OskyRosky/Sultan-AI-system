# Phase 2 — Implementation

All in `V2/10 Web/platform`. No new package. Nothing of Build changes.

| Part | Files |
| --- | --- |
| Charts | `src/components/price-chart.tsx`, `pages/history.tsx`, `pages/signals.tsx`, `src/app/globals.css` |
| Health of one asset | `src/components/asset-health.tsx`, `pages/health.tsx`, `asset-picker.tsx`; `assetHealth` in `src/server/calculate.ts` |
| Methodology | `src/components/pages/methodology.tsx`, `src/components/methodology/` (`architecture`, `flow`, `signal`, `topics`, `from`) |
| Documents read | `src/server/methodology.ts`, a closed list of 26 files; `src/server/origins.ts`, 19 parts of documents with their fingerprint |
| Drawing of the rule | `src/lib/drawing.ts`; `scripts/check_drawing.py` gives it to `structure.py` |
| Cut of the data | `src/components/shell.tsx` |
| Contract and sources | `src/lib/contract.ts`, `src/server/source.ts`, `demo/source.ts`, `operational/source.ts` |
| Invented data | `scripts/make_demo.py`, `src/server/demo/data/` |
| Tests | `tests/api.test.mts`, `tests/browser_check.py` |

## New routes, only for reading

| Route | Answer |
| --- | --- |
| `/api/v1/asset?view=demo&pair=BTCUSDT` | Six states in each timeframe, dates, counts, gaps and incidents. Out of the 29: 404 |
| `/api/v1/status?view=demo` | The moment of the data |

In the operational view both answer "not connected", as the others.

## Decisions

- **The signals of the reserve.** The page obeys `on_chart` and nothing else: it does not decide which signals are reserved. The filter that hides them is still in `web.sql`, and is not touched.
- **The drawing and the engine.** The path of 20 candles is only in `drawing.ts`. The script reads it from there, so the drawing and what was checked cannot be different.
- **The invented data** were generated again, with the same copy of the engine of Build on a disposable PostgreSQL, to add the records of the producers. Prices and conditions are the same as in phase 1.
- **When a fingerprint of `origins.ts` does not match**: read the document, correct the Spanish, and only then change the fingerprint.
