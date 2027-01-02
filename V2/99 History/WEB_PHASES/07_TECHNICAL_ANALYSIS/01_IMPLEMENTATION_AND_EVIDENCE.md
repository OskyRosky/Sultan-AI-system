# Phase 7 — Technical analysis: implementation and evidence

- Claude (Web), 2027-01-01. Authorized by the owner that day, at 12:49, according to [the proposal](00_PROPOSAL.md), with his decisions.
- **In the operational view it says "No disponible".** Its function is prepared and tested, and not installed: it needs the audit of Build and other words of the owner. [Handoff for Build](02_HANDOFF_FOR_BUILD.md).
- **ChatGPT's audit, of that day at 16:36, asked for two corrections: that an open page knows of the installation by itself, and that no measures of two calculations are ever together. Made, and favorable: [03_AUDIT_AND_CORRECTIONS.md](03_AUDIT_AND_CORRECTIONS.md).** This page is of that version. A last one, of 2027-01-02, of the prices of long ago in an open page, made and not reviewed yet: [04_HISTORICAL_PRICES.md](04_HISTORICAL_PRICES.md).
- **What follows is what Claude tested on its own work. It is not an audit, and the phase is not formally accepted.**

## What is seen

| # | Capability | Where |
| --- | --- | --- |
| 1 | SMA 20 and 50 over the price. EMA 20 and 50 in their place, from the selector | Precios, asset page |
| 2 | RSI 14 under the volume, with thin lines at 30 and 70, without a name | The same |
| 3 | MACD and its mean of 9, in the place of the RSI, on demand | The same |
| 4 | ATR 14 in the box of the pointer, in USDT and as a share of the close | The same |
| 5 | "Lectura técnica": the nine of the last confirmed candle, in 4h and 1D, in words | Asset page |
| 6 | "Técnica", third view of Market: RSI, distance to SMA 20 and 50, ATR and highest of 52 weeks, with their order | General |
| 7 | "Qué mide cada una": what it is, formula, from which candle and limits | From each name |

| View | What there is now |
| --- | --- |
| Operational | "No disponible", in the chart, in the reading, in the menu and in Market. Prices and volume, as before |
| Demonstration | The seven, with its invented candles, labelled. **Calculated by the code of Build over those candles,** and not by the page |
| A disposable PostgreSQL with the 58 real files | The seven, as they will be seen once it is installed |

Pictures. Disposable server, with real candles: [asset page](screenshots/1_disposable_asset.jpg), [Precios](screenshots/2_disposable_precios.jpg), [Market](screenshots/3_disposable_market.jpg). His Mac, that day: [operational](screenshots/4_mac_operational.jpg) and [demonstration](screenshots/5_mac_demo.jpg).

**The RSI is open on opening, and MACD takes its place. One click takes it away.** Confirmed by the owner that day at 16:36: "Keep RSI 14 visible by default, with discreet 30 and 70 reference lines. Preserve candle and volume chart height. MACD remains available on demand." The chart is 120 pixels taller, so that the candles and the volume keep their size.

## Where each figure comes from

| Matter | Rule |
| --- | --- |
| Source | Only `market.indicators_final`, through `web.price_indicators`. The page calculates none. It works out how far the close is from one of them |
| Whether it is asked for | Only if `MARKET_DATA/INDICATORS_INSTALLED.md` says "installed and verified" and has the fingerprint of the SQL of the repository. Without it, nothing is asked. It is looked at each time, and an open page knows it in a minute at most, by itself: if it stops being so, its values go |
| Candles and measures | In one transaction, so that they are of the same moment. If the measures fail or take more than 2 seconds, the prices stay |
| Candle in progress, read once or in dispute | None |
| Not enough history | "Faltan 65 velas" |
| Gap | The line is cut, with the candles |
| A value that cannot be, like an RSI of 101 | None is shown, and the prices stay |
| Build changes a formula | Nothing is shown until both, the function and the explanations, are reviewed. If `indicators.py` changes by one letter, the explanation says so |
| Build calculates again, whatever the date | Each candle has the fingerprint of its values, and each series the sum of them. What is held and what is brought are put together only if they are of the same calculation: [03_AUDIT_AND_CORRECTIONS.md](03_AUDIT_AND_CORRECTIONS.md) |
| After a download | Build saves the candles first and their measures after. Meanwhile, "No disponible", and not those of the candle before. They come by themselves in a minute at most |

## The formulas, as they are in `indicators.py`

