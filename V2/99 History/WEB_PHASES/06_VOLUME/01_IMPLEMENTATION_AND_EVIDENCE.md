# Phase 6 — Volume: implementation and evidence

- Claude (Web), 2027-01-01. Authorized by the owner that day, at 09:13, with the seven capabilities of [the proposal](00_PROPOSAL.md). His decisions: "Default volume unit: base currency (coins). USDT available through the volume selector. Display the 1.50x volume threshold as a descriptive comparison, never as a trading signal."
- **What follows is what Claude tested on its own work. It is not an audit.** ChatGPT's audit, favorable, and its correction, confirmed: [02_AUDIT_AND_CORRECTION.md](02_AUDIT_AND_CORRECTION.md). **Formally accepted by the owner on 2027-01-01, at 16:36: "I formally accept Phase 6 — Volume."**

## What the owner sees, in the operational view

| # | Capability | Where | What |
| --- | --- | --- | --- |
| 1 | Coins or USDT | Precios, asset page | A selector over the chart. Coins on opening. It is the same one for all the charts, and stays on going to another asset. On loading the page again, coins |
| 2 | Candles that reach 1.50 times their mean | The same | A point over their bar, in coins and in "Veces su media". Beside the name of the volume: "Llega a 1.50 veces su media: 18 de 155 velas. **No es una señal**" |
| 3 | Times its mean | The same | The third view, with a dashed line at 1.50. Over the chart, those of the candle that is pointed at |
| 4 | Place in its own year | Asset page | "Más alto que el 42% de las 2,190 velas de su año anterior", for the last candle and for the one that is chosen |
| 5 | The ten with most volume | Precios, asset page | Of the period in sight and in the unit that is chosen. One click points at the candle, and the period does not move |
| 6 | 7 and 30 days | Market, table | Two columns more, in USDT, exact, that order. In coins, on pointing |
| 7 | Trades | Precios, asset page | In the line over the chart and in the box of the pointer |

[BTC](screenshots/1_mac_btc.jpg), [Precios, times its mean and the ten](screenshots/2_mac_precios_times.jpg), [Market](screenshots/3_mac_market.jpg), [XMR, Perpetuo](screenshots/4_mac_xmr.jpg): his Mac, 2027-01-01, from 11:46 to 11:55. [Phone](screenshots/5_phone_demo.jpg): a disposable server, with the invented data of the demonstration.

## Definitions

| Matter | Rule |
| --- | --- |
| Mean | The one of Build, `volume_mean`: the 20 candles **before**, in coins. The page calculates none. If Build has none, "Build no tiene media para esta vela", and there is neither mark nor times |
| Times its mean | Coins of the candle between that mean. It is compared with every digit, and shown with two. In USDT there is neither line nor mark: that mean is in coins |
| 1.50 | Read each time from `V2_D2_RULE_1_0.md`, and only if its fingerprint is the one that was approved. If not: "Sin marcas: no se pudo leer el 1.50 de la regla" |
| Its year | The 365 days that end when this candle opens: 2,190 candles of 4h or 365 of 1D, of the same asset and market. **Never this one, nor a later one** |
| "Más alto que el X %" | The candles of that year with **strictly less** volume, over all of the ones there are. It is always rounded down: 99.9 % is "99 %" |
| Ties | They do not count as lower. They are said apart: "Igual que 3" |
| Not enough history | If the series begins less than 365 days before: "Sin un año de historia antes de ella: no se compara". If more than 5 % of the candles of that year are missing or are not confirmed: how many there are, and "No se compara" |
| The ten | Only confirmed ones and in sight. With a tie, the earlier one first. In "Veces su media", only those that have a mean |
| Sums of 7 and 30 days | They end in the **last confirmed close**, and it is said at the head of the columns: "Volumen en USDT, hasta ese cierre". Every candle has to be there: if not, "Falta 1 vela", without a figure, and it goes to the end of the order |
| Candle in progress | It shows its own volume, apart and in blue. It is neither marked, ranked, compared nor added up. The same with one that is read once or in dispute |

