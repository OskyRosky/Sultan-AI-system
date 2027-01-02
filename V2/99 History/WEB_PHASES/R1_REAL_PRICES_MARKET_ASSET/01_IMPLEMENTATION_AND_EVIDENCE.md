# R-1 — Real prices in General, Market and the asset page

- Claude (Web), 2027-01-01. Authorized by the owner that day, at 00:03, and again at 05:14 with his five decisions: real prices in General, in Market and in the asset page, price of now of the 29, every 25 seconds, and the map in the colour of the change of 24 hours. It follows [the contract of Build](../../MARKET_DATA/PRICE_CONTRACT.md) and [the proposal](00_PROPOSAL.md).
- ChatGPT, relayed by the owner that day with 10 of 10 of its own tests: "favorable review", with two things to correct, number 6 of the contract and this evidence. At 09:13, with 16 of 16 of its own tests: number 6, favorable evidence; documentation, reviewed. **The owner formally accepts R-1 that day, at 09:13:** "I formally accept R-1 within its real market data integration scope. Phases 0 through 5 remain formally accepted. Production certification of all contractual tests remains separate." What follows is what Claude tested on its own work.
- It takes the place of the page that was sent to the owner at 01:12: what changed is at the end.

## What the owner sees, in the operational view

| Section | Real, for the 29 assets in 4h and 1D | Not connected, and it says so |
| --- | --- | --- |
| General | Series up to date, last download and how it ended, until when the closes go, and which candle is missing | Condition of the market, signals in force, Fear & Greed, positions, Profit & Loss |
| Market, map and table | Last confirmed close, changes of 24 hours, 7 and 30 days, volume of 24 hours, line of the last closes, state and date, Spot or Perpetuo, and the price of now apart | Condition, zones, signals, and their filters |
| Asset page | Two charts with the whole history, the exact OHLCV, its gaps and the candle in progress; close, changes, volume, coverage and last download; the price of now | The same |
| Precios históricos | As it was, with the text of the period corrected | The same |
| Señales, Salud | Nothing | All of it |

[Market](screenshots/1_mac_market_real.jpg), [table](screenshots/2_mac_table_real.jpg), [BTC](screenshots/3_mac_btc_real.jpg), [the real gap of February 2018](screenshots/4_mac_gap_2018_real.jpg), [XMR, Perpetuo](screenshots/5_mac_xmr_real.jpg): his Mac, at 00:30. [Market](screenshots/8_mac_market_after_download.jpg) and [BTC](screenshots/9_mac_btc_after_download.jpg), his Mac at 07:48, after the download of Build of 7:10. [Market](screenshots/6_phone_market.jpg) and [asset page](screenshots/7_phone_asset.jpg) on a phone: disposable server, with a last candle that is made up by the test.

## How it is made

| Matter | How |
| --- | --- |
| Source | Only `web.prices`, `web.price_candles`, `web.price_status` and `web.price_coverage`, with the connection of M-4: `sultan_web`, three at most, only reading, questions with parameters |
| Changes | From one confirmed close to another, at the exact hour. If that candle is not there, "Sin referencia"; not confirmed, "Sin confirmar"; before the series begins, "Sin historia". None takes its place |
| Volume of 24 hours | The six candles of 4h, or the one of 1D, added up with every digit. If one is missing, it is not given |
| Work for the Mac | The closes, one question of 0.01 s each time. Changes and volume need the candles: 29 questions for each timeframe, two at once, **only after something changes**, and kept in memory |
| Price of now in Market | Every 25 seconds, and only with Market in sight. The same ten seconds, limits and rest as M-4. It enters no change, order nor colour |
| By itself | Market and the asset page ask each minute, without being reloaded. View, order, filters, period and measure stay |
| Real and invented | Two different components and two different routes. In each view, an answer of the other is refused |

Files: `src/lib/quotes.ts`, `src/server/quotes.ts`, `src/app/api/v1/quotes`, `src/app/api/v1/lives`, `src/components/real/`.

## The seven criteria of the proposal

