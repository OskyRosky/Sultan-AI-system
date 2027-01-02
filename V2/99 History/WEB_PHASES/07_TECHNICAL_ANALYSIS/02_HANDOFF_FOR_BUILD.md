# Phase 7 — Handoff for the Build chat: `web.price_indicators`

- Claude (Web), 2027-01-01. **Prepared and tested on a disposable server. Not installed.** The owner authorized its preparation at 12:49, in these words: "Do not install the new function in production until Build-side audit and separate installation authorization."
- **Done by Build that day:** the function is right, [session 01](../../2027-01-01_INDICATORS_SESSION_01.md), and favorable for ChatGPT, M-7. Its installer, M-8: sessions [02](../../2027-01-01_INDICATORS_SESSION_02.md) and [03](../../2027-01-01_INDICATORS_SESSION_03.md). Not authorized, M-9. **The SQL of this page has not changed.**
- **P7-1, that Build left to Web, is solved in the page, with the function as it is:** [03_AUDIT_AND_CORRECTIONS.md](03_AUDIT_AND_CORRECTIONS.md). M-7 and M-8 do not have to be judged again for it.
- Two things were asked of Build: **audit this SQL, and prepare its installation.** To install it, the owner has to say so, apart.

## What it is

| | |
| --- | --- |
| File | `V2/10 Web/database/indicators.sql`. Way back: `indicators_remove.sql` |
| Function | `web.price_indicators(pair, timeframe, before, count)`, with the pages of `web.price_candles`: the same arguments give the same candles |
| Gives | Identity of the candle, `earlier`, `formulas`, `sma_20`, `sma_50`, `ema_20`, `ema_50`, `rsi_14`, `macd`, `macd_signal`, `atr_14`, `close_vs_high_52w` |
| Reads | `market.candles`, `market.assets` and `market.indicators_final`, that `sultan_web_owner` could already read. **No permission more in `market`** |
| Joins | By asset, market, timeframe and opening, the four, exactly |
| Empty | If the candle is not confirmed, if Build has not calculated it, if something before it was corrected, or if `formulas` is not 1 |
| Does not give | The pivots, `pivot_high_known` and `pivot_low_known`; the volume of the rule, `volume_prev_mean_20` and `volume_prev_ratio_20`; the other columns of the view; nor zones, conditions or signals |
| Who can execute it | Only `sultan_web`. `SECURITY DEFINER`, of `sultan_web_owner`, with a fixed `search_path` |

| File | SHA-256 |
| --- | --- |
| `indicators.sql` | `9c31e4ce813f1de540b05371a85d3a4be46e94350db0da50397cc091ed9d4730` |
| `indicators_remove.sql` | `821d83d9a7e05fff39865ce188b926de7f69b0c132a502167d7a6482ceae57fd` |
| `test_indicators.py` | `92d0e2c0653280985f588baa0085b1af44911129a11633afca61185638f4aca4` |
| `prices.sql`, that is installed and does not change | `ebaa35c50a78ec2cfca9b53a1ef77e323bd5630804a5d3b0e79db71fe99f624b` |

## To audit

Repeat, in `V2/10 Web/database`: `python3 -B test_indicators.py --files DIR`, half a minute. 14 tests, [raw output](SQL_TEST_RUN.txt): the 58 series against the table and another calculation; no later candle changes a former one; corrections; other formulas; Spot and Perpetuo; permissions; what there is before, after and after the way back; and that the daily schema runs over it.

| Question for Build | Why |
| --- | --- |
| Is `indicators_final` the official source, and is a correction always seen in it? | The function trusts that view, and repeats none of its rules |
| Does any of the nine say something of a hidden signal? | Rule 1.0 uses the ATR of the candle before, its pivots and the volume. Of these, only the ATR is given. Web believes that it gives away nothing, because it comes from candles that are public |
| Are the explanations of `technical-words.ts` the ones of `indicators.py`? | They are what the owner reads |

## To install, when he authorizes it

**`install_prices.py`, of M-3, does not know this function.** With it in place, its `verify` stops, "the functions of the schema web are not the five approved", and its `rollback` stops too, because it would not be of its receipt. Nothing would be harmed, but the prices could not be taken away with a double click. So Build has to choose:

| Option | |
| --- | --- |
| An installer of its own, with its own receipt and way back | **Recommended by Web.** The one of M-3 stays as it was approved. Its `verify` would have to accept this function, or be run before. Its `rollback`: first the way back of this one |
| One installer for both | It opens again something that was audited and is in use |

| # | What the installation has to do |
| --- | --- |
| 1 | Keep the guards of M-3: the fingerprint of the file, the same server and database, the lock of the daily job, away from 7:10, 9:30, 10:10, 14:10 and 18:10 |
| 2 | Look at `market`, its permissions and the five functions before and after: the same |
| 3 | As `sultan_web`: the nine of some series, against the table; and what it cannot do |
| 4 | If anything fails, `indicators_remove.sql` |
| 5 | **Only if everything is right,** write `V2/99 History/MARKET_DATA/INDICATORS_INSTALLED.md` |

The page begins with this line, exactly, and has the SHA-256 of `indicators.sql` somewhere in it:

```text
# The technical measures in the owner's database: installed and verified
```

The web looks at that page in each question. With it, the measures appear without opening the web again; if it is taken away, or the SQL of the repository changes by one letter, they say "No disponible" and the function is not asked for. **So: the page is the last thing to be written on installing, and the first one to be taken away on going back.** If the SQL of the repository changes one day, they are off until it is installed again.

## From then on

| Matter | |
| --- | --- |
| A change of formula | On raising `FORMULAS`, the function gives nothing, and the page says "No disponible". Web reviews its explanations and the function, and it is installed again. If only `indicators.py` changes, the explanation says that it has to be reviewed |
| Load | One question with each page of candles, in the same transaction, 2 seconds at most, three connections as before. **For P7-1, each minute and only with the page open:** the measures of each open series whole, some 21 questions in 4h and 4 in 1D, and one for each of the 29 of Market, two at once. With the three pages open, 54 short questions of measures and 0.7 s of the database a minute on the disposable server. Does Build agree? |
| `web.price_candles` | It has the slowness that Web found here: the join with `indicators_final` makes PostgreSQL look at the 58 series. With two more conditions that say nothing new, `i.pair = p_pair AND i.timeframe = p_timeframe`, this function went from 0.5 s to 0.02 on the disposable server. **Optional, and not changed:** `prices.sql` is approved and installed |

Web does not touch PostgreSQL, the job nor `MARKET_DATA`.
