# Phase 5 — Validation and evidence

- Claude (Web), 2026-12-31. **What follows is what Claude tested on its own work. It is not an audit.** It is of the version delivered at 19:35. The audit, the corrections and what was seen on his Mac: [05_AUDIT_AND_CORRECTIONS.md](05_AUDIT_AND_CORRECTIONS.md).

## Result

| Check | Where | Result |
| --- | --- | --- |
| Types and build | Linux, Node 22 | Correct |
| Chart, `tests/chart_check.py` | Chromium | 41 of 41, all new |
| Backend, `tests/api.test.mts` | The same | 37 of 37, 7 new |
| Phase 4, `tests/asset_check.py` | Chromium | 36 of 36 |
| Phases 1 to 3, `tests/browser_check.py` | Chromium | 142 of 142 |
| Reserve, `tests/reserve_check.py` | A temporary copy of the platform | 2 of 2 |
| PostgreSQL = backend = page, `scripts/check_prices.py` | Disposable server, invented candles | 16 of 16 |
| The same, with the public files of Binance | Disposable server | 16 of 16 |
| Drawing of the rule | Engine of Build, only read | Both sides correct |
| Known vulnerabilities, `npm audit` | Registry | 0 |
| The owner's Mac | `START_V2.command` and his Chrome | Opened at 20:07 |

## The seven criteria of the proposal

| # | Criterion | State | Evidence |
| --- | --- | --- | --- |
| 1 | From the last candle to the first one, in 4h and 1D of the 29, without repeating nor losing any, gaps in their place | Delivered | 58 series, whole, two times: with invented candles and with those of Binance |
| 2 | A date leads to its candle, and says if it is not there | Delivered | Exact, gap, before the first, after the last, 4h and 1D |
| 3 | The line, the box and the measure say the figures of the backend, exactly | Delivered | Digit by digit. The measure, against another calculation |
| 4 | Mouse, keyboard and finger | Delivered | Pointing and measuring, in the three. Going to a date, with its form |
| 5 | The reserve gives no trace | Delivered | 174 hidden signals: 91 answers and 29 pages, the same |
| 6 | The whole history moves smoothly on his Mac, with the time measured | Delivered | 13 ms each step, with the 20,520 candles |
| 7 | Phases 1 to 4 still pass, and the operational view gives no figure | Delivered | The table above |

## The real candles, on a disposable server

**It is not the owner's database, and it is not a finished reconciliation.** The 58 files of Build were read from his Mac, without changing them, and put in a PostgreSQL that is deleted at the end, with the functions of Build as they are.

| What | Result |
| --- | --- |
| Candles of 58 series, seven figures each, as text | 525,517 of 525,517 equal between PostgreSQL and the backend |
| Pages of 1,000 | 555, in 16.8 s. The longest series, 0.72 s |
| Joints between two pages put on purpose on each of the 82 gaps | None lost nor repeated |
| 36 pages that begin and end anywhere | The same |
| 80 candles of 10 series, from the first to the last one, read on the page | The six figures as they are stored |
| BTC in 4h, whole, on the page | 20,527 candles in 1.6 s. [Picture](screenshots/15_real_prices_on_a_disposable_server.jpg) |
| The 58 files together, SHA-256 | `6d310e0dc746d21cd3547925af57d87407ed63a904a6062ff4d018d9d0693845`, the one that Build published |

Still to be proved by others: that his database has the same, by `INSTALL_PRICES.command`; that it is equal to Binance today; and an independent audit of this.

## Speed, with the 20,520 candles of BTC in 4h

Chromium in Linux, invented candles.

| What | Time |
| --- | --- |
| From the last 1,000 to the whole history | 0.6 to 1.0 s |
| Each step of zooming in, moving and zooming out: middle one | 30, 18 and 19 ms |
| The slowest 5 of 100 | 37, 20 and 26 ms |

On his Mac: the whole history in 0.3 s, and 13 ms each step.

## What was found and corrected

| What | Now |
| --- | --- |
| With a history since 2017, Salud called each old gap a trouble of today | Only those of the last 30 days. All of them stay in "Huecos históricos", with their year |
| The bars of volume moved away from their candles by the numbers of the axis | The two drawings have the same width |
| With very many candles the bars lost their colours | Drawn in another way |
| A failed connection wrote the address of the database in the log | Only the code of the error |
| The list of gaps of Precios showed the oldest first | The newest first |