| # | Criterion | Evidence | State |
| --- | --- | --- | --- |
| 1 | The 29 closes, 87 changes and 29 volumes equal another calculation from the files | `check_real.py`, in 4h and in 1D: 58, 174 and 116. On his Mac, against the candles asked to Binance | Passed |
| 2 | Each figure is the one of Precios | The three ask the same functions. Precios, Market and the asset page were compared with the same candles: the 29, in 4h and 1D | Passed |
| 3 | Nothing of condition, zones or signals | Words, filters and counts looked for in each page. Only the names of what is not connected, with "Sin conectar" | Passed |
| 4 | Without the database, without Binance, behind, without the reference: each one says what it is | `check_real.py`, on a disposable server. **On his Mac it is not provoked** | Passed, disposable |
| 5 | The limits, with Market, an asset page and Precios open at once | `check_real.py`: 109 in a minute, and with ten pages 92. On his Mac, ten tabs: 111 in the fullest minute | Passed |
| 6 | They keep themselves up to date after a download | `check_real.py`: 58 s, without touching anything. **On his Mac, seen with the download of 10:10:** less than two minutes after it, without touching anything | Passed |
| 7 | His Mac, phone, keyboard, dark and light. Phases 1 to 5 and M-4 still pass, and the demonstration does not change | Chrome of his Mac; widths of 360 to 2560 in the disposable one; all the suites again. Not with a real phone | Passed |

## The ten tests of the contract, with General, Market and the asset page

| # | On the owner's Mac, with his PostgreSQL and Binance | Disposable server and false Binance |
| --- | --- | --- |
| 1. The figures are the same | **Passed** | Passed |
| 2. Looked at on the page | **Passed:** BTC 4h and 1D, XMR as Perpetuo, and the gap of 8 February 2018 | Passed |
| 3. Database off, wrong key, no file | **Not done there** | Passed |
| 4. Old, `waiting`, clock behind | **In part:** `waiting`, by itself, in the 29 of 4h, at 00:30; and `current` in the 58 after the download of 7:10. At 10:00 and 10:11, the two states one after the other, with the page open. An old one and a clock behind, not seen | Passed |
| 5. Binance fails | **Not done there,** and it must not be provoked | Passed |
| 6. Ten pages for a minute | **Passed,** with ten independent tabs of his Chrome. Next table | Passed, with ten independent pages |
| 7. Change of candle at 00:00 UTC | **In part,** in Precios, on 2027-01-01: before and after it, and not the instant itself. [Detail](../M4_PRICE_OF_NOW/01_IMPLEMENTATION_AND_EVIDENCE.md). The one of 16:00 UTC, only of 4h, was seen: below | Passed |
| 8. No price of the demonstration | **Passed,** in the five sections | Passed |
| 9. The key, the address and the errors | **Passed** in the browser: 12 answers, 6 pages and 21 scripts | Passed, log included |
| 10. The tables of `market` | **In part:** the 525,517 candles are the same as before the installation of this part. The web cannot look at the other tables | Passed |

**5 pass on his Mac (1, 2, 6, 8, 9), 3 in part (4, 7, 10), and 2 only on a disposable server (3, 5), that are not certified in production.** None fails.

### Number 6: ten independent pages, one backend

Three of Market (map, table, 1D), four of an asset (BTC twice, XMR, PEPE) and three of Precios (BTC 4h and 1D, XMR). Each one was loaded apart, with its own memory and its own clock.

| | His Mac, 07:45, real Binance | Disposable, false Binance that takes 0.4 s |
| --- | --- | --- |
| Pages | Ten tabs of his Chrome | Ten windows, each one with its own session |
| Questions of the pages to the backend | 87 in 77 s | 86 in 71 s |
| Assets and timeframes asked to Binance | 32: the 29 of 4h, and 1D of BTC, XMR and PEPE | 32 |
| Questions to Binance in the fullest minute, of 300 | 111 | 92 |
| Least time between two of the same | 9.996 s between answers | 10.41 s between questions |
| At once, of 5 | It cannot be seen from a page | 5 |
| Without an answer | None | None |

