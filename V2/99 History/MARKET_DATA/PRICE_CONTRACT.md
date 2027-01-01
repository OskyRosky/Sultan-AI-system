# Public prices and volume for the web: contract

- Written by Claude (Build) on 2026-12-31. **Approved by ChatGPT the same day (M-2 and M-6). Whether it is in the owner's database is said by `PRICES_INSTALLED.md`, in this folder: without that page, or if it does not say "installed and verified", it is not there.** Code: `V2/10 Web/database/prices.sql`. If this page and the code differ, it is an error of this page.
- **It does not depend on the signals:** it neither reads, names nor needs them. It can be put in alone, without `web.sql`. The rest of [the contract of the web](../V2_7_CONTRACT.md), and its reserve of 2026, do not change.

`Binance → daily job → PostgreSQL, schema market → these four functions → server of the web → page`

## What the server of the web can ask, as `sultan_web`

| Function | Gives | Rows |
| --- | --- | --- |
| `web.prices(pair)` | The last **confirmed** candle of each series, and whether it is of now | 58, or 2 with a pair |
| `web.price_candles(pair, timeframe, before, count)` | Candles, oldest first, at any date | 1 to 1,000; anything else, none |
| `web.price_coverage(pair)` | What there is of each series, and each stretch that Binance does not have | One for each stretch, and one for each series without any |
| `web.price_status()` | When the data was brought | 1 |

## Fields

| Field | Meaning | On the screen |
| --- | --- | --- |
| `pair`, `market`, `timeframe`, `open_time` | Identity of a candle. `market`: `spot` in 28, `perpetual` in XMRUSDT | Always say "Spot" or "Perpetuo" beside the price |
| `close_time` | Opening plus 4 hours or 1 day | The hour of a closed price is this one. UTC stored, Costa Rica shown |
| `open`, `high`, `low`, `close` | **Text**, the digits of Binance | Round only to draw. A comparison uses the text |
| `volume_base`, `volume_usdt` | **Text.** In coins, and in USDT | With its unit, always |
| `trades` | Number of trades | — |
| `confirmation`, `confirmed_at` | `confirmed`, `pending` or `disputed`: read twice with the same values, once, or with others | Only `confirmed` is a closed price. The others, with their label |
| `missing_before`; `gap_from`, `gap_until`, `gap_candles` | Candles that Binance does not have | An empty place, with its number. Never filled nor joined |
| `earlier` | There are older candles | The page before: `before` = `open_time` of the first one received |
| `volume_mean` | Mean of the 20 candles before, in coins. Calculated, not of Binance | Empty until it is calculated. The price does not wait for it |
| `price_state`, `behind` | Next table | Always visible |
| `pending`, `disputed` | How many candles are not confirmed | — |
| `last_success` | End of the last download that ended well | "Actualizado: date and hour" |
| `last_status`, `last_started`, `last_finished` | The last one, whatever its result | A failed one is a warning. It does not move `last_success` |
| `clock_ok` | The clock is not behind the last download | False: nothing is called current |

| `price_state` | When | What is shown |
| --- | --- | --- |
| `current` | It is the last candle that has closed | The price |
| `waiting` | One more has closed and is not confirmed yet. Normal until about 12 minutes after each run | The price, "falta confirmar la vela de las …" |
| `old` | Two or more. For instance, the Mac was off | The price **dimmed**, with its date and how many candles behind. Never as the price of now |
| `no data`, `clock` | No confirmed candle, or the clock is behind | No price, and the reason |
| No answer, or 5 seconds | The server knows it | "Sin conexión". **Never an invented figure, a file nor the last one kept as if it were good** |

## Connection, for the server of the web

| Matter | Rule |
| --- | --- |
| Where the key is | `_local/web/database.env`, outside Git, mode 600, written by the installation. Fields: `WEB_DB_HOST`, `WEB_DB_PORT`, `WEB_DB_NAME`, `WEB_DB_USER`, `WEB_DB_PASSWORD`. There is also `WEB_DB_INSTALLATION`, of the installer: the web ignores it |
| Who reads it | Only the server process. Never the browser, a `NEXT_PUBLIC_` variable, a log, an error, a test page nor a commit. V1's `.env` is not read |
| How it asks | One `READ ONLY` transaction for each request, with parameters and never with joined text. The role has 5 connections at most: a pool of 3 |
| If the file is not there, or the database refuses | "Sin conexión". It does not fall back to invented data |
| First connection | Not from 15 minutes before to 5 after 7:10, 9:30, 10:10, 14:10 and 18:10 |

## Price of now and candle in progress

**Authorized by the owner on 2026-12-31 (M-4), labelled provisional. Built by Web.** They are not in PostgreSQL, and must not be: the engine only calculates with closed candles that were read twice. They are the only figures that do not come from it.