## Pictures

[Precios](screenshots/1_prices.jpg), [whole history](screenshots/2_whole_history_linear.jpg), [logarithmic](screenshots/3_whole_history_log.jpg), [a date](screenshots/4_go_to_a_date.jpg), [a date without a candle](screenshots/5_a_date_without_candle.jpg), [measure](screenshots/6_measure.jpg), [full screen](screenshots/7_full_screen.jpg), [Señales, light](screenshots/8_signals_light.jpg), [the asset in 2023](screenshots/9_asset_old_date.jpg), [SUSHI, invented state](screenshots/10_sushi_invented_state.jpg), [phone](screenshots/11_phone.jpg), [wide, light](screenshots/12_wide_light.jpg), [operational](screenshots/13_operational.jpg), [Salud](screenshots/14_health.jpg).

## Limits

- **What the owner sees is invented and says so.** It delivers none of the 12 official criteria. The prices of before 2026 in the demonstration are invented too.
- Only the first 1,100 candles counted from the last one, more or less, have condition, zones and signals, as before. Further back there are prices and volume.
- The price of now of Binance is not built: [note for Build](04_NOTE_FOR_BUILD.md).
- In 4h, a date leads to the first candle of that day in Costa Rica, that opens at 02:00 because of UTC.
- Full screen on an iPhone uses the whole page, and not the one of the system.
- Not tested: Safari, a real phone, a screen reader and the change of candle at 00:00 UTC.

## For ChatGPT

- Judge: can a candle be lost or repeated between two pages without being noticed? Does any figure of the line, the box or the measure differ from the source in one digit? Does anything look current without being so? Can anything of the reserve be deduced when going back?
- Judge the connection, `src/server/operational/prices.ts`, before the owner's database is used: who enters, what is read, and what is said when it fails.
- Repeat, in `V2/10 Web/platform`, with V2 open: `npm test`, `python3 tests/chart_check.py`, `asset_check.py`, `reserve_check.py`, `browser_check.py`. With PostgreSQL 16 installed: `python3 -B scripts/check_prices.py`, and with `--files` and the folder of the candles of Build. It makes its own server and has no way to be given another.
- `src/lib/candles.ts` and `src/server/prices.ts` can be read and tested without a server.
- Git: no commit nor push by Claude, as the owner ordered. To publish: `V2/10 Web/platform`, `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/`.

## Output