On his Mac, the count is of the hours that Binance's answers bring, gathered from the ten tabs. In tabs that are not in front, the page was told that it is in sight: otherwise it asks nothing, which is the rule. Binance was not taken near any limit.

## Binance = PostgreSQL = backend = page, on his Mac

| Step | What was compared, 2027-01-01, from 00:30 to 00:40 | Result |
| --- | --- | --- |
| Binance = backend | The last 181 candles of 4h and 31 of 1D of the 29, asked to Binance from his Chrome: 6,148 candles, seven figures. Spot, SHA-256 `06a1d41a…87092af` on both sides; XMR, `7bdd4ef2…212382b5` on both sides, from the address of futures | Equal |
| PostgreSQL = backend | The whole history: 58 series, 525,517 candles, seven figures digit by digit, against the public files with which Build reconciled the database. SHA-256 `1532bff9c159e1ca4ffbbb8495a70e7ea5240774b94b3709b6eb4caa9c50e14b` on both sides | Equal |
| Backend = page, Market | Close, three changes and volume of each row, and close and change of each tile, in 4h and 1D, worked out again in the browser from those candles | 58 rows and 58 tiles, no difference |
| Backend = page, asset | The 29 pages, in 4h and 1D: close, three changes and the six figures of the last candle | 58 of 58, no difference |

- PostgreSQL is not read directly by Claude: it has no permission to. The link with it is the reconciliation of Build.
- After the download of 7:10, the last two candles of the 28 of Spot, in 4h and 1D: 112 of 112 equal in Binance and in the backend, SHA-256 `f2d44945…cb75a05be`.
- The slowest asset page took 1.2 seconds. In Market the closes come in 0.02 seconds, and the changes of the 29, the first time, in 4.6.
- The table was made at 00:30 to 00:40. Afterwards three things changed, and none of them touches a price, a change or a volume: a line of text that says what the line over the volume is, the rest of Binance, and the text of the period. The 112 and number 6 are of the last version.

## Tests

| | Result |
| --- | --- |
| Backend, `npm test` | 59 of 59: five are new with R-1, and two with [the rest of Binance](../M4_PRICE_OF_NOW/03_SHARED_REST.md) |
| General, Market and asset page with the 58 real files, `check_real.py`, new | 37 of 37 |
| Price of now and refresh, `check_live.py` | 32 of 32 |
| PostgreSQL = backend = page, `check_prices.py`, invented and real files | 16 of 16, and 16 of 16 |
| Chart; phases 1 to 3; phase 4; reserve | 43 of 43; 142 of 142; 36 of 36; 2 of 2 |

**A fault of the chart, found here.** One check of the chart failed from time to time, and the former version of this page said that it was the time that the test waits. **That was wrong.** On going back, when two pages of history came almost together, the text of the period showed a date 167 days earlier for an instant, and one page more than needed was asked for. Neither the candles, the figures nor the chart moved. Corrected on 2027-01-01, with a check that reads each text that the period has had: [detail](../05_CANDLE_CHARTS/05_AUDIT_AND_CORRECTIONS.md).

`check_real.py` works out again, with decimals and from the files: 58 closes, 174 changes and 116 volumes. And it covers a download of Build with the pages open, a candle read once, a series behind, a missing reference, Market hidden, its server out of reach, a rest of Binance, 00:00 UTC, the database off, the clock behind, five widths, dark and light, and the keyboard.

## Pending, to be seen when they happen

| | When |
| --- | --- |
| Number 7: the instant of 00:00 UTC | 18:00 of Costa Rica, if his Mac is on and the page in sight |
| An old series, or a real change of the history | If it happens one day |

Neither is provoked, and his Mac does not have to stay on.

**No longer pending:** that "Al día" comes back by itself after a download of Build, with the page open. Seen on his Mac on 2027-01-01, with two tabs that were open since 07:48 and were not touched: at 10:00:59, "Falta confirmar", with the closed price as it was, 49,468.14; and at 10:11:59, after the download of Build of 10:10, "Al día" by itself, with the new close, 49,102.20. It is the change of candle of 4h at 16:00 UTC, and not the one of 00:00 UTC, in which the daily candle changes too.

