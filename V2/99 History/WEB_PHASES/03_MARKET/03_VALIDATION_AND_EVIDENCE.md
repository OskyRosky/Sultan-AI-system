# Phase 3 — Validation and evidence

- Claude (Web), 2026-12-31. **What follows is what Claude tested on its own work. It is not an audit.**

## Result

| Check | Where | Result |
| --- | --- | --- |
| Types and build | Linux, Node 22.24.0 | Correct |
| Backend, `tests/api.test.mts` | The same | 24 of 24, 8 new |
| Browser, `tests/browser_check.py` | Chromium | 133 of 133, 36 new |
| Drawing of the rule | Engine of Build, only read | Both sides correct |
| Known vulnerabilities, `npm audit` of production | Registry | 0 |
| Build and start with `START_V2.command` | The owner's Mac | Correct, 14:56 Costa Rica, outside the runs of Build |
| Market in his Chrome | The same | Map and table, 14:57. [Map](screenshots/6_mac_map.jpg), [table](screenshots/6_mac_table.jpg) |
| Figures, asked from his Chrome | The same | 29 assets, 58 series, 162 of 162 changes equal to their series. The five sections answer |

## The seven criteria

| # | Criterion | State | Evidence |
| --- | --- | --- | --- |
| 1 | The 29 assets are in the map and in the table, in 4h and 1D | Delivered | Exactly 29 different ones and 58 series, in backend and browser |
| 2 | Each figure is the one of its series | Delivered | Close, condition, volume, zones and signals of the 58, and 162 changes calculated again in another way |
| 3 | Order, filters and search, alone and together | Delivered | 576 combinations of filters against another calculation; the 12 columns in both directions and timeframes; search by symbol, pair and name |
| 4 | Data that is not up to date never looks current | Delivered | The five states are in the demonstration, and each one shows only what the contract allows. [Picture](screenshots/2_table_states.jpg) |
| 5 | A signal of the reserve gives no trace | Delivered | With more than 100 hidden signals added, the same answer, counts, filters and order |
| 6 | His Mac, a phone, keyboard, dark and light | Delivered in part | His Mac: opened and checked. Phone: simulated. Contrast on the map: 6.07:1 in dark and 8.61:1 in light |
| 7 | The operational view gives no figure | Delivered | Route and page. [Picture](screenshots/4_operational.jpg) |

## The other checks that were asked for

| Check | Result |
| --- | --- |
| Changes of 24 hours, 7 and 30 days | 162 of 162: 54 series with figures, by 3. The other 4 give none, because of their state |
| Gaps, and candles of reference that are missing | Taking away the exact candle: no figure, its reason, and at the end of the order. The neighbours are not used |
| 4h and 1D independent | ETH has no 4h condition and keeps the 1D one. The order by a condition does not depend on the timeframe that is open |
| Regressions in the five sections | The checks of phases 1 and 2 still pass |

## Pictures

[Map](screenshots/1_map.jpg), [by condition in 1D](screenshots/1_map_condition.jpg), [by volume and filtered](screenshots/1_map_volume_filtered.jpg), [table](screenshots/2_table.jpg), [filters together](screenshots/3_filters_together.jpg), [light map](screenshots/4_light_map.jpg), [light table](screenshots/4_light_table.jpg), [phone, map](screenshots/5_phone_map.jpg), [phone, table](screenshots/5_phone_table.jpg).

## Limits

- **Everything is synthetic.** It delivers none of the 12 official criteria.
- In the demonstration no series has a gap exactly on a date of reference. That case was tested by taking the candle away.
- On a screen of 1,512 px or less, and on a phone, the table slides sideways. The name of the asset stays.
- A support can be above the close, and a resistance below it. The zones are the ones that the engine gives, and Market only says on which side they are.
- The common names of the assets are written by Claude, only to search. Build gives the symbols.
- The page does not ask again by itself: a signal whose window ends stays until reloading. It is for the real connection.
- Not tested: Safari, a real phone and a screen reader. On his Mac, the filters and the figures were checked; the way to an asset and back, only in Chromium.

## For ChatGPT

- Judge: is the change of price always between two exact closes of the same timeframe? Does any state show more than V2_7_CONTRACT.md allows? Can anything of the reserve be deduced?
- Repeat: open `START_V2.command`; then, in `V2/10 Web/platform`, `npm test`, and `python3 tests/browser_check.py` with Playwright. `src/lib/market.ts` and `side` in `src/server/calculate.ts` can be read and tested without a server.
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
ok 13 - Market: the address keeps the view, and only takes values of its lists
ok 14 - what is not in the closed lists is refused, always with the same answer
ok 15 - only this computer, and only reading
ok 16 - the methodology is read from the frozen rule and its fingerprint is the approved one
ok 17 - every explanation names its part of a document, and all are still the ones it was written from
ok 18 - the health of the 29 assets, in 4h and 1D, says only what a producer left
ok 19 - health tells what is observed, and gives nobody the blame nor a cause that is not recorded
ok 20 - without a record of the producer the state is `none`, and never a good one
ok 21 - an asset out of the list is refused, as any other thing
ok 22 - the cut is the moment of the data, and not the clock
ok 23 - the demonstration has signals of the reserve, to prove that they are not drawn
ok 24 - the source has no address, key nor package of a database or an exchange
# tests 24
# pass 24
# fail 0

ok   opens on General, in the demonstration
ok   menu: Precios históricos
ok   menu: Señales y motores
ok   menu: Salud del sistema
ok   menu: Metodología
ok   menu: General
ok   29 tiles in the market
ok   positions, P&L and Fear & Greed not available
ok   a tile opens its asset
ok   the picker has the 29
ok   search and Enter choose the asset
ok   the timeframe changes and stays in the address
ok   a series without a definitive reading says so
ok   the box of a candle has its values
ok   the wheel zooms
ok   the range changes the chart
ok   another signal changes its explanation
ok   state and verification, always two labels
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
ok   download, availability, verification and processing are apart: ETH 4h arrived, complete, and is not confirmed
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
ok   the map by volume, by condition and by change
ok   the table is one click away, with the 29
ok   the table has every column that was asked for
ok   BTC: pair, close, changes, both conditions, volume, zones, signal with its two labels, and date
ok   ADA goes up in price in 24 hours and down in its 1D condition: two different things
ok   ETH: its 4h is not definitive and has no figure; its 1D condition does not suffer
ok   SUSHI: older than 120 hours, only its state and date
ok   LTC and WOO: former figures, dimmed and with their notice
ok   no signal is told with the same words for all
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
ok   the asset opens Precios históricos with its timeframe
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
ok   without the backend it says that there is no connection
ok   no error in the console and no request to another site
[]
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
133 of 133

bullish {'condition': 'rising', 'reaction': 'high volume', 'zone': [37.91, 43.09], 'pivots': 2, 'touches': 2, 'lows': [3, 11], 'highs': [7, 15]} OK
bearish {'condition': 'falling', 'reaction': 'high volume', 'zone': [37.91, 43.09], 'pivots': 2, 'touches': 2, 'lows': [3, 11], 'highs': [7, 15]} OK
```
