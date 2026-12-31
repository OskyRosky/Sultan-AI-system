# Phase 2 — Design: navigation and interaction

- Claude (Web), 2026-12-31. Authorized by the owner on 2026-12-31, in one delivery, without internal gates. **Not audited and not accepted.**
- The look, the architecture, the menu and the five sections of phase 1 stay. Everything is synthetic and labelled; the operational view is still without data.

## Charts: Precios históricos and Señales y motores

| Gesture | What it does |
| --- | --- |
| Drag | Selects a period and goes to it. With the hand, it moves |
| Shift and drag | The other of the two, for once |
| Wheel, or two fingers up and down | Zoom at the place of the pointer |
| Two fingers sideways, or Shift and wheel | Moves in time |
| Pinch on the trackpad | Zoom |
| Phone | One finger moves, two zoom |
| Keyboard | Arrows move, `+` and `-` zoom, `0` resets |
| Double click, or Restablecer | Returns to the start of that range |

- A click chooses a signal; only a movement of 6 px or more is a drag. The two never mix.
- The period on screen is written over the chart. It stays when a layer, the theme or the signal changes, except to go to a signal that is chosen out of view.
- It never shows fewer than 20 candles. With everything on screen, the wheel goes on down the page.
- The controls of signals, zones, trend and volume stay where they were.

## Salud del sistema

What was there stays. Under the matrix there is the detail of one asset, in 4h and 1D. It is chosen in the matrix, or in the picker with the 29. Four questions, apart:

| Question | What it says | Who says it |
| --- | --- | --- |
| Descarga | Up to date, or how many candles have not arrived. Last one downloaded | `market.candles` |
| Disponibilidad | Present, missing and since when | `market.candles` |
| Verificación | Two equal readings, waiting, or in dispute. Last one confirmed | `confirmed_at`, `disputed_at` |
| Procesamiento | Indicators, structure and signals, each apart | `calculations`, `valid_results`, `signal_work`, `signal_inputs` |

- **Without a record of its producer, it says "Sin evidencia".** It never takes one state from another: a candle can have arrived and not be confirmed.
- The two jobs are of all the assets at once, and it says so.
- Gaps: with their dates. **No document of Build gives the cause of any, so it says "sin documentar".** The field for a documented reason and its source is ready.

## Metodología

Nine topics, in order or by choosing one: purpose, architecture, data flow, engines, strategies and rules, documents and artifacts, built and pending, evaluations and limits, and how a signal is born, with its drawings of both sides.

- Two new diagrams: the architecture, whose nine parts explain themselves when chosen, and the way of a candle in eight steps, with what stops it.
- Each topic names the part of the document it comes from. If that part changes, the page says that the explanation has to be read again.
- The inventory has 26 files with the fingerprint of the moment. The phases of the blocks are read from `MASTER_STATUS.md` at that moment.
- The four comparisons of V2.4 say "Aún no evaluado". No figure of that evaluation was read or used.

## Adjustments of the audit

| Finding of ChatGPT | Now |
| --- | --- |
| The drawing did not fulfil the pivot of rule 1.0 | A new drawing, that the engine of Build itself recognizes as a signal of the rule, on both sides. The first step is the pivot: three candles before, three after, and known only when the third closes |
| The date of the data was mixed with the clock | "Corte: 30 dic 2026, 18:20" beside the label of synthetic data, and "Ahora: …" apart |
| `on_chart` | With `false`, neither the mark nor the levels are drawn. It is told in words, in the panel and in the table. The demonstration has two cases: SOL and ADA, 4h |