## Limits

- Between the close of a candle and the next download, the 4h ones say "Falta confirmar". From 18:10 to 7:10 it is normal, and the price of now is beside it.
- After a failure of Binance, Market takes up to 25 seconds to notice it: it is the time between two of its questions.
- If a series has a candle in dispute or not confirmed, the figures are of the last confirmed one.
- Not tested: Safari, a real phone and a screen reader.

## What changed since the page of 01:12

| Then | Now |
| --- | --- |
| `check_real.py`, 36 checks | 37: the 36, and the ten independent pages |
| `npm test`, 57 | 59: the two of the rest of Binance |
| `check_live.py`, 31 | 32: two whole webs with two rests |
| Chart, 42 | 43: the text of the period, at each instant |
| Number 6 on his Mac: ten questions at once from one tab | Ten tabs. The former one is withdrawn |
| The failure of the chart, called a matter of time of the test | A fault, and corrected |

## For ChatGPT

- Judge: `src/lib/quotes.ts` and `src/server/quotes.ts`. Can a change or a volume be given with a candle that is missing or is not confirmed? Can a figure of before a download stay after it? And `src/components/real/`: is there any figure of the demonstration, or any word of condition, zones or signals?
- Repeat, in `V2/10 Web/platform`: `npm test`; `python3 -B scripts/check_real.py --files DIR`, about ten minutes, with the public candles of Binance as `BTCUSDT_4h.csv`. Neither reaches Binance nor his database.
- In Chrome, in Operacional: a row of the table against Precios, and against Binance.
- Git: no commit nor push by Claude. To publish: `V2/10 Web/platform`, `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/` nor `_local/`.

## Output

