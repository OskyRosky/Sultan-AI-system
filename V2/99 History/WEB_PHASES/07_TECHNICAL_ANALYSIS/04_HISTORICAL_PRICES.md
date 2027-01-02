# Phase 7 — Prices, volume and trades of long ago, in an open page

- Claude (Web), 2027-01-02. Relayed by the owner that day, at 06:58: the correction of the indicators is favorable for ChatGPT, with six targeted tests, and M-7 and M-8 stay approved. One defect left. **Made, and ChatGPT has not reviewed it yet. The phase is not formally accepted.**
- **The SQL, PostgreSQL and Build do not change.** `indicators.sql` is still the approved one, `9c31e4ce…`.

## The defect

| | |
| --- | --- |
| Finding | Confirmed. In an open page, a candle of more than 200 candles ago whose prices, USDT or trades were corrected stayed as it was, if no indicator changed. On opening the page again it was right |
| Cause | Of Claude: an open page only asked again for the last 200. Since 2027-01-01 it was told here as a limit, [part "Found on the way"](03_AUDIT_AND_CORRECTIONS.md), and it was a defect |

## Now

What a page holds is compared with what there is, a thousand candles at a time, by one word that stands for them all: `src/lib/print.ts`. In it are the opening, the four prices, the two volumes, the trades, whether it is confirmed, what is missing before it and the mean of its volume. The page and the server work it out in the same way, and only the word travels.

| When | What is compared |
| --- | --- |
| A run of Build ends, well or not | Everything that is held |
| Each minute, with the page in sight | One thousand more, and around again |
| The word is not the same | **Only those thousand are brought again,** and they take their place: `patch`, in `src/lib/candles.ts`. The others, the zoom, the place and the chosen candle stay |
| They do not fit, or their measures are of another calculation | Everything is brought again, as in [03](03_AUDIT_AND_CORRECTIONS.md): never one part of each |
| The comparison fails | What there is stays, and it is done again with the next answer |

| What it costs | |
| --- | --- |
| The function that is asked | `web.price_candles`, the one of M-3, with the same arguments as always. No other |
| A minute with nothing new | One question, and no candle brought. On his Mac, 0.3 s |
| After a run of Build, with the whole history of a series in 4h | 21 questions, one after another. With the 1,000 of the beginning, one |

**Market** does not hold candles: its sums are worked out again after each run of Build, also if that run did not end well.

**How long it can take.** After a run of Build, a minute. If somebody changed the database without a run, that Build never does: a minute for each thousand that is held, 21 minutes at most with the whole history in 4h.

## Tests

`check_history.py`, new: 12 of 12. Pages that were already open, real candles of BTC and ETH, a disposable server. Nobody touches the pages.

| Test | Result |
| --- | --- |
| The close, the USDT and the trades of a candle of 6,000 ago, with the 20,000 of BTC in 4h open and one month in sight. The measures not installed, and nothing else of the price changed, not even the last good download | Seen in 56 s. **One thousand brought, of 21.** The zoom, the place and the chosen candle, the same |
| Only the trades of a candle of 700 ago, without any run | 54 s |
| Installed, and only the USDT and the trades: no measure changes, nor their revision | 42 s, one thousand, and the measures the same |
| The asset page, 1D, a candle of 500 ago | 55 s, and only its thousand |
| A run that changes nothing | 21 words, and no candle |
| The comparison fails | What there was stays, and it is seen 55 s after it is back |
| `npm test` | 78 of 78, two of them new: any figure of a candle changes the word; and only what changed takes its place, also if a candle appears or goes |

**Repeated, because this touches them:** the chart, 43 of 43; the price of now, `check_live.py`, 34 of 34; and the pages open during an installation, `check_installed.py`, 21 of 21. **Not repeated:** phases 1 to 4 and 6, R-1, `check_prices.py` and `check_technical.py`, whose evidence is of [2027-01-01](01_IMPLEMENTATION_AND_EVIDENCE.md).

## On his Mac

Opened that day at 07:53, outside the windows of Build, with the function of the measures not installed yet.

| What | Result |
| --- | --- |
| The word of the server against the candles that the page gets, worked out apart | 58 of 58 series |
| The whole history of BTC in 4h open, 20,536 candles, for a minute | One question of 0.3 s, no candle brought, and the place the same |
| A real correction of long ago | **Not seen: Binance has made none.** Nothing was changed to provoke it |

## For ChatGPT

- Judge: `src/lib/print.ts`, `patch` in `src/lib/candles.ts`, the part `me.left` of `src/components/use-history.ts`, and the route `api/v1/candles/print`. Is there any figure of a candle in sight that is not in the word?
- Repeat, in `V2/10 Web/platform`: `npm test`, and `python3 -B scripts/check_history.py --files DIR`, about ten minutes, because it waits in real time.

## Output

```text
ok   a page with the 20,000 candles of BTC in 4h, and in sight one of 6,000 candles ago
ok   with nothing new, a minute costs 1 question of one word, and no candle
ok   a run of Build that changes nothing: everything that is held is compared, in 21 questions of one word, and no candle is brought
ok   the close, the USDT and the trades of a candle of 6,000 ago are corrected, and nothing else of the price changes: the open page says them in 56 s, without being touched
ok   only the thousand where it is were brought again: 1 question of candles, of 21
ok   and the zoom, the place, the candle that was chosen and what is held do not move
ok   only the trades of a candle of 700 ago, and no run at all: seen in 54 s
ok   the comparison fails: what there was stays, and it is done again by itself, in 55 s
ok   installed, and a correction of the USDT and the trades, that are in no measure: Build writes 0 values other than before, the revision is the same, and the open page sees it in 42 s
ok   1 question of candles, the same measures, and the place does not move
ok   the asset page, 1D, a candle of 500 ago: seen in 55 s, and only its thousand is brought
ok   no page had an error, and the log has neither the key nor the text of an error
all good
```