```text
ok 1 - the operational view gives no data, and it is the one by default
ok 2 - every answer of the demonstration says that it is synthetic, and none is kept
ok 3 - the universe is the 29 assets of Build, in two timeframes
ok 4 - the 58 series: columns of one length, gaps counted, signals on their candle
ok 5 - General adds what the series say
ok 6 - Market: exactly the 29 assets of Build, and 58 asset and timeframe
ok 7 - Market: every figure is the one of its series, and each change is between two closes at the exact hour
ok 8 - Market: each state of the data allows what the contract says, and nothing else
ok 9 - Market: a missing candle of reference gives no change, and neither a neighbour, a zero nor another timeframe takes its place
ok 10 - Market: 4h and 1D do not mix
ok 11 - Market: the reserve. With the hidden signals or without them, the same answer, order and counts
ok 12 - Market: filters, alone and together, and every order, against another way of calculating them
ok 13 - Market: only a signal that is issued is in force. One that is recorded and not verified now is another thing in counts, filters and order
ok 14 - a signal that is verified in part says which part, only with the evidence of the producer
ok 15 - Market: the address keeps the view, and only takes values of its lists
ok 16 - what is not in the closed lists is refused, always with the same answer
ok 17 - only this computer, and only reading
ok 18 - the methodology is read from the frozen rule and its fingerprint is the approved one
ok 19 - every explanation names its part of a document, and all are still the ones it was written from
ok 20 - the health of the 29 assets, in 4h and 1D, says only what a producer left
ok 21 - health tells what is observed, and gives nobody the blame nor a cause that is not recorded
ok 22 - without a record of the producer the state is `none`, and never a good one
ok 23 - an asset out of the list is refused, as any other thing
ok 24 - the cut is the moment of the data, and not the clock
ok 25 - the demonstration has signals of the reserve, to prove that they are not drawn
ok 26 - the source has no address nor key. The only package of a database is used in one file, that is off
ok 27 - Asset: the daily candle of a 4h one. Never one that had not closed at that moment
ok 28 - Asset: that day is the one that the engine recorded in every 4h signal, and 1D signals have none
ok 29 - Asset: before and next follow Market, and the address keeps how Market was
ok 30 - Asset: closed, available and verified are three things. The last two only with the evidence of the producer
ok 31 - Prices: the page is the contract of Build, and the figures are text from the source to the page
ok 32 - Prices: the 58 series from the last candle to the first one, page by page, without losing nor repeating any
ok 33 - Prices: two pages that do not touch are not joined
ok 34 - Prices: a row that does not meet the contract stops everything. It is never corrected
ok 35 - Prices: strange questions have no answer
ok 36 - Prices: the exact value, easier to read and never another one
ok 37 - Prices: change, measure and date. Nothing is measured over what is not there
# tests 37
# pass 37
# fail 0

ok   it opens with the last 1,000, and says that there are more
ok   going back brings the earlier pages, 1,000 to 4,000, and what is seen never jumps
ok   Todo: from the first to the last one, 20,520 candles, in 0.7 s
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
ok   with 20,520 candles, each step of zoom in, moving and zoom out: 25, 19 and 17 ms
ok   no error in the console and no request to another site
ok   phone: a finger points at a candle and measures, and nothing is wider than the screen
ok   six widths, three pages: nothing is wider than the screen
ok   operational: not connected, without any figure
41 of 41

ok   each of the 29 opens by its address, with the figures of the backend in 4h and in 1D: 0 differences
ok   the signals of the 29 are those that can be shown, inside of the chart, and no other
ok   a series of 120 hours or more has its state, its date and its history, and no figure of now
ok   the same as Precios, Señales and Salud say
ok   4h and 1D are side by side, and as high
ok   over a candle without a signal, it only says that the day had closed
ok   over 124 candles of 4h: the day that had closed and the day that it belongs to are the right ones, and are told apart; 21 close at 00:00 UTC
ok   the two marks are never one over the other
ok   over a day, its six candles of 4h are marked, and it says that the day was open until then
ok   and it calls the context available or verified only if the producer does: {'not verified': 2, 'verified': 23}
ok   a context that the engine did not have: the day had closed, and it was not available, with the reason
ok   a signal that is chosen marks the day that the engine recorded, which had already closed
ok   with on_chart false neither chart nor the line of the days changes with the signal or without it
ok   and the test sees it if it is drawn
ok   SOL: in words, in force, verified in part, with the part that is missing
ok   SOL: its day had closed, and it claims neither that it was available nor verified
ok   ETH: its 4h has no figure, and its 1D has all of them
ok   ETH: two that are recorded, apart, and none in force
ok   WOO: former figures, dimmed, with the hour of the one that is missing
ok   SUSHI: two charts with its history, and the day of its last candle
ok   nothing tells how a signal ended, nor recommends
ok   from the table: the second one, and its place with the filters
ok   next goes through all of them in the order of Market, and stops at the last
ok   before, with the keyboard
ok   Volver al mercado: the same view, filters and order
ok   and so does the button of the browser, from any of them
ok   search, and one that is out of the filters says so
ok   search by the common name
ok   through Precios and back, Market is still the same
ok   from the map, the order of the map
ok   an asset that is not one of the 29 says so
ok   the way back only takes what Market knows
ok   no error in the console and no request to another site
ok   phone: one chart under the other, and nothing wider than the screen
ok   the two charts begin at the same height, in four widths
ok   operational: not available, and no figure
36 of 36

ok   174 hidden signals in 29 assets: the 91 answers are the same, byte by byte
ok   and the 29 asset pages say the same

ok   opens on General, in the demonstration
ok   menu: Precios históricos
ok   menu: Señales y motores
ok   menu: Salud del sistema
ok   menu: Metodología
ok   menu: General
ok   29 tiles in the market, each with the way to its page
ok   positions, P&L and Fear & Greed not available
ok   a tile opens its asset
ok   the picker has the 29
ok   search and Enter choose the asset
ok   the timeframe changes and stays in the address
ok   a price that is not confirmed is never the price, and it says so
ok   the box of a candle has its values
ok   the wheel zooms
ok   the range changes the chart
ok   another signal changes its explanation
ok   state and verification, always two labels
ok   Señales: ETH has no signal in force, and says why
ok   Señales: SOL says which part is not verified, and that it is still issued
ok   no signal in force is told as a state, and no old one is opened
ok   the probability is not estimated
ok   a layer can be hidden
ok   /precios: Restablecer waits until something changes
ok   /precios: dragging selects a period: 04 oct 2026 a 30 dic 2026 -> 03 nov 2026 a 03 dic 2026
ok   /precios: dragging does not choose a signal
ok   /precios: Restablecer returns to the start
ok   /precios: with the hand, dragging moves and keeps the width: 04 sept 2026 a 04 dic 2026
ok   /precios: Shift changes the mode for once
ok   /precios: double click returns to the start
ok   /precios: the wheel zooms: 18 oct 2026 a 23 dic 2026
ok   /precios: two fingers sideways on the trackpad move: 29 sept 2026 a 05 dic 2026
ok   /precios: pinching on the trackpad zooms
ok   /precios: the keyboard does the same
ok   /precios: it never shows fewer than 20 candles
ok   /precios: with everything seen, the wheel goes on down the page
ok   /senales: Restablecer waits until something changes
ok   /senales: dragging selects a period: 04 dic 2026 a 30 dic 2026 -> 14 dic 2026 a 24 dic 2026
ok   /senales: dragging does not choose a signal
ok   the period stays when a layer is hidden
ok   /senales: Restablecer returns to the start
ok   /senales: with the hand, dragging moves and keeps the width: 24 nov 2026 a 24 dic 2026
ok   /senales: Shift changes the mode for once
ok   /senales: double click returns to the start
ok   /senales: the wheel zooms: 09 dic 2026 a 30 dic 2026
ok   /senales: two fingers sideways on the trackpad move: 02 dic 2026 a 24 dic 2026
ok   /senales: pinching on the trackpad zooms
ok   /senales: the keyboard does the same
ok   /senales: it never shows fewer than 20 candles
ok   /senales: with everything seen, the wheel goes on down the page
ok   without a zoom, a click on a mark chooses its signal
ok   after selecting a period, a click on a mark chooses its signal
ok   /precios: at rest the chart does not draw again
ok   /senales: at rest the chart does not draw again
ok   SOLUSDT: with on_chart false the chart is, point by point, the one without that signal
ok   SOLUSDT: and if it were true it would be drawn
ok   SOLUSDT: it is said in words
ok   ADAUSDT: with on_chart false the chart is, point by point, the one without that signal
ok   ADAUSDT: and if it were true it would be drawn
ok   ADAUSDT: it is said in words
ok   the matrix has 58 places to choose
ok   each of the 29 opens its detail, with six states in two timeframes
ok   download, availability, verification and processing are apart: ETH 4h arrived, lacks some old ones, and is not confirmed
ok   last downloaded and last confirmed are two dates
ok   the picker chooses too, and the address keeps it
ok   a gap without a documented reason says so
ok   Salud gives no cause without a record
ok   a documented reason is shown with its source
ok   without evidence of the producer nothing is inferred
ok   the nine topics of the methodology
ok   each explanation tells its document, and none has changed
ok   V1 is told with its real candles of BTC and ETH, and as never a whole operational platform
ok   it can be read in order
ok   the diagram of the architecture explains its 9 parts
ok   the inventory is searched
ok   the evaluations have no result
ok   the six steps of a signal, with the pivot first
ok   the bearish side is its mirror
ok   the condition marks its four pivots
ok   Market is in General and opens on the map, with the 29
ok   the map: what is not up to date has no figure of today
ok   the map: a signal in force, and one that is recorded and not verified now, have another mark
ok   and in words
ok   the summaries count 7 in force, and 2 apart
ok   every tile without data up to date says the date of its last candle, and no other one does
ok   the map by volume, by condition and by change
ok   the table is one click away, with the 29
ok   the table has every column that was asked for
ok   BTC: pair, close, changes, both conditions, volume, zones, signal with its two labels, and date
ok   ADA goes up in price in 24 hours and down in its 1D condition: two different things
ok   ETH: its 4h is not definitive and has no figure; its 1D condition does not suffer
ok   SUSHI: older than 120 hours, only its state and date
ok   LTC and WOO: former figures, dimmed and with their notice
ok   no signal is told with the same words for all
ok   the table: which part is not verified, by the producer
ok   the filters do not mix the two: ETH is not in Alcista vigente nor in Bajista vigente
ok   every order leaves at the end what is not up to date, up and down
ok   one more press turns the order, and the address keeps it
ok   search by name
ok   search by pair
ok   filters together
ok   when none is left it says so, and gives a way back
ok   and they are all back
ok   filter by the state of the data
ok   a part of Condición del mercado filters too, in its timeframe
ok   reloading keeps view, timeframe, filters and order
ok   the asset opens its page
ok   and going back finds the market as it was
ok   the signal opens Señales y motores
ok   from the map too, with the timeframe
ok   the keyboard orders the table
ok   an address that is badly written opens the usual view
ok   without the candle of reference it says so, without a zero, and goes at the end
ok   and in the map too
ok   if the rule cannot be read, there is no filter of high volume
ok   the reserve is not named, counted nor hinted at
ok   an order is not a recommendation, and it says so
ok   the cut of the data and the clock are two dates
ok   light mode
ok   and it stays after reloading
ok   operational /: no synthetic value
ok   operational /?vista=tabla&orden=cambio24: no synthetic value
ok   operational /precios: no synthetic value
ok   operational /senales: no synthetic value
ok   operational /salud: no synthetic value
ok   operational /salud?activo=ETHUSDT: no synthetic value
ok   operational /activo?activo=BTCUSDT: no synthetic value
ok   without the backend it says that there is no connection
ok   no error in the console and no request to another site
ok   phone: the menu opens, goes and closes
ok   phone: one finger moves: 04 oct 2026 a 30 dic 2026 -> 23 ago 2026 a 22 nov 2026
ok   phone: two fingers zoom: 28 sept 2026 a 25 oct 2026
ok   phone: the table slides and the name of the asset stays
ok   contrast, dark: the lowest of the text colours is 6.36:1
ok   contrast on the map, dark, by change, condition and volume: 6.07:1
ok   contrast, light: the lowest of the text colours is 4.99:1
ok   contrast on the map, light, by change, condition and volume: 8.61:1
ok   nothing is wider than a screen of 360
ok   nothing is wider than a screen of 768
ok   nothing is wider than a screen of 1024
ok   nothing is wider than a screen of 1512
ok   nothing is wider than a screen of 2560
142 of 142

bullish {'condition': 'rising', 'reaction': 'high volume', 'zone': [37.91, 43.09], 'pivots': 2, 'touches': 2, 'lows': [3, 11], 'highs': [7, 15]} OK
bearish {'condition': 'falling', 'reaction': 'high volume', 'zone': [37.91, 43.09], 'pivots': 2, 'touches': 2, 'lows': [3, 11], 'highs': [7, 15]} OK

check_prices.py, with the public files of Binance, on a disposable server
58 series, 525,517 candles, of the files of Binance
ok   without the file of the key there is no connection, and it says so
ok   with it, it connects, without being restarted
ok   PostgreSQL = backend: 525,517 candles of 58 series, the seven figures digit by digit, in 555 pages and 16.8 s; the longest series, 0.72 s
ok   pages that begin and end anywhere, and one joint on each of the 82 gaps: none lost nor repeated
ok   the last confirmed price, its state, what there is and each gap, of the 58
ok   with the prices connected, signals and market are still not available
ok   the web enters only as sultan_web, with 3 connections at most
ok   backend = page: 80 candles of 10 series, from the first to the last one, with the six figures as they are stored
ok   the whole history of BTC in 4h, 20,527 candles, in 1.6 s
ok   the operational view does not say that it is synthetic, and no page has an error
ok   another user, an address of outside, a closed port, another database, a file that others can read, a wrong key, and the file taken away: no figure
ok   and with the right key, asked for by the server, it answers again
ok   the log says that it failed, and neither the key, the address nor the text of the error
ok   with the clock behind, nothing is called current
ok   a row that does not meet the contract stops the answer, without its detail
ok   without permission there is no answer, and nothing takes its place
all good
```
