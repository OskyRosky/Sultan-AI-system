# Phase 3 — Audit of ChatGPT and corrections

- Audit relayed by the owner on 2026-12-31, 15:19 Costa Rica. Corrections by Claude (Web) the same day. **ChatGPT confirms the three, relayed that day at 17:46: "No further code corrections are requested."** **The owner formally accepts phase 3 that day at 18:12:** design and functionality, and neither real data nor any of the 12 criteria.

## What ChatGPT says

"The design and functionality are satisfactory", and three findings to correct before closing the phase.

| Check | Who did it |
| --- | --- |
| 29 assets, 58 series, 162 of 162 changes of price | ChatGPT, independently |
| 576 combinations of filters, with the reserve invariant | ChatGPT, independently |
| TypeScript | ChatGPT, independently |
| The checks in the browser, and those of the next tables | **Only Claude** |

## Corrections

| # | Finding | Now |
| --- | --- | --- |
| 1 | ETH 4h has two signals that are not verified now, and the map showed them as the others | **In force means `state = 'issued'`, and nothing else.** One that is recorded and not verified now has another mark, cut and amber, in the map, the table, General, Señales and the chart, and it always says so in words |
| 2 | SOL 4h is verified in part, and nothing said which part | "Sin verificar: el contexto de 1 día". It comes from `doubt`, that the database gives. If the producer does not say which part, the page says exactly that |
| 3 | Tiles without data up to date had no date | "Última vela: 30 dic, 10:00". If one is not read yet, also the hour of the one that is missing |

The rule of the first one is of Build: "A signal is valid only with `state = 'issued'`", in [V2_3_SIGNALS.md](../../V2_3_SIGNALS.md). The states and what each one shows are in [V2_7_CONTRACT.md](../../V2_7_CONTRACT.md).

## Where each one is seen

| Place | Confirmed, in force | Recorded, not verified now |
| --- | --- | --- |
| Map | Triangle, green or red. With an amber point if it is verified in part | Triangle cut, amber. Legend and name for a screen reader |
| Table | Side, its two labels, and the part that is not verified | The same, with the cut mark |
| Filters | "Alcista vigente", "Bajista vigente" | "Registrada, sin verificar", a new one. It is in neither of the other two |
| Order by signal | By its date | At the end, as what has no signal in force |
| Summary of General | 7 | "Aparte, 2 registradas, no verificadas ahora" |
| List of General | "Señales vigentes" | Below and apart: "No cuentan como vigentes" |
| Señales y motores | "Señal vigente" | "Sin señal vigente. 2 registradas, no verificadas ahora", the reason, and its mark and levels in amber |

- "Sin señal en 5 días" does not have ETH: there is a record, although it cannot be verified.
- The mark that was there before is kept for the ones in force. Neither the design nor the colours of the map change.

## Tests of Claude

| Check | Result |
| --- | --- |
| Backend, after these three corrections | 26 of 26, 2 new |
| Browser, after these three corrections and before phase 4 | 141 of 141, 8 new |
| Filters against another calculation | 720 combinations, with the new filter |
| `doubt`: context, volume, candles, two at once, none, and one that is not known | Each one with its words |

Everything was repeated with phase 4 in place: [its validation](../04_ASSET_VIEW/03_VALIDATION_AND_EVIDENCE.md).

Pictures: [General](screenshots/14_general_corrected.jpg), [table](screenshots/15_table_unverified.jpg), [ETH in Señales](screenshots/16_signals_eth_unverified.jpg), [SOL in Señales](screenshots/17_signals_sol_in_part.jpg). [His Mac](screenshots/18_mac_corrected.jpg), 17:50. Those from 1 to 6 are of the version that was audited first.

Files: `src/lib/market.ts` (`valid`, `doubtful`, filters, order), `format.ts` (`unverified`, `dailyReason`), `contract.ts`; `src/server/calculate.ts`; `src/components/bits.tsx`, `market/map.tsx`, `market/table.tsx`, `pages/general.tsx`, `pages/signals.tsx`, `signal-why.tsx`, `price-chart.tsx`; and the tests.