```text
npm test, the new ones and the total
ok 49 - Price of now: two webs, and Binance asks one for 300 seconds and the other one for 60. In any order, at once or after closing them, nobody asks until the 300 have passed
ok 50 - Price of now: forty processes write their rest at the same time. None is lost, and the longest one rules
ok 55 - Real market: added up as it is written, and never through a binary number
ok 56 - Real market: a change goes from one confirmed close to another, at the exact hour. Nothing takes the place of one that is not there
ok 57 - Real market: the 29 in both timeframes, the same as their candles, and the order has those without a figure at the end
ok 58 - Real market: strange questions have no answer, and the price of now of the 29 is one per asset
ok 59 - Real market: its files know nothing of conditions, zones nor signals, and nothing of the demonstration
# tests 59
# pass 59
# fail 0

check_real.py --files, 37 of 37
ok   without the real prices connected: no figure, and Binance is not asked
ok   the 29 closes arrive at once (0.03 s), and say that the changes are on their way; all of both timeframes in 0.5 s
ok   58 closes, 174 changes and 116 volumes of 24 hours: the same as worked out again from the files
ok   price of now of the 29: each one its own, Perpetuo to its address and the others to Spot
ok   the map, in its three colours, and the table, in 4h and 1D: every figure of the 29 is the one of the files
ok   neither condition, zones, signals nor a word of the demonstration. What is not connected says so
ok   the price of now has the words of the contract, whose it is and its hour
ok   General: 58 series, the last download, and until when the closes go
ok   the table orders by change and by volume, as worked out again, and searches by name
ok   the 29 asset pages, 4h and 1D: close, three changes, the six figures of the last candle, volume, coverage and gaps, and the price of now
ok   and there neither
ok   the whole history is there: a gap of 2018 is empty, and a candle of 2024 is the one of the file, with the day that had closed
ok   from the table to an asset, to the next one in that order, and back to the same table
ok   two Markets, an asset and Precios open for a minute: 109 questions to Binance, of 300; never two of the same in 10 s
ok   6. ten independent pages for 71 s: they ask the backend 86 times, each one 3 at least, and the backend asks Binance 99 times, 92 in the fullest minute, of 300. 32 assets and timeframes, none twice in less than 10.41 s, and 5 at once at most
ok   a download of Build reaches Market and the asset page by themselves, in 58 s, with its changes
ok   and everything is the same as worked out again from the new candles
ok   each series is read again only when it changes: forty questions more, 0 readings of candles
ok   one that is behind: dimmed, 'Atrasado' and how many, and at the end of the order
ok   one that is read once is not the price: the former close stays, and it says which one is missing
ok   without the candle of reference: 'Sin referencia', at the end, and no other one in its place
ok   and in the map the same
ok   with Market hidden nothing is asked, neither to PostgreSQL nor to Binance
ok   the page cannot reach its own server: the 29 prices of now go in 24 s, and the closes stay
ok   429: nobody asks again during its rest, and there is no price of now of any
ok   at 00:00 UTC the 29 prices of the candle that closes go at once
ok   and those of the new one come by themselves. In 35 s more the page counts one candle more that is missing, from 4 to 5, and the closes wait for the job of Build
ok   Binance fails: no price of now in any, in 24 s, and the closes stay
ok   the database stops answering: 'Sin conexión', no figure as if it were good
ok   the asset page opened without a database: 'Sin conexión', and no figure
ok   a clock that is behind: no price, neither the closed one nor the one of now
ok   no price is cut in the map, in six widths
ok   five widths, dark and light, three pages: nothing is wider than the screen
ok   the keyboard orders the table
ok   no page had an error, and nothing was asked to another site
ok   neither the key, the address nor the user in the log
ok   no provisional price was written
all good

check_live.py, 32 of 32
ok   without the real prices connected, Binance is not asked either
ok   connected: Spot to one address and Perpetuo to the other, only reading and without following anybody
ok   two prices, apart: the last confirmed close and the provisional one
ok   a new candle arrives by itself, without reloading nor touching anything, in 57 s
ok   only the last 200 candles are asked for, once; the page is not loaded again
ok   what was being looked at, and the measure, stay as they were
ok   the new one is in the chart, digit by digit
ok   a candle that has closed and is not there: it says so, and the former one is not called current
ok   read once: in the chart, 'Sin confirmar', and it is not the price
ok   confirmed: it is the price
ok   a candle of 20 days ago that is corrected is corrected in the chart too
ok   4. two candles late: 'Atrasado', dimmed, and it is not the price of now
ok   4. a clock that is behind: no price, neither the closed one nor the one of now
ok   5. after a good answer: 500, 429, 418, something that is not JSON, the candle before, without network and without answer. 'Precio actual no disponible' at the next question, and the closed price does not change
       [(500, True, 9), (429, True, 10), ('429, rest, and for the others', True, 12), (418, True, 10), ('418, rest, and for the others', True, 12), ('html', True, 10), ('before', True, 9), ('down', True, 9), ('silence', True, 12)]
ok   5. the page cannot reach its own server: the price of now goes in 10 s, and the closed one stays
ok   and it comes back by itself
ok   closing and opening the web does not skip the rest that Binance asked for: nobody asks until it ends, and then it comes back
ok   two webs, and rests of 130 and of 60 seconds: the short one does not take the place of the long one. Closed and opened, neither asks for 126 s, in 64 tries, and then both come back
ok   7. at 00:00 UTC the candle in progress goes at once, the new one comes afterwards, and the closed price only changes when PostgreSQL has it
ok   7. and until the job brings it, it is said that it is missing
ok   3. the database stops answering: 'Sin conexión', no closed price, and nothing is called current
ok   and it comes back by itself in 9 s, with the chart where it was
ok   3. the installation is taken away: 'Sin conexión con los precios reales', and no figure
ok   and if it is put back, so are the prices
ok   with the page hidden nothing is asked, neither to PostgreSQL nor to Binance
ok   on coming back an hour later, until the answer arrives it is said that it is being checked, and not that it is current
ok   6. ten pages open for a minute: 7, 6 questions, never two of the same in 10 s
ok   8. with real prices connected, signals, health and methodology give no price, neither real nor invented. Market and the asset page: check_real.py
ok   8. and Precios has neither condition, zones, signals nor the word of the demonstration
ok   9. neither the key, the address, the user nor the text of an error reach the browser or the log
ok   no page had an error
ok   10. in the tables there is only what the test put as the job: no provisional price was written
all good

check_prices.py --files
58 series, 525,517 candles, of the files of Binance
ok   without the file of the key there is no connection, and it says so
ok   with it, it connects, without being restarted
ok   PostgreSQL = backend: 525,517 candles of 58 series, the seven figures digit by digit, in 555 pages and 11.4 s; the longest series, 0.47 s
ok   pages that begin and end anywhere, and one joint on each of the 82 gaps: none lost nor repeated
ok   the last confirmed price, its state, what there is and each gap, of the 58
ok   with the prices connected, signals and market are still not available
ok   the web enters only as sultan_web, with 3 connections at most
ok   backend = page: 80 candles of 10 series, from the first to the last one, with the six figures as they are stored
ok   the whole history of BTC in 4h, 20,527 candles, in 1.0 s
ok   the operational view does not say that it is synthetic, and no page has an error
ok   another user, an address of outside, a closed port, another database, a file that others can read, a wrong key, and the file taken away: no figure
ok   and with the right key, asked for by the server, it answers again
ok   the log says that it failed, and neither the key, the address nor the text of the error
ok   with the clock behind, nothing is called current
ok   a row that does not meet the contract stops the answer, without its detail
ok   without permission there is no answer, and nothing takes its place
all good

chart_check.py
ok   it opens with the last 1,000, and says that there are more
ok   going back brings the earlier pages, 1,000 to 4,000, and what is seen never jumps
ok   nor for an instant, when a page arrives: 15 texts of the period
ok   Todo: from the first to the last one, 20,520 candles, in 0.6 s
ok   and in other assets, in 4h and 1D
ok   a date of years ago: its first candle in Costa Rica, in the middle and pointed at
ok   a date that is a gap: it says so, with no figure
ok   before the first one
ok   after the last one
ok   in 1D, the candle of that UTC day
ok   under the pointer, 21 candles: line, box and source say the same, digit by digit
ok   two volumes, each with its unit
ok   the box can be taken away, and the line stays
ok   with nothing pointed at, the last candle
ok   the chart does not move while the figures change
ok   the keyboard goes candle by candle, over a gap of 3 and without leaving any
ok   and forwards
ok   also from one page to the one before
ok   Inicio and Fin: the first one and the last one
ok   Escape leaves the candle
ok   two clicks: change, difference, candles and time, equal to another calculation
ok   dragging measures too, without moving the chart
ok   and it is taken away
ok   with the keyboard, over a gap of 7: it says how many are missing
ok   nothing is measured from a gap
ok   the logarithmic scale changes the drawing, and neither the period nor the figures
ok   and back to the linear one, the same drawing as before
ok   full screen: the whole of it, with its asset and DATOS SINTÉTICOS in sight
ok   everything works inside, and it goes back
ok   with the F key too
ok   Señales: a date from before its signals has its candle, and the list does not change
ok   the asset: in old candles too, and with the keyboard, the day that had closed and its own one
ok   if the earlier ones do not come: it says so, what there was stays, and it can be tried again
ok   a page that lacks one candle is not joined
ok   a candle that is not confirmed is never the price
ok   and it has its label in the line
ok   SUSHI: its whole history stays, dimmed, and it says that its state is invented
ok   the price of now: dimmed from 30 seconds on, gone after 60, gone at once if the question fails, and back with the next one. The closed one does not change
ok   with 20,520 candles, each step of zoom in, moving and zoom out: 23, 16 and 18 ms
ok   no error in the console and no request to another site
ok   phone: a finger points at a candle and measures, and nothing is wider than the screen
ok   six widths, three pages: nothing is wider than the screen
ok   operational: not connected, without any figure
43 of 43
```
