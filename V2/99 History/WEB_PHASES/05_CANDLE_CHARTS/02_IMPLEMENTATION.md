# Phase 5 — Implementation

All in `V2/10 Web/platform`. Nothing of Build changes: neither `prices.sql`, its tests, its jobs nor the database.

## How a candle arrives

`PostgreSQL → four functions of Build → server of the web, that checks each row → page of up to 1,000 → chart`

The demonstration goes by the same way, with the same rows and the same check. Only who answers changes.

| Part | Files |
| --- | --- |
| The contract of prices, its check and its questions | `src/server/prices.ts` |
| Who answers: demonstration or PostgreSQL | `src/server/price-source.ts`, `demo/history.ts`, `operational/prices.ts` |
| Routes | `/api/v1/candles`, `/api/v1/price`, `/api/v1/prices` |
| Joining pages, exact figures, measure, date. Without screen | `src/lib/candles.ts` |
| History on the page | `src/components/use-history.ts` |
| Chart, line and measure | `src/components/price-chart.tsx`, `chart-parts.tsx` |
| Pages | `pages/history.tsx`, `pages/signals.tsx`, `pages/asset.tsx`, `asset-picker.tsx`, `shell.tsx` |
| Gaps in Salud: the newest first, with their year. Those of more than 30 days are history, and not a trouble of today | `asset-health.tsx`, `server/calculate.ts` |
| Invented candles | `src/server/demo/data/prices/` (4 MB), made by `scripts/make_demo.py` |
| Tests | `tests/chart_check.py` and `scripts/check_prices.py`, new; the others, brought up to date |

## Decisions

| Matter | What was done | Why |
| --- | --- | --- |
| Price and signal apart | Precios uses only the contract of prices | A real price does not wait for a signal |
| Figures | Text from PostgreSQL to the page. They become numbers only to draw | No digit is lost |
| Joining two pages | The last of one and the first of the other have to touch, counting `missing_before`. If not, nothing is joined | A lost candle cannot pass unnoticed between two pages |
| A row that cannot be | It stops the answer: high under low, a repeated hour, a date out of its place, a volume under zero | It is never corrected nor hidden |
| Volume, with more than 3,000 candles in sight | Drawn in another way | The chart loses the colours otherwise |
| New package | `pg` 8.23.1, free and with a fixed version, and its types | The client of PostgreSQL. `npm audit`: 0 |

## The connection: made, and without a database

| Matter | How it is |
| --- | --- |
| What turns it on | The file `_local/web/database.env`, that only the installer of Build writes, with a double click of the owner. **It does not exist today, so there is no connection** |
| Without it, or if it is taken away | "Sin conexión con los precios reales", without any figure. It is looked at in each question, so nothing has to be restarted |
| Who enters | `sultan_web`, and no other user. Only to this computer. A file that others can read is refused |
| How it asks | One `READ ONLY` transaction for each question, 5 seconds at most, 3 connections |
| If it fails | "Sin conexión". Neither the key, the address nor the text of the error goes to the page or to the log |
| What is connected | Prices, volume, coverage and dates. **Market, signals, condition and zones are not** |
| What it never uses | Variables or files of PostgreSQL of the computer, nor any other `.env` |
