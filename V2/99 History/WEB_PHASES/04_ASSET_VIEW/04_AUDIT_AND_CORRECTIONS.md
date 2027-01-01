# Phase 4 — Audit of ChatGPT and correction

- Audit relayed by the owner on 2026-12-31, 17:46 Costa Rica. Correction by Claude (Web) the same day. **ChatGPT confirms it, relayed that day at 18:12:** 31,900 invented candles of 4h and 283 visible signals, with closed, available and verified told apart. **The owner formally accepts phase 4 at that same moment:** design and functionality, and neither real data nor any of the 12 criteria.

## What ChatGPT says

| | Verdict |
| --- | --- |
| Phase 3 | Its three findings are corrected. No further code corrections |
| Phase 4 | Favorable, with one minor correction |

| Check | Who did it |
| --- | --- |
| TypeScript | ChatGPT, independently |
| The daily candle of 2,190 candles of 4h, by the clock | ChatGPT, independently |
| The daily candle of 283 visible 4h signals: none closes after the publication | ChatGPT, independently |
| The checks in the browser and on the owner's Mac | **Only Claude** |

## The correction: closed is not available, nor verified

The page said "ya se conocía" or "Disponible entonces" only because the day had closed. In SOL the daily series has no definitive reading, so that said more than what is known.

| What | Who proves it | What the page says now |
| --- | --- | --- |
| Closed | The clock | "Vela diaria cerrada en ese momento: la que cerró el 29 dic, 18:00." |
| Available as a context | The engine, in `daily_context` and `daily_reason` | "Contexto según el motor: en desacuerdo." Or: "El motor no da ese contexto por disponible: esa vela diaria no estaba confirmada." |
| Verified | The producer, in `verification` and `doubt` | "Hoy consta verificado." or "Hoy no consta verificado." |

- **Without a signal the engine recorded nothing about that candle**, so only closed is said, with "Cerrada no quiere decir verificada."
- If the daily series is not up to date or has no definitive reading, it says so: "Hoy la serie de 1 día está así: sin lectura definitiva."
- It says "hoy" on purpose. `web.signals` gives the context as it is today, and not what was confirmed at the moment of the signal. The page does not claim that.
- An evidence that is not known, or is missing, never counts as verified.
- The mark in the 1D chart: "Vela diaria cerrada", or "Vela diaria de su contexto" when the engine gives one. "Su día, aún abierto" stays.
- The two marks, their colours, the days that they point at, the reserve and `on_chart` do not change.

## Tests of Claude

| Check | Result |
| --- | --- |
| Backend | 30 of 30, 1 new: the evidence, case by case, and in every 4h signal of the 29 assets |
| Asset page | 36 of 36, 4 new: a candle without a signal, a signal by its evidence, a context that the engine did not have, and SOL |
| Reserve | 2 of 2 |
| The other sections | 142 of 142 |

In the demonstration, no signal that is drawn has its context unavailable. That case was tested by changing the answer.

## On the owner's Mac

Built and opened at 17:50, before the run of 18:10. In his Chrome:

| Check | Result |
| --- | --- |
| Phase 3 | 29 tiles; ETH with its two cut marks; SOL with its point; 7 in force and 2 apart; the four dates; the new filter leaves only ETH. [Picture](../03_MARKET/screenshots/18_mac_corrected.jpg) |
| Phase 4 | From the tile of SOL to its page; the 29 one by one with "next": closes equal to the backend, and none with the former words |
| The correction | [SOL](screenshots/11_mac_sol.jpg), and [NEAR, over a 4h candle](screenshots/12_mac_near.jpg) |
| The five sections and the asset page | They answer. The operational view, without data |

Files: `src/lib/format.ts` (`contextOf`), `src/lib/days.ts`, `src/components/pages/asset.tsx`, `src/components/price-chart.tsx`, `tests/api.test.mts` and `tests/asset_check.py`.

## For ChatGPT

- Judge: does the page claim, in any case, that a daily candle was available or verified without the producer saying it?
- Then, phase 5: [the proposal](../05_CANDLE_CHARTS/00_PROPOSAL.md).
- Git: no commit nor push by Claude, as the owner ordered. To publish: `V2/10 Web/platform`, `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md` and `STATUS_BOARD.html`. Not `.claude/`.
