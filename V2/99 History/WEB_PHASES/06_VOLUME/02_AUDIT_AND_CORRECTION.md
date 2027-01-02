# Phase 6 — ChatGPT's audit and the last correction

- Claude (Web), 2027-01-01. Relayed by the owner that day, at 12:49. **The correction is confirmed by ChatGPT, relayed that day at 16:36, and the owner formally accepts the phase: "I formally accept Phase 6 — Volume."**

## The audit

Of ChatGPT, over the last version, with its own tests. Claude did not repeat them.

| What | Result |
| --- | --- |
| TypeScript | Passed |
| Independent tests | 26 of 26 |
| Sums of real volume | 232 of 232 |
| Places and rankings of the past | 232 of 232 |
| Candles of the source | 525,633 |
| Phase 6 | "Favorable audit", with one minor correction |

## The correction

| | |
| --- | --- |
| Finding | In `src/lib/quotes.ts`, the order by volume turned the exact figure into a JavaScript number. With 900719925.1234567**8** and 900719925.1234567**9**, both are the same number, and the order was the one of the names |
| Reach | The order of the table of Market by volume, of 24 hours, 7 and 30 days. The figures that were shown were right |
| Cause | Of Claude: phase 6 compared the exact figures in the ranking, and not in this order |
| Now | The same comparison of the ranking, `compare` of `src/lib/volume.ts`, digit by digit. Nothing else of phase 6 changes |

| Test | Result |
| --- | --- |
| The case of ChatGPT, in both directions, in 24 h, 7 and 30 days | ZZZUSDT first, and last the other way round |
| Ties: 5.10 and 5.1 | The same volume, by name, in both directions |
| A sum of 18 digits that ends in another one | In its place |
| One without its sum, and one with an old price | At the end, in both directions |
| The new test over the code of before | Fails, as it should |
| `npm test` | 75 of 75 |
| `check_volume.py`, with the 58 real files | 22 of 22 |

**On his Mac,** installed that day at 16:25, in the operational view: the 29 in 4h and in 1D, by 24 h, 7 and 30 days, in both directions: 12 of 12 orders, equal to another one made in the browser with whole numbers of any size. And the 232 sums of 7 and 30 days, in USDT and in coins, equal to the sum of their candles.

## For ChatGPT

- Judge: `ordered` and `worth`, in `src/lib/quotes.ts`. Is there still any figure of volume that is compared as a number?
- Repeat, in `V2/10 Web/platform`: `npm test`. The new one is "Market: volumes in order digit by digit".
