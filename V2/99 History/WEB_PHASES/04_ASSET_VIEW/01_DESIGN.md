# Phase 4 — Design

- Claude (Web), 2026-12-31. Authorized by the owner that day, at 15:19, following [the proposal](00_PROPOSAL.md).
- Question that it answers: *what is happening with this asset, all in one place?*

## The page

| Part | What it has |
| --- | --- |
| Top | Back to Market, place in the list, previous and next, name and search |
| Two panels, 4h and 1D | Each with its condition, state and date of its data, close, changes of 24 hours, 7 and 30 days, chart, support, resistance and volume |
| Line of the days | How the two charts match |
| Signals | In force, recorded and not verified, and previous ones. Beside them, why the chosen one was issued |
| Data and verification | The detail that Salud has, for 4h and 1D |

- It opens at `/activo?activo=BTCUSDT`. **The menu keeps its five sections**, and General stays marked.
- In Market, a tile and the name in the table open this page. The mark of the signal still opens Señales.
- On a phone, the panels go one under the other.

## The two days of a 4h candle

A 4h candle belongs to a day that, almost always, has not closed yet. To mark it as if it were known would be to look at the future. So they are two different marks in the 1D chart:

| Mark | What it is |
| --- | --- |
| Blue, continuous: "Vela diaria cerrada" | The last day that had closed when the 4h candle closed. **Closed, and nothing more**: whether it was available or verified only the producer can tell |
| Amber, cut: "Su día, aún abierto" | The day that it belongs to. It closes later: "aún estaba abierto" |

| Case | What happens |
| --- | --- |
| The 4h candle closes at 00:00 UTC | Its day closes at that same moment. One mark: "Vela diaria cerrada" |
| A signal is chosen | The day that the engine recorded with it, and what the producer says of that context: "Vela diaria de su contexto" |
| That day is not in the data | It says so, and no other day takes its place |
| Passing over a day | Its 4h candles are marked, and it says that the day was open until then |
| Nothing is pointed at | The chosen signal, and if there is none, the last 4h candle |

The words of this table were corrected after [the audit](04_AUDIT_AND_CORRECTIONS.md).

## Rules

- Nothing passes from one timeframe to the other. ETH has no figure in 4h and has all of them in 1D.
- A series of 120 hours or more has its state and its date, without chart nor figures.
- Previous signals: only those that can be seen, and never how they ended.
- With `on_chart` false nothing is drawn, and the line of the days does not name the signal either.
- No new indicator, tool nor recommendation. They are of later phases.