| Matter | Rule |
| --- | --- |
| Source | `https://api.binance.com/api/v3/klines` for the 28 of `spot`, and `https://fapi.binance.com/fapi/v1/klines` for XMRUSDT. `symbol`, `interval` of `4h` or `1d`, `limit=1`. Public, without a key, only GET. No other address, not even as a spare |
| Fields, by position | 0 opening and 6 end, in milliseconds UTC; 1 to 4 open, high, low, close; 5 volume in coins; 7 volume in USDT; 8 trades. **The price of now of an asset is one only: the 4 of its 4h candle.** The 1D one is asked for at another moment and can differ: it is only drawn in the 1D chart. Tried on 2026-12-31 at 18:46: 58 of 58 right answers, and 49,252.09 against 49,239.76 for BTC, seconds apart |
| The figures | Text, as they come, as in the rest of the contract |
| It is accepted only if | The answer is 200; the symbol is one of the 29; 0 is the opening of the candle that is open now, by UTC: 00, 04, 08, 12, 16 or 20 hours, or 00 in 1D; and low ≤ open, close ≤ high. Otherwise it is "no disponible" |
| Who asks | Only the server of the web. Never the page |
| How often | One answer kept 10 seconds for everybody. Two requests at once share one question. Only the assets on the screen, and nothing with the page closed or hidden |
| Limits | 3 seconds of waiting, 5 questions at once. With 429 or 418, nobody asks until the `Retry-After` has passed, and 60 seconds at least: **the daily job uses the same address of Internet, and a ban would stop it too.** No more than 300 questions in a minute |
| On the screen | Apart from the last confirmed close and never in its place, with the words **"Provisional · vela en formación"**, "Spot" or "Perpetuo", and the hour of Costa Rica, with seconds, at which Binance answered. In the chart, hollow or dotted |
| When it is not new | Older than 30 seconds: dimmed, with its hour. Older than 60, or without an answer: **"Precio actual no disponible"**. The closed prices stay as they are |
| At the close of the candle | It stops being shown as in progress at once. Until the job confirms it, PostgreSQL says `waiting`. The provisional one is not turned into a closed one |
| It never | Is written in PostgreSQL or in a file; enters an indicator, a mean, a zone, a condition, a signal nor a past figure; fills a gap |

## Handoff to the Web chat

| # | What Web does | Where |
| --- | --- | --- |
| 1 | Connects the operational source to these four functions, as `sultan_web`, each query `READ ONLY` | `platform/src/server/operational/source.ts` |
| 2 | Separates **price** and **signal** in its contract. Today `MarketRow` brings both, and its `data_state` is of the engine: without signals there would be no price | `platform/src/lib/contract.ts` |
| 3 | Carries the figures as text up to the page, and makes them numbers only to draw | `contract.ts`, `format.ts` |
| 4 | Brings the earlier candles by pages of 1,000, with `before` | Precios, phase 5 |
| 5 | In the operational view, condition, zones and signals say "no conectado". It does not ask for `web.market()` nor `web.signals()` | All pages |
| 6 | The invented data stays only in its tests. What the owner sees is real or says that it is not available | `server/demo` |
| 7 | Proves, for the same candle: Binance = PostgreSQL = backend = page, in the seven figures | Its own tests, with [BINANCE_LIVE.json](BINANCE_LIVE.json) |
| 8 | Price of now and candle in progress, with the rules above | A module of its own in the server, apart from the source of PostgreSQL |

It does not change PostgreSQL, the job nor these functions. What it needs, it asks of Build.

## When Web may say that it is ready

| # | Test | Passes if |
| --- | --- | --- |
| 1 | One confirmed candle of each of the 58 series, and the last one | Binance = PostgreSQL = backend = page, in the seven figures, as text. The page, rounded, equals the rounding of the text |
| 2 | BTCUSDT 4h and 1D, XMRUSDT and one asset with gaps, looked at on the page | Right price, market, hour and empty places |
| 3 | The database off, a wrong key, or no file | "Sin conexión", and no figure |
| 4 | An old candle, `waiting`, a clock behind | What the table of states says |
| 5 | Binance with 429, 418, 500, no answer, another symbol, the candle before, or text that is not JSON | "Precio actual no disponible", and the closed prices stay |
| 6 | Ten pages open for a minute | No more than one question for each asset, interval and 10 seconds |
| 7 | The change of candle at 00:00 UTC | No candle is shown as closed before PostgreSQL has it confirmed |
| 8 | The operational view, looked for the prices of the demonstration | None. Also with everything failing |
| 9 | What reaches the browser, and the logs | Neither the key, the address of the database nor its errors |
| 10 | The tables of `market`, before and after | The same, but what the daily job brought |