| Measure | What Build does | From candle |
| --- | --- | --- |
| SMA 20, 50 | Mean of the last 20 or 50 closes, its own included | 20, 50 |
| EMA 20, 50 | Begins in the first close. Weight of the new one: 2 ÷ 21 or 2 ÷ 51 | 1 |
| RSI 14 | Mean gain and mean loss with a weight of 1 ÷ 14, from the first change. **Not with a simple mean of the first 14, as in other programs** | 15 |
| MACD | EMA of 12 less EMA of 26. Its line of 9 is another EMA over it | 27, 35 |
| ATR 14 | **Simple mean** of the true range of 14 candles, its own included. Many programs use the one of Wilder | 14 |
| 52 weeks | Close ÷ highest high of the last **2,190 candles of 4h, or 365 of 1D, that there are,** its own included. With gaps, they go further back than a year | 2,190, 365 |

**ATR and rule 1.0.** The one that is shown is of the candle itself and describes it. The rule judges a candle with the ATR that there was **at the close of the one before**. It is said beside the reading and in Market: "La regla 1.0 no usa SMA, EMA, RSI, MACD ni el máximo de 52 semanas. Usa su propio ATR: el que había al cerrar la vela anterior."

## The eight criteria

`test_indicators.py`, the SQL, that has not changed: 14 of 14, [raw output](SQL_TEST_RUN.txt). `check_technical.py`, the page: 28 of 28. `check_installed.py`, pages that were already open: 21 of 21. All on a disposable PostgreSQL, with the 58 real files and the code of Build as it is.

| # | Criterion | Evidence | State |
| --- | --- | --- | --- |
| 1 | The nine equal the source and another calculation | 525,517 candles and 4,646,626 values: PostgreSQL to the last bit, and another calculation from the files. Again as the page receives them. The reading of the 29 assets, and those of Market, as they are written | Passed, disposable |
| 2 | A later candle changes none of the former ones | Series cut at five moments and calculated by Build: 400,329 values, the same. With a new candle in an open page, the same | Passed, disposable |
| 3 | Not enough history, and gaps | Empty before its candle in the 58 series. With 300 candles of 1D: "Faltan 65 velas". Never a zero. The line cut over a gap: seen in the demonstration, in the three candles that BTC lacks in 4h | Passed, disposable and demonstration |
| 4 | The candle in progress has none | In the line over the chart, the box and the reading. The same with one that is read once | Passed, disposable |
| 5 | Neither pivots nor anything of signals, and its user can do nothing else | What it reads and what it gives, looked at. One function more, and no permission more in `market`. Taken away: everything as before | Passed, disposable |
| 6 | No word of advice, and the sentence of the rule | Words looked for in the chart, the menu, the reading, the explanation and Market | Passed |
| 7 | Mouse, keyboard, finger, phone, dark and light, whole history | 360 to 2560 pixels, both colours. Candles and volume, of the same size as before, and the candles more than half. Whole history of BTC in 4h: with them 8.1 s, another pane 0.9 s, without 6.5 s. **Not with a real phone** | Passed |
| 8 | Phases 1 to 6, M-4 and R-1 still pass | Next table | Passed |

**None is certified in his database: the function is not there.** Once Build installs it, 1, 2, 4 and 5 are looked at again with his own data.

| Regression | Result |
| --- | --- |
| Backend, `npm test` | 76 of 76: ten are new, one of phase 6 and nine of this one |
| Phases 1 to 3; phase 4; reserve | 142 of 142; 36 of 36; 2 of 2 |
| Phase 5, chart | 43 of 43 |
| Phase 6, `check_volume.py` | 22 of 22 |
| M-4, `check_live.py` | 34 of 34 |
| R-1, `check_real.py` | 37 of 37 |
| PostgreSQL = backend = page, `check_prices.py`, invented and real files | 16 of 16, and 16 of 16 |

## On his Mac

Installed on 2027-01-01, last version at 19:12, outside the windows of Build. Chrome of his Mac. Nothing was changed in his PostgreSQL.

| What | Result |
| --- | --- |
| The 58 series, in the operational view | "No disponible" in the 58. Neither a figure nor an invented one |
| Asset page of BTC and Market, "Técnica" | "No disponible", and why: "Falta instalar y verificar la función que permite leerlas" |
| Prices and volume | As before, with the candle that was confirmed at 14:11. No lower pane and the chart of the same height |
| `indicators.py` and rule 1.0 in his Mac | The ones that the explanations describe |
| Demonstration | SMA 20 and 50, RSI and its lines, labelled "DATOS SINTÉTICOS" |
| That the function is not asked for in his database | By the code and by its test on the disposable one. Not measured in his PostgreSQL |

