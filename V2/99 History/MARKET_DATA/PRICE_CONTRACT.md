# Public prices and volume for the web: contract

- Written by Claude (Build) on 2026-12-31. **Not audited, and not in the owner's database.** Code: `V2/10 Web/database/prices.sql`. If this page and the code differ, it is an error of this page.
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

## Price of now and candle in progress

They are not in PostgreSQL, and must not be: the engine only calculates with closed candles that were read twice. Proposal, **not built:**

| Matter | Rule |
| --- | --- |
| Source | The same addresses of the daily job, and of the same market: `api.binance.com/api/v3/klines` and, for XMRUSDT, `fapi.binance.com/fapi/v1/klines`, with `limit=1`. The last candle is the one in progress, and its `close` is the price of now. Tried on 2026-12-31 at 18:14: BTCUSDT 49,437.11, against 49,382.95 of its opening |
| Who asks | The server of the web, and not the page. One answer kept for 10 seconds for everybody. Only the assets on the screen |
| On the screen | Apart from the last confirmed close, with the words "Provisional · vela en formación" and its second. Drawn in another way |
| It never | Is written in PostgreSQL, enters an indicator, a zone, a signal nor a past figure, or replaces a confirmed candle |
| If Binance does not answer | "Precio actual no disponible". The closed prices stay as they are |
| It is the only figure that does not come from PostgreSQL | So it needs the owner's yes, apart |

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

It does not change PostgreSQL, the job nor these functions. What it needs, it asks of Build.
