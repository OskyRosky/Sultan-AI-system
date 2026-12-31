# Phase 4 — Implementation

All in `V2/10 Web/platform`. No new package, no new route of the backend, no new data, and nothing of Build changes.

| Part | Files |
| --- | --- |
| Page | `src/app/activo/page.tsx`, `src/components/pages/asset.tsx` |
| Which day goes with a 4h candle, without screen | `src/lib/days.ts` |
| Order, search and address | `listed`, `called` and `pageOf` in `src/lib/market.ts` |
| Marks between charts | `marks` and `onHover` in `src/components/price-chart.tsx` |
| Why of a signal, shared with Señales | `src/components/signal-why.tsx`, that was in `pages/signals.tsx` |
| Detail of the data, shared with Salud | `src/components/asset-health.tsx` |
| Ways to the page | `market/map.tsx`, `market/table.tsx`, `asset-picker.tsx`, `shell.tsx` |
| Tests | `tests/asset_check.py` and `tests/reserve_check.py`, new; `api.test.mts`, `browser_check.py` |

## Decisions

| Matter | What was done |
| --- | --- |
| Where the figures come from | The four routes that there were: `overview`, `series`, `asset` and `market`. The page cannot say another thing than Market, Precios, Señales or Salud |
| How Market was | It travels in the address, as `m`, and is read against the closed lists of Market. A strange value is lost, and it cannot lead out of the platform |
| Previous and next | The order and filters of Market. They stop at the ends. An asset that is out of the filters says so and goes through the 29 |
| Button to go back of the browser | Previous, next and search replace the address, so it returns to Market from any of them |
| Marks | They go over the chart: passing over one does not draw the other again |
| Day of a signal | `daily_candle`, of the engine. For any other candle, by the clock, with the same rule |

**For the real connection:** nothing new is asked of `web.sql`. The 1D panel and the context use `daily_candle` and `doubt`, that `web.signals` already gives.