## Found and corrected on the way

| What | Now |
| --- | --- |
| The first version of the function took 0.5 s for each call: PostgreSQL looked at the 58 series to give one | It looks at one: 0.02 s with 1,000 candles. `web.price_candles` has the same, and it is told to Build |
| Market could keep the measures of the candle before, or none, until the next download, if it asked between the candles and the measures of Build | It asks again each minute for what is lacking |
| If Build calculated a series again, an open page with the whole history would have kept the former measures in the old part | The first answer was not enough, as ChatGPT found. Now, with the revision, it is |
| With the keyboard, choosing one lost the place in the menu | It keeps it |

## Limits

- Rule 1.0 and its figures do not change, and none of these measures says what will happen.
- In the asset page of the demonstration there is the reading and not the lines: its chart is the one of the signals, as it was accepted.
- Not tested: Safari, a real phone and a screen reader.

## For ChatGPT

- Judge: `database/indicators.sql`, `src/server/operational/measured.ts`, `src/server/prices.ts` (`technical`) and `src/lib/technical-words.ts` against `indicators.py`. Can a measure be seen of a candle that is not confirmed, of other formulas, or before the function is verified?
- Repeat, in `V2/10 Web`: `python3 -B database/test_indicators.py --files DIR`, half a minute; and in `platform`, `npm test`, `python3 -B scripts/check_technical.py --files DIR`, about ten minutes, and `python3 -B scripts/check_installed.py --files DIR`, a quarter of an hour, with the public candles of Binance as `BTCUSDT_4h.csv`. None reaches Binance nor his database.
- Git: no commit nor push by Claude. The owner's commit `2b1d2d3`, of that day at 19:01, has all the code of this version, and the SQL as it was approved. **These documents came after it.** To publish: `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `V2/STATUS_BOARD.html`. Not `.claude/` nor `_local/`.

## Output

```text
ok   the code of Build calculates the 58 series, as it is: 525,517 candles
ok   without the page of its installation, or with one that does not say it, or of another SQL: off, without a value
ok   operational, not installed: 'No disponible' over both charts, in the reading and in the menu. No pane, and the prices and the volume as they were
ok   and in Market, the technical view says it too, without a figure
ok   5. the function is there, and has not been asked for even once
ok   with the page of its installation, they are there without opening the web again
ok   1. the nine measures of the 58 series, whole, as the page receives them: 525,517 candles and 4,646,626 values, equal to another calculation. The slowest page of 1,000, 1.09 s
ok   1. 29 asset pages, in 4h and 1D: the nine of the reading, in words, and those over the chart
ok   7. it opens with the simple means and the RSI. The candles and the volume keep their size, 278 99 0 and 278 99 90 pixels, and the candles are more than half of the three
ok   2. under the pointer, 16 and 16 candles: the line, the pane and the box say the ones of that candle, with SMA and RSI, and with EMA and MACD, chosen with the keyboard
ok   4. the candle in progress has none of them: neither a figure nor an invented one
ok   they can be taken away and put back, and each one is explained with its source, as it is
ok   6. Market: the 29 in 4h and 1D, five measures, and each order in both directions, against another calculation
ok   6. neither a word of advice, of a signal nor of the demonstration. The sentence about rule 1.0 is beside them
ok   7. the whole history of BTC in 4h, 20,000 candles: with them 8.1 s, another pane 0.9 s, without 6.5 s
ok   7. five widths, dark and light: nothing is wider than the screen, the menu neither, and the chart keeps its place
ok   7. with a finger, on a phone
ok   the candles are saved and the measures not yet: 'No disponible' in the page and in Market, and not those of the candle before
ok   and when Build has saved them, they come by themselves to the two open pages, in a minute at most
ok   4. after a download, with the page open and without touching it, the reading is of the new confirmed candle. The one that was read once has none
ok   2. and none of the former candles changed: 998, with the two new ones after them
ok   an old candle corrected, and not calculated again: 'No disponible' in the whole series of 1D, the prices stay, and 4h goes on
ok   an old candle is corrected and 700 candles get other measures: the page that held the whole history asks for it again
ok   3. with 300 candles of 1D there is no highest of 52 weeks, and it is said: 'Faltan 65 velas'. The others are there
ok   other formulas: nothing is shown with the explanations of these ones
ok   the function does not answer: it is said, the prices stay, and when it is back they come back by themselves
ok   and if its page is taken away, it is not asked any more
ok   no page had an error, and the log has neither the key nor the text of an error
all good
```
