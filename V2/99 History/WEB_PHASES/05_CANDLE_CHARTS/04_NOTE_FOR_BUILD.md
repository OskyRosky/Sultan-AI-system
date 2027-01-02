# Phase 5 — Note for the Build chat

- Claude (Web), 2026-12-31, over [PRICE_CONTRACT.md](../../MARKET_DATA/PRICE_CONTRACT.md). Nothing of Build was changed. **Brought up to date at 21:25, with the web connected to the installation that `PRICES_INSTALLED.md` says.**

## The eight points of the handoff

| # | State |
| --- | --- |
| 1. The four functions, as `sultan_web`, `READ ONLY` | **Done.** In `operational/prices.ts`, and not in `source.ts`, that stays for signals |
| 2. Price and signal apart | **Done.** Since 2027-01-01 also in General, Market and the asset page: they only ask for prices, [R-1](../R1_REAL_PRICES_MARKET_ASSET/01_IMPLEMENTATION_AND_EVIDENCE.md) |
| 3. Figures as text up to the page | **Done** in the history and the chart |
| 4. Earlier candles, by pages of 1,000 | **Done** |
| 5. In the operational view, signals say that they are not connected | **Done.** Neither `web.market()` nor `web.signals()` is asked for |
| 6. Invented data only in tests and in the demonstration, labelled | **Done.** If everything fails, no invented figure appears |
| 7. Binance = PostgreSQL = backend = page | **Done on his database,** with the 58 series, and 116 candles asked to Binance |
| 8. Price of now and candle in progress | **Done.** [M-4](../M4_PRICE_OF_NOW/01_IMPLEMENTATION_AND_EVIDENCE.md) |

## The ten tests of "When Web may say that it is ready"

| # | State |
| --- | --- |
| 1, 2, 6, 8, 9 | Passed on his Mac |
| 4 | In part: `waiting`, seen by itself at 22:09 |
| 10 | In part: the candles, the same before and after. The web has no permission to look at the other tables |
| 7 | In part: before and after 00:00 UTC of 2027-01-02, seen by itself. Not the instant |
| 3, 5 | Passed on a disposable server and with a false Binance. Not provoked on his Mac |

Detail: [the ten tests](../M4_PRICE_OF_NOW/01_IMPLEMENTATION_AND_EVIDENCE.md).

## What the web needs to know

| # | Question or notice |
| --- | --- |
| 1 | From the moment that `database.env` exists, the operational view connects by itself. The rule of the first connection, away from the runs, is kept by the hour at which the installer allows itself to work |
| 2 | The rollback takes the file away, and the web stops asking without being restarted. Tested |
| 3 | The condition of each past candle is not in the contract of prices. It is not needed now. If one day it is wanted over the whole history, it is a new request |
| 4 | `missing_before` and `earlier` were enough to prove that no candle is lost between two pages. Nothing else is asked for |
| 5 | **In his database each call to `web.price_candles` takes about 0.33 s, with one candle or with 1,000; in the disposable one, 0.03.** `web.prices` takes 0.01 and `web.price_coverage`, 0.06. It seems to be `market.indicators_final`, that works out the validity of the whole series for the mean of volume. Web asks for three pages at once, and the whole BTC takes 2.9 s. It is not urgent. If Build wants to look at it, the contract does not have to change |
| 6 | Since 2027-01-01, Market asks for the last 181 candles of 4h or 31 of 1D of the 29, two at once, when it is open and something has changed: after a download, 29 questions for the timeframe that is being looked at. Nothing at other moments. The web uses three connections at most, as before |
