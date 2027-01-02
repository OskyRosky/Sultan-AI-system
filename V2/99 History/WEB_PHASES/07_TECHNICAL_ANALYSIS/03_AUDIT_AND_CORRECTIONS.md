# Phase 7 — ChatGPT's audit and the two corrections

- Claude (Web), 2027-01-01. Relayed by the owner that day, at 16:36: TypeScript passed, and six selected tests of its own. Two corrections asked for. **Made, and favorable for ChatGPT, relayed on 2027-01-02 at 06:58. The phase is not formally accepted.**
- **The function of Build does not change: `indicators.sql` is the one that Build and ChatGPT approved, `9c31e4ce…`,** and nothing of its installer has to be judged again.
- His decision, in the same message: "Keep RSI 14 visible by default, with discreet 30 and 70 reference lines. Preserve candle and volume chart height. MACD remains available on demand." It was already so, and it stays.

## 1. An open page did not know of the installation

| | |
| --- | --- |
| Finding | Confirmed. The open chart only looked again when something of the prices changed. With the same prices, it did not notice that the function had been installed, taken away or changed |
| Now | The answer of the price, that each open page asks for every minute and on coming back to it, says whether the measures are installed and verified, and with which fingerprint of the SQL |
| If it stops being so | **The values go with that same answer,** from the chart, the box, the reading and Market. Nothing is waited for: neither a download nor the candles. It is so even if the candles cannot be brought |
| If it begins, or is another SQL | The candles and the measures are brought again from the beginning |

## 2. A correction of long ago was not seen. It is P7-1 of Build

| | |
| --- | --- |
| Finding | Confirmed, and measured with the code of Build: of 246 old corrections of a close tried in six series, **44 leave the last 200 rows exactly the same,** to the last bit. Build found it by itself that day, [P7-1](../../2027-01-01_INDICATORS_SESSION_01.md): correcting the highest, 179 of 180 were not noticed |
| Cause | Of Claude: it compared one candle, the first one of the 200 that are asked for again. It was taken for granted that a correction reaches the end |
| Now | `rewritten()` does not exist any more. Two parts are put together only if they are of the same calculation, and it is known by their values |

**The revision** comes from what the approved function gives, and from nothing else: `src/server/digest.ts`.

| Part | What it is |
| --- | --- |
| Of a candle | The fingerprint of its nine values, to the last bit |
| Of a page | Besides, how many rows with measures the series has before it, and the sum of their fingerprints |
| Of a series | The sum of them all. If one value of **any date** changes, appears or goes, it is another one |

| When | What is checked |
| --- | --- |
| Each minute, for each open chart | The server reads the measures of the whole series again, in one transaction, and the page compares the sum with what it holds |
| On bringing the last candles | What there is before them is exactly what is held. If it is, they are joined. If not, everything that was held is brought again |
| On bringing an earlier page | The same, on the other side |
| Meanwhile | What is in sight stays whole, as it was, until the new one is whole. Never one part of each |
| Market, that only shows the last candle | The values of that candle, each minute |

It does not matter when nor why Build calculated, nor whether there was a download. A new candle only adds: the history is not brought again. Calculated again with the same values, nothing is asked for.

**What it costs,** with the asset page, Precios and Market open at once, on the disposable server: 54 short questions of measures and 0.7 s of the database a minute. With nothing open, nothing.

## With Build

| | |
| --- | --- |
| What Build proposed for P7-1 | To ask again, after each download that leaves something new, for everything that is held. Without changing its function |
| What is done | The same, without changing its function, and besides: it is seen without a download too, or with one that did not end well, and only what changed is brought again |
| What is asked of Build | Nothing to change. **To say whether it agrees:** the page reads its function some 25 times a minute for an asset page that is open, with the permission that it already has |

**A mistake of Claude (Web), that Build noticed.** Its first solution added three columns to the function. While it was tested, ChatGPT approved the function as it was, at 18:20. Claude put its SQL in the repository at 18:41 without having seen it, noticed it then, and put the approved one back in less than a minute. Nothing was installed. That version is not in the repository.

## Tests

`check_installed.py`, new: three pages that were already open, asset, Precios and Market, each one in its window. **Nobody touches them:** neither a click, nor the focus, nor a download. 21 of 21.

