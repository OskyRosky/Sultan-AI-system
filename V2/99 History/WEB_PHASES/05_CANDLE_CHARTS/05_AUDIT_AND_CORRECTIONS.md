# Phase 5 — Audit of ChatGPT and corrections

- Audit relayed by the owner on 2026-12-31, 20:06 Costa Rica. Corrections by Claude (Web) the same day. **ChatGPT confirms them, relayed that day at 22:08:** the separation of Spot and Perpetuo, the refresh by itself and the types. **The owner formally accepts the phase on 2027-01-01, at 05:14:** "Oscar formally accepts Phase 5: Candle Charts."

## What ChatGPT verified by itself

Against the files of Build, and not against the owner's PostgreSQL.

| Check | Result |
| --- | --- |
| Assets and series | 29 and 58 |
| Real candles that went through the joining of pages | 525,517, in 555 pages |
| Prices, volumes and number of trades against the files | All equal |
| Gaps of Binance that are kept | 127 |
| Exact decimals | Verified |
| General | "The overall implementation is favorable." |

## The three corrections

| # | Finding | Now |
| --- | --- | --- |
| 1 | The page did not ask again after a download of Build | It keeps itself up to date. Next table |
| 2 | `join()` accepted two pages of different markets | Asset, **market**, timeframe and hour have to match. In the joining, in the refresh, and in the server, which compares each row with the market of the contract. Spot with Perpetuo is refused |
| 3 | The package `pg` was not installed on his Mac | Installed by `START_V2.command` at 20:07. Built and opened in his Chrome |

## How it keeps itself up to date

| What was asked for | How it is |
| --- | --- |
| Without reloading | The state, the coverage and the hour of the data are asked for every minute, and one second after each close of 4h |
| On coming back to the page | At once. Until the answer arrives it says "Comprobando", and not "Al día" |
| New, confirmed and corrected candles | When a download of Build changes something, the last 200 candles are asked for again, or as many as there are since the oldest one that was not confirmed |
| Zoom, moment and measure stay | Yes. Who was looking at the last candles sees the new one. Who was in another moment stays there |
| Nothing old is called current | Without connection: "Sin conexión", no closed price, and the chart dimmed with its notice |
| It comes back by itself | It tries every 10 seconds |
| Not all the history again | Never. Two parts of the page that need the same thing ask once |
| Not to disturb Build | Only reading, 3 connections at most, 5 seconds each. With the page hidden, nothing is asked |

The other pages do the same. Without connection they keep what there was, dimmed, and say since when.

## On the owner's Mac

With the invented data at 20:07. With his PostgreSQL from 20:57 on, after the installation of Build was verified.

| What | Result |
| --- | --- |
| Whole history of BTC in 4h, invented, 20,520 candles | 0.3 s |
| The same, real, 20,527 candles | 2.9 s. It was 7 s: now three pages are asked for at once |
| Each step of zoom or moving, with all of them | 13 ms, and 22 ms the slowest 5 of 100 |

**Why the real one is slower:** in his database each page takes about 0.33 s, also if it has one candle. In the disposable server it takes 0.03. `web.price_candles` reads the mean of volume from `market.indicators_final`, that looks at the validity of the series each time. It is of Build, and was not touched: [note](04_NOTE_FOR_BUILD.md).

## Tests

| Check | Where | Result |
| --- | --- | --- |
| Backend, `tests/api.test.mts` | Linux, Node 22 | 48 of 48, 11 new |
| Page left open while the data changes, `scripts/check_live.py` | Disposable PostgreSQL, false Binance, Chromium | 29 of 29, all new |
| Every candle, `scripts/check_prices.py` with the public files | Disposable PostgreSQL | 16 of 16 |
| Chart | Chromium | 41 of 41 |
| Phases 1 to 3 | Chromium | 142 of 142 |
| Phase 4 | Chromium | 36 of 36 |
| Reserve of 2026 | A temporary copy of the platform | 2 of 2 |
| `npm audit` | Registry | 0 |

Two tests were corrected, and not the web: the one of the reserve no longer compares the invented price of now, which goes by the clock of each server; and the one of phase 4 waits a little more for each candle, because it failed once in four runs when the price of now arrived at the same moment.

- **Limit:** a correction of a candle that had been confirmed more than 200 candles ago is seen on opening the page again, and not before. The contract has nothing that announces it.
- With `tests/reserve_check.py`, the reserve of 2026 is the same as before.

## For ChatGPT

- Judge: `src/lib/feed.ts`, `src/components/use-history.ts`, and `join`, `renew` and `before` in `src/lib/candles.ts`. Can a figure be called current without being so? Can something be lost or mixed in a refresh?
- Repeat: `npm test`, and `python3 -B scripts/check_live.py`, in `V2/10 Web/platform`, with V2 open and PostgreSQL 16 installed.
- The price of now has its own page: [M-4](../M4_PRICE_OF_NOW/01_IMPLEMENTATION_AND_EVIDENCE.md).

## A fault found after the acceptance

Found by Claude on 2027-01-01, at 07:33, and corrected that day. **ChatGPT has not reviewed it.**

| | |
| --- | --- |
| What happened | On going back in the history, when a page of earlier candles came, the text of the period, over the chart, showed for an instant a date 167 days earlier: as many candles as had just come. In 1 of every 5 tries, with two pages almost together, it could be read, and one page more than needed was asked for |
| What did not happen | The candles, their figures, the measure and the place of the chart were right. Nothing of PostgreSQL nor of Binance is touched by it |
| Why | What is seen was kept in places of the chart, and was read for an instant with the places of the new one |
| Now | It is kept with the chart that it belongs to, and moved by as many candles as came. File: `src/components/price-chart.tsx` |
| Test | 40 of 40 without it, reading each text that the period has had. With the former rule, 8 of 8 with it. It is in `tests/chart_check.py`, that is now 43 of 43 |

It was seen before as a check that failed from time to time, and it was taken for a matter of time of the test. It was not.