Files: `src/lib/volume.ts`, `src/components/volume-tools.tsx`, `src/components/price-chart.tsx`, `src/components/chart-parts.tsx`, `src/lib/quotes.ts`, `src/components/real/`, `src/server/methodology.ts`, `src/app/api/v1/methodology/volume`.

Nothing new is asked of Build, of the database nor of Binance. For its year, the asset page brings 2,190 candles of 4h: three pages of the ones that the chart already asked for.

## The eight criteria

With the 58 real files, 525,517 candles, on a disposable PostgreSQL. **The means are worked out by the code of Build, as it is,** and each one again by another calculation. `check_volume.py`, new: 22 of 22.

| # | Criterion | Evidence | State |
| --- | --- | --- | --- |
| 1 | Coins, USDT, mean and times equal the source in the 58 series | The 525,517 candles, one by one, with their trades. None different | Passed |
| 2 | The marked ones are exactly those that reach the minimum | The 29 asset pages in 4h and 1D: 1,333 marked in sight, the same ones. Precios with the whole history too. None of the 525,517 is so near 1.50 that the decimals could decide. Document changed by one letter, and taken away: no mark | Passed |
| 3 | The place equals another calculation, and does not change with later candles | The 29, in 4h and 1D, in coins and USDT, and five candles from 2017 to 2024. In `npm test`: with later candles added, whatever their volume, the same place | Passed |
| 4 | The ten and the sums equal another calculation. One missing: no sum | The ten in the three units. 7 and 30 days of the 29, in 4h and 1D, digit by digit and in order. One candle taken away: "Falta 1 vela", and last | Passed |
| 5 | The candle in progress enters nothing | With 999,999,999,999 coins of invented volume in the false Binance: it is seen in its place, and nowhere else. The same with one that is read once | Passed |
| 6 | Unit in sight, and no word of advice nor signals | Words looked for in Market, Precios and the asset page, in the three units. Only "No es una señal" | Passed |
| 7 | Mouse, keyboard, finger, phone, dark and light, whole history | 360, 768, 1024, 1512 and 2560, both colours, with the list open. Another unit with the whole history of SHIB: 0.2 s. Pointing does not move the chart. **Not with a real phone** | Passed |
| 8 | Phases 1 to 5, M-4 and R-1 still pass | Next table | Passed |

| Regression | Result |
| --- | --- |
| Backend, `npm test` | 66 of 66: six are new with this phase, and one with [M-4](../M4_PRICE_OF_NOW/04_KEPT_PRICE.md) |
| Phases 1 to 3; phase 4; reserve | 142 of 142; 36 of 36; 2 of 2 |
| Phase 5, chart | 43 of 43 |
| M-4, `check_live.py` | 34 of 34, two of them new |
| R-1, `check_real.py`, with the 58 real files | 37 of 37 |
| PostgreSQL = backend = page, `check_prices.py`, invented and real files | 16 of 16, and 16 of 16 |

## On his Mac

Installed on 2027-01-01, last version at 11:52, outside the windows of Build. Chrome of his Mac, view Operacional, his PostgreSQL. The figures were worked out again in the browser from the candles, with whole numbers and not with the code of the page.

| What | Result |
| --- | --- |
| The mean of Build, against the 20 candles before | 114,835 candles of the 58 series, equal |
| Market, 7 and 30 days as shown, and their order | 29 rows in 4h and 29 in 1D, no difference |
| The 29 asset pages, in 4h and 1D: times its mean, trades, place in its year in coins and in USDT, the ten in the three units | 58 of 58, no difference |
| Marked candles in sight | 1,332, the same ones |
| Binance = page: the last three confirmed candles of the 28 of Spot, in 4h and 1D, with volumes and trades | 168 of 168. SHA-256 `9e53306b…a733b796` on both sides |
| Time until an asset page is whole, with its year | 1.3 s, the one in the middle; 2.0 s, the slowest |

XMR, that is Perpetuo, was not asked to Binance this time: its figures were compared with the candles of his PostgreSQL. No price, mean or sum is read from PostgreSQL by Claude directly.

## Found and corrected on the way

