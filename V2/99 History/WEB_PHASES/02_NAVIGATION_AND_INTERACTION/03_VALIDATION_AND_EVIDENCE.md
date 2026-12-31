# Phase 2 — Validation and evidence

- Claude (Web), 2026-12-31. **What follows is what Claude tested on its own work. It is not an audit.**

## Result

| Check | Where | Result |
| --- | --- | --- |
| Types and build | Linux, Node 22.24.0 | Correct |
| Backend, `tests/api.test.mts` | The same | 15 of 15 |
| Browser, `tests/browser_check.py` | Chromium | 95 of 95 |
| Drawing of the rule, `scripts/check_drawing.py` | Engine of Build, only read | Both sides are a signal of rule 1.0 |
| Known vulnerabilities, `npm audit` of production | Registry | 0 |
| Build and start with `START_V2.command` | The owner's Mac | Correct, 2026-12-31 14:00 |
| The five sections, and selecting a period by dragging in Precios históricos | Chrome, on the owner's Mac | Correct, 14:01. The owner saw it too: "ahora sí". [Picture from his Mac](screenshots/8_mac_chrome.jpg) |

## Each point of the assignment

| Asked | Evidence |
| --- | --- |
| Select a period, wheel, move, reset, trackpad, in the two pages | 13 checks in each page. [Selecting](screenshots/1_chart_selecting.jpg), [after](screenshots/1_chart_zoomed.jpg) |
| It does not interfere with the signals | Dragging chooses none; a click on a mark chooses it, also after a zoom |
| The 29 assets, from the matrix and from the picker, in 4h and 1D | The 29 opened one by one, 12 states in each. [ETH](screenshots/3_asset_health_eth.jpg), [BTC](screenshots/3_asset_health_btc.jpg) |
| Nothing inferred without evidence | Without records, 12 of 12 say "Sin evidencia" |
| Reason of the gaps, if documented | Tested with an invented reason. In the real documents there is none |
| Methodology of the whole system | The nine topics, [1](screenshots/4_methodology_1_proposito.jpg) to [9](screenshots/4_methodology_9_senal.jpg) |
| Pivots by rule 1.0 | [Drawing](screenshots/4_methodology_9_senal.jpg), [bearish side](screenshots/4_methodology_9_senal_bajista_condicion.jpg) |
| Cut and clock, apart | In the band of every picture |
| `on_chart`, with its levels | The chart is point by point the same as without that signal, in SOL and ADA. [SOL](screenshots/2_reserve_not_drawn.jpg) |
| Operational view without data | Five addresses, and every route |

## Found on the way and corrected

| Defect | Correction |
| --- | --- |
| Precios históricos drew itself without end and the menu did not answer | Corrected, and there is a check that at rest it does not draw |
| Hiding a layer moved the period on screen | It stays |
| On zooming, the target and the invalidation disappeared | They are cut at the edge, and the scale makes room for them |
| Two zones very near had their names crossed | Resistance above its zone, support below |
| On a phone, "3M" showed half | It shows the three months |
| A check of phase 1 pressed "Metodología" instead of "Todo", and passed | It presses the right button |

## Limits and pending

- **Nothing real is connected.** No figure is of the market, except the documents of Metodología. It delivers none of the 12 official criteria.
- The records of the producers are of the disposable database. The functions of `web.sql` do not give them yet: that is for the connection.
- Not tested: Safari, a real phone and a screen reader. The fingers were simulated, and also the trackpad.
- The chart holds the last 1,100 candles of 4h. If there were older gaps, it says how many, without their dates.
- The Spanish of Metodología is written by Claude from the documents. It has to be reviewed.
- A drag over a mark selects a period, and does not choose the signal. It is on purpose.

## For ChatGPT

- Judge: does the drawing fulfil the pivot, the condition and the zone of rule 1.0? Does any topic of Metodología say something different from its document? Does any state of Salud say more than its producer?
- Repeat: open `START_V2.command`; then, in `V2/10 Web/platform`, `npm test`; `python3 tests/browser_check.py` with Playwright; `python3 -B scripts/check_drawing.py` with pandas.
- Git: no commit nor push by Claude, as the owner ordered. To publish: `V2/10 Web/platform`, `WEB_PHASES/01_GENERAL_DESIGN` if it is not yet, `WEB_PHASES/02_NAVIGATION_AND_INTERACTION`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/`.

## Output

```text
ok 1 - the operational view gives no data, and it is the one by default
ok 2 - every answer of the demonstration says that it is synthetic, and none is kept
ok 3 - the universe is the 29 assets of Build, in two timeframes
ok 4 - the 58 series: columns of one length, gaps counted, signals on their candle
ok 5 - General adds what the series say
ok 6 - what is not in the closed lists is refused, always with the same answer
ok 7 - only this computer, and only reading
ok 8 - the methodology is read from the frozen rule and its fingerprint is the approved one
ok 9 - every explanation names its part of a document, and all are still the ones it was written from
ok 10 - the health of the 29 assets, in 4h and 1D, says only what a producer left
ok 11 - without a record of the producer the state is `none`, and never a good one
ok 12 - an asset out of the list is refused, as any other thing
ok 13 - the cut is the moment of the data, and not the clock
ok 14 - the demonstration has signals of the reserve, to prove that they are not drawn
ok 15 - the source has no address, key nor package of a database or an exchange
# tests 15
# pass 15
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
ok   a documented reason is shown with its source
ok   without evidence of the producer nothing is inferred
ok   the nine topics of the methodology
ok   each explanation tells its document, and none has changed
ok   it can be read in order
ok   the diagram of the architecture explains its 9 parts
ok   the inventory is searched
ok   the evaluations have no result
ok   the six steps of a signal, with the pivot first
ok   the bearish side is its mirror
ok   the condition marks its four pivots
ok   the cut of the data and the clock are two dates
ok   light mode
ok   and it stays after reloading
ok   operational /: no synthetic value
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
ok   contrast, dark: the lowest of the text colours is 6.36:1
ok   contrast, light: the lowest of the text colours is 4.99:1
ok   nothing is wider than a screen of 360
ok   nothing is wider than a screen of 768
ok   nothing is wider than a screen of 1024
ok   nothing is wider than a screen of 1512
ok   nothing is wider than a screen of 2560
95 of 95

bullish {'condition': 'rising', 'reaction': 'high volume', 'zone': [37.91, 43.09], 'pivots': 2, 'touches': 2, 'lows': [3, 11], 'highs': [7, 15]} OK
bearish {'condition': 'falling', 'reaction': 'high volume', 'zone': [37.91, 43.09], 'pivots': 2, 'touches': 2, 'lows': [3, 11], 'highs': [7, 15]} OK
```
