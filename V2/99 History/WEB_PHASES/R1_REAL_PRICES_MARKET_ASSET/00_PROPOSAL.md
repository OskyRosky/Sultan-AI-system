# R-1 — Real prices in Market and in the asset page: proposal

- Claude (Web), 2026-12-31. Asked for by the owner that day, at 22:08. **Authorized by him on 2027-01-01, at 00:03 and at 05:14, and built that day: [implementation and evidence](01_IMPLEMENTATION_AND_EVIDENCE.md).** What follows is the proposal as it was written. It is not phase 6.
- Question that it answers: *how are my 29 assets really, and what is this one doing?*

## Today

Only Precios históricos shows real figures. In the operational view, General, Market and the asset page say that they have none. The functions of Build that are already installed are enough for both: **nothing new is asked of Build.**

## Market, inside of General

The approved design stays: map first, table one click away.

| Part | Real | How |
| --- | --- | --- |
| Map | Close, and change of 24 hours, 7 and 30 days | The colour is the change that is chosen |
| Table | Asset, Spot or Perpetuo, close, three changes, volume of 24 hours in USDT, state and date | Order and filters by each of them |
| Price of now | The one of Binance, provisional | Apart from the close, with its hour. It enters no change |
| Top of General | Series up to date, last download | The same as Precios |
| Condition, zones, volume against its mean, signals, and their filters | **Not there.** One line says "Condición y señales: sin conectar" | The demonstration keeps them, as it is |

## Asset page

| Part | Real | How |
| --- | --- | --- |
| Top | Price of now, provisional | As in Precios |
| Two panels, 4h and 1D | Close, state, three changes, and the chart with the whole history, its gaps and the candle in progress | The same chart, without zones, condition nor marks of signals |
| Line of the days | Which daily candle had closed when a 4h one closed | By the clock, as today. It says nothing of the context of a signal |
| Data | Coverage, gaps, confirmed or pending, last download | Of the prices only. Nothing of the engine |
| Signals, and why | **Not there.** "Señales: sin conectar" | No list, no count and no empty place that depends on them |

## Rules

- In one view everything is real, or everything is invented. An answer of the other kind is refused, as today.
- Each change is between two confirmed closes, at the exact hour: 24 hours, 7 or 30 days before. If that candle is not there, "sin referencia". No other takes its place.
- A series that is behind has no change of today: it is dimmed, with its date. Spot and Perpetuo are always told apart.
- `web.market()` and `web.signals()` are not asked for, and are not installed. The reserve of 2026 cannot leave a trace, because nobody asks for a signal.
- Order and colour are not a recommendation.

## Cost for the Mac and for Binance

| What | How much |
| --- | --- |
| The 58 closes and their state | One question, 0.01 s |
| The three changes and the volume of 24 hours of the 29 | 29 questions of about 0.33 s, three at once: **about 3 s, and only after each download of Build.** They stay in the memory of the server until the next one |
| Price of now of the 29 | **Every 25 seconds, and only with Market in sight:** 70 questions in a minute of the 300 that the contract allows |
| Two charts of the asset page | As two of Precios |

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | The 29 closes, 87 changes and 29 volumes equal another calculation from the files of Build |
| 2 | Each figure of Market and of the asset page is the one of Precios |
| 3 | No figure, word, filter, count nor empty place of condition, zones or signals in the operational view |
| 4 | Without the database, without Binance, with a series behind, without the candle of reference: each one says what it is |
| 5 | The limits of the contract are kept with Market, an asset page and Precios open at once |
| 6 | They keep themselves up to date after a download, without reloading |
| 7 | His Mac, phone, keyboard, dark and light. Phases 1 to 5 and M-4 still pass, and the demonstration does not change |

Not included: Señales, Salud, any indicator, and phase 6.

## For the owner to decide

**Answered on 2027-01-01:** "Oscar approves the complete R-1 proposal". Price of now of the 29, yes, every 25 seconds. The map begins with the change of 24 hours. Two differences with what follows: the questions for the changes go two at once and not three, and the line at the top of General is a panel for each thing that is not connected.

1. Does he authorize R-1 with this scope?
2. **Price of now in Market, yes or no?** Recommended: yes. From 18:10 until 7:10 there is no download, and without it Market would show closes of up to 13 hours ago.
3. **What colour does the map begin with?** Recommended: the change of 24 hours.
