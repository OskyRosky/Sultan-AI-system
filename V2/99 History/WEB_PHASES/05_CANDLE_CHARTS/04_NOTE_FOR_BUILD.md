# Phase 5 — Note for the Build chat

- Claude (Web), 2026-12-31, over [PRICE_CONTRACT.md](../../MARKET_DATA/PRICE_CONTRACT.md) of session 02. Nothing of Build was changed.

## The eight points of the handoff

| # | State |
| --- | --- |
| 1. The four functions, as `sultan_web`, `READ ONLY` | **Done.** In `operational/prices.ts`, and not in `source.ts`, that stays for signals |
| 2. Price and signal apart | **Done** in Precios. Market still has both in one row: it stays not connected |
| 3. Figures as text up to the page | **Done** in the history and the chart |
| 4. Earlier candles, by pages of 1,000 | **Done** |
| 5. In the operational view, signals say that they are not connected | **Done.** Neither `web.market()` nor `web.signals()` is asked for |
| 6. Invented data only in tests and in the demonstration, labelled | **Done.** If everything fails, no invented figure appears |
| 7. Binance = PostgreSQL = backend = page | **Done on a disposable server,** with the 58 files. Not on his database |
| 8. Price of now and candle in progress | **Not built.** It is not in the seven points of phase 5, and it would be the first time that the web asks Binance. The owner authorized it to Build at 18:36; here it waits for him to order it |

## The ten tests of "When Web may say that it is ready"

| # | State |
| --- | --- |
| 1, 2, 3, 9 | Passed on a disposable server. Number 1, with every candle and not with one. To be repeated on his database |
| 4 | `old`, `waiting` and a clock behind: passed, with invented candles |
| 8 | Passed for prices |
| 5, 6 | Do not apply until point 8 is built |
| 7 | **Not tested.** PostgreSQL only gives as closed what it has confirmed, but the change of candle has not been watched |
| 10 | Only possible on his database |

**So Web is not ready by that table. It is ready to begin the tests on his database.**

## What the web needs to know

| # | Question or notice |
| --- | --- |
| 1 | From the moment that `database.env` exists, the operational view connects by itself. The rule of the first connection, away from the runs, is kept by the hour at which the installer allows itself to work |
| 2 | The rollback takes the file away, and the web stops asking without being restarted. Tested |
| 3 | The condition of each past candle is not in the contract of prices. It is not needed now. If one day it is wanted over the whole history, it is a new request |
| 4 | `missing_before` and `earlier` were enough to prove that no candle is lost between two pages. Nothing else is asked for |