| Test | Result |
| --- | --- |
| Installed; taken away; back; SQL changed by one letter; verified again; from one verified SQL to another | The three pages, by themselves, in 67 s the slowest: it is the minute of the page |
| Taken away while the candles cannot be brought | The values go, and the closed price stays |
| In all that time | Neither a close, nor a download, nor a count of the prices changed |
| A close of 3,744 candles ago, with the last 200 the same ones to the last bit, and the price, its download and its counts too | Seen in 54 s. 30 of 30 candles of that date with the new measures, and 30 of 30 with the former ones before. What was in sight did not move |
| The highest of a candle of 700 ago, the case of Build | Seen by the two pages with charts |
| Calculated again with the same values | No page asked for its candles |
| Corrected, and Build has not calculated yet | The former measures go. They come back when it does |
| Market, with an asset calculated again without a download | Its new RSI |
| `npm test` | 76 of 76 |
| `check_technical.py` and the phases 1 to 6, M-4 and R-1 | 28 of 28, and [all the others](01_IMPLEMENTATION_AND_EVIDENCE.md), again with this version |
| The SQL | Not touched. The tests of Build and of Web over it, as they were: 14 of 14 |

## On his Mac

Installed that day at 19:12, outside the windows of Build, with the function not installed. Chrome of his Mac, view Operacional.

| What | Result |
| --- | --- |
| The 58 series, asked for and as the price says each minute | "off" in the 58. No figure |
| The last confirmed close, in the candles and in the price | 58 of 58, the same |
| Asset page of BTC, Market and Precios | "No disponible". Prices and volume as before, with the candle that closed at 18:00 |
| The whole history of ETH in 4h | 20,533 candles in 3.5 s |
| The demonstration | Means, RSI and its lines, labelled |
| The two corrections, with real measures | **Not there yet:** they need the function installed. Once it is, they are looked at again with his data |

## Found on the way, and not changed

**Corrected on 2027-01-02, asked for by ChatGPT: [04_HISTORICAL_PRICES.md](04_HISTORICAL_PRICES.md).** What follows is how it was.

**The prices have the same limit as long as the function is not installed.** If Binance corrects a candle of more than 200 candles ago, an open page keeps its former price until it is loaded again. On opening a page, it is always right. Build looked at 24 runs of the job, and there was no such correction. Once the measures are installed, a correction that changes them brings the prices again too.

## For ChatGPT

- Judge: `src/server/digest.ts`; `linked`, `agree` and `measuresOf`, in `src/lib/technical.ts`; `src/components/use-history.ts`; `look` and `measures`, in `src/server/operational/prices.ts`. Is there any change of a measure that leaves the sum as it was? Can two parts of different calculations be together in sight, even for an instant?
- Repeat, in `V2/10 Web/platform`: `npm test`; `python3 -B scripts/check_installed.py --files DIR`, a quarter of an hour, because it waits in real time.

## Output

```text
ok   three pages open, and the function not verified: 'No disponible' in the three
ok   1. its page is written: the measures come to the three open pages by themselves, in {'market': 12.9, 'precios': 58.4, 'asset': 58.8} s
ok   1. its page is taken away: no value stays in any of the three, in {'market': 14.0, 'asset': 58.4, 'precios': 58.9} s
ok   1. and it is back, in {'market': 32.4, 'asset': 60.0, 'precios': 60.6} s
ok   1. the SQL of the repository is another one, and its page says the former one: no value stays, in {'market': 31.7, 'asset': 59.4, 'precios': 59.4} s
ok   1. verified again with its new fingerprint, in {'market': 53.4, 'asset': 60.3, 'precios': 60.8} s
ok   1. from one verified SQL to another one: the two pages with charts bring their candles again from the beginning
ok   1. it ends while the candles cannot be brought: the values that were held go with the answer of the price, in {'precios': 52.4, 'asset': 52.6, 'market': 59.9} s, and the closed price stays
ok   1. and both come back by themselves, in {'market': 10.0, 'asset': 52.8, 'precios': 52.8} s
ok   1. in all that time nothing of the prices changed: neither a close, nor a download, nor a count
ok   2. a close of 3,744 candles ago is corrected, and Build writes 795 rows. The last 200 are the same ones, to the last bit, and the price, its download and its counts too: only the revision is another one
ok   2. the open page sees it in 54 s, brings its history again, and the candles of that date say the new measures: 30 of 30. Before, 30 of 30 with the former ones; 30 of them are other ones now
ok   2. and what was in sight does not move
ok   2. the asset page brought its own again too, and Market says the same as before
ok   2. calculated again with the same values: no open page asks for its candles again, in 66 s (0)
ok   what it costs: with the three pages open, 54 short questions of measures in a minute, and 0.7 s of the database in all
ok   2. the highest of a candle of 700 ago is corrected: the two pages with charts see it in 40 s and ask again
ok   2. corrected, and not calculated yet: the former measures go from the open page, in 57 s, without a download
ok   2. and they are back when Build calculates, in 67 s: 30 of 30
ok   2. Market, open: the RSI of an asset that Build calculated again, in 12 s
ok   no page had an error, and the log has neither the key nor the text of an error
all good
```