| What | Now |
| --- | --- |
| On pointing at some candles of PEPE and SHIB, a long figure took one more line and the chart went down 22 pixels | The line over the chart keeps its height. A check goes over the candles of four assets |
| Four checks of the former phases read the line over the chart without its new figure, the trades, and the head of a column with its former name | The four were brought up to date, and look at the trades too. One of the chart pointed at another height because the page had moved: it looks again at where the chart is |
| On his Mac, while a page opened: for an instant it said that the 1.50 could not be read, when it was on its way; the chart went down one line while its year came; and the last candle said "Pulsa la vela" | Nothing is said to have failed until it has; the year is told beside the volume; and it says "Trayendo su año anterior…". A check looks at each instant of the opening |
| With three months in sight, the points could hardly be seen | Small and pale only from 1,500 candles on |
| The legend of the marks took a line of the chart | It is beside the name of the volume, next to what it explains |

## Limits

- In "Todo", in 4h, there are more than 20,000 candles: the points are small and pale. To see one by one, a shorter period.
- The place in its year needs that year: on opening the asset page the chart comes first, and the sentence, when its candles arrive.
- The demonstration has the same tools in Precios. Its asset page and its Market stay as they were accepted.
- What a big volume means is not said anywhere. It describes the past.
- Not tested: Safari, a real phone and a screen reader.

## For ChatGPT

- Judge: `src/lib/volume.ts`. Can a later candle, one that is not confirmed or one that is missing enter a place, a mark, the ten or a sum? Is any tie or any lack of history not said?
- Repeat, in `V2/10 Web/platform`: `npm test`; `python3 -B scripts/check_volume.py --files DIR`, about seven minutes, with the public candles of Binance as `BTCUSDT_4h.csv`. Neither reaches Binance nor his database.
- In Chrome, in Operacional: a candle of the ten against Binance, and its times against the 20 candles before.
- Git: no commit nor push by Claude. **The commit `49ab491`, of 11:43, has the first version.** What was corrected after seeing it on his Mac is not in it: `src/components/volume-tools.tsx`, `src/components/price-chart.tsx` and `scripts/check_volume.py`. Everything on this page is of the last one. To publish: `V2/10 Web/platform`, `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/` nor `_local/`.

## Output

```text
ok   the code of Build works out the means of the 58 series, as it is: 525,517 rows in 23 s
ok   1. coins, USDT, trades and the mean of Build, of the 58 series, whole: 525,517 candles. The mean, worked out again one by one from the 20 before
ok   2. the number is read from the document of the rule: 1.5. None of the 525,517 is at a hair of it (0)
ok   2, 3 and 4. 29 asset pages, 4h and 1D: times its mean, 1,333 marked candles in sight, the place in its year, in coins and in USDT, the ten biggest in the three units, and the trades
ok   2 and 4. Precios, with the whole history too: marks and ten biggest
ok   7. SHIB 1D whole: another unit in 0.2 s
ok   4. one click in the list points at that candle, with its figures, and what is in sight does not move
ok   7. and with the keyboard, the next one
ok   3. five older candles, each one against the year before it. With less than a year, it is said, and no place is given
ok   5. the candle in progress has its volume, and it is neither marked, in the list, compared nor added up
ok   4. Market: 7 and 30 days of the 29, in 4h and 1D, in USDT and in coins, digit by digit, and its order
ok   6. the unit is always in sight; and neither a word of signals nor of advice. The mark says that it is not a signal
ok   7. pointing at one candle or another does not move the chart
ok   7. while it opens, nothing is said to have failed, and the chart does not move when the year comes
ok   7. five widths, dark and light, with the list open: nothing is wider than the screen, and the chart keeps its place
ok   7. with a finger, on a phone: the unit, the list and a candle
ok   3 and 5. a new candle is marked and placed against its year; one that was read once is not compared, nor in the list, although its volume is the biggest
ok   without the mean of Build: it is said, nothing is marked nor listed as times, and no other mean is worked out
ok   4. with one candle missing there is no sum of 30 days, it is said, and it goes to the end; the one of 7 days, that is whole, stays
ok   2. the document of the rule, changed by one letter: no number, and nothing is marked
ok   2. the document of the rule, taken away: no number, and nothing is marked
ok   no page had an error
all good
```
