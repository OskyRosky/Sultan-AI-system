# V2 — Market data: integrity, and prices for the web. Session 01 (2026-12-31)

**Author: Claude (Build), implementer. M-1 and M-2: APPROVED by ChatGPT the same day, relayed by the owner. M-3 and M-4: authorized by Oscar at 18:36. What came after: [session 02](2026-12-31_MARKET_DATA_SESSION_02.md). The rest of this page is as it was written.** Build stays at **43 of 56**; no criterion is judged here. Nothing of production was changed: neither candles, job, schedule, signals nor windows. No commit, no push, no cost.

## 1. Answer

- **The data is real and exact.** The whole history was asked for again to Binance: 525,517 candles of 58 series, **all equal to the files**.
- **The 60,000 of BTC is an invented price** of the demonstration of the web, and so are its three missing candles: they were put there on purpose, to try how a gap is shown.
- **The 127 gaps are of Binance.** None can be recovered, so none is repaired.
- **The price did not have to wait for the signals.** It is separated now: `prices.sql`, tried on a disposable server with the real candles.
- **What is missing to see it:** the owner's yes to put it in his database, and the connection of the web.

## 2. State

| Component | State | Evidence |
| --- | --- | --- |
| Binance, both addresses | Verified | 555 answers, all 200: [BINANCE_LIVE.json](MARKET_DATA/BINANCE_LIVE.json) |
| 29 assets, 58 series | Verified | The same |
| Files = Binance | **Verified, 525,517 of 525,517**, the seven figures | SHA-256 of each series, made in the browser and here |
| PostgreSQL = files | Said by the job in each run, the last one at 18:12 of today. **Not repeated apart yet** | Part 3, task A |
| Daily job | 24 of 24 runs ended well | `logs/market_update.log` |
| Gaps | 127, absent in Binance | [GAPS.csv](MARKET_DATA/GAPS.csv) |
| Contract of prices | Built and tested, not in the owner's database | [Contract](MARKET_DATA/PRICE_CONTRACT.md), [tests](MARKET_DATA/PRICE_TEST_RUN.txt) |
| Web with real data | Not connected | `operational/source.ts` |
| Price of now | Proposed, not built | [Contract](MARKET_DATA/PRICE_CONTRACT.md) |

## 3. Tasks

### A. Reconciliation

| Compared | Result | How |
| --- | --- | --- |
| Binance, asked for again, with the files | 58 of 58 series equal; 525,517 candles | No stored answer was used. From Chrome on the owner's Mac |
| Files with a PostgreSQL | 525,517 equal, digit by digit, also through the functions of the web | On a disposable server, with the loader of the daily job |
| Files with **the owner's** PostgreSQL | Equal at 18:12 of 2026-12-31, by the job itself | At the end of each run `load_market.verify` reads back every candle and compares the seven figures; with one difference the run fails. It ended OK |

**Limit:** Claude cannot reach the owner's database, and ChatGPT could not either. The last row is of the job that is being looked at, and not of somebody else. For an independent one: **`MARKET_DATA/RECONCILE.command`, a double click on the Mac.** It only reads, takes less than a minute, and compares PostgreSQL with the files and with Binance. Tried on a disposable server: it notices a change of 0.00000001 USDT in one candle, and one candle that is not there.

### B. Gaps

| | |
| --- | --- |
| Asked for | The 127, each one in its asset and hour, without what was stored: 82 questions for the 4h candle and its two neighbours, and 82 for the 1-minute candles inside |
| Answer | 200 in all. **The two neighbours come, the candle does not, and there is not one 1-minute candle inside** |
| Class | Recoverable, 0. Confirmed absent in Binance, 127. Unresolved, 0 |
| When | 16 different hours, from 2018-02-08 to 2020-02-19, the same ones for all the assets that there were. They look like stops of Binance; that reason was not looked up |
| Repair | None, and no effect on the registration, the evaluation nor the windows |

The job does not ask again for old pages that are complete. So this has been done once, by hand, and a candle that Binance added one day to its past would not be seen. Asking again for everything takes one minute: it is proposed once a month, apart from the job.

### C. Updates

| Asked for | State |
| --- | --- |
| 10:10, 14:10 and 18:10 | In the schedule, with 7:10 and 9:30. Each of them took place every day from 28 to 31 December, and ended well |
| When the Mac is switched on | Yes: it starts with the session. The 31st at 9:44 it brought the 87 candles of the night |
| Runs that were lost | The next one brings everything that is missing: `test_missed_runs_are_recovered` |
| Second read | Each new candle, at least 60 seconds later |
| No candle twice | The key of the table forbids it. Two runs at once: the second one ends without doing anything |
| Errors and old data | The run fails and gives a notice on the Mac. 0 failures in 24 runs, 0 corrections of Binance |
| Hour of the last update | It is in `market.runs`. Nobody showed it: `web.price_status` does |

**No other job is needed, and none was made.** Two things are so by design: with the Mac off nothing is updated, and the page will say so; and each closed candle is ready about two minutes after the run.

### D. Contract

Four functions, apart from the signals: [contract](MARKET_DATA/PRICE_CONTRACT.md). 10 of 10 tests, with the 525,517 real candles:

| Tried | |
| --- | --- |
| Every candle, page by page, equal to its file as text | 58 of 58 series |
| **Without the signal engine, with it, and with its run failed** | The same answers. With the functions of before, every series said "no definitive reading" |
| The state of the price | Current, waiting, old and clock behind, at their limits |
| Not confirmed or disputed | Never given as the price |
| The daily job's `schema.sql`, of now and with S7 | It neither stops nor takes the permissions away |
| Permissions | `sultan_web` only executes the four. It reads no table and writes nothing |
| Time | Under half a second each |

Tried apart: the way back of the installation of 3 January, with this already in. The same answers.

## 4. What blocks the real prices, and what does not

| Pending of Build | Does it block the prices? | When |
| --- | --- | --- |
| Seven days of punctuality (B6, B7, B13) | No | 2027-01-03 |
| 48 hours of the signals (9 and 10), window 3 | No | 2027-01-01, 10:42 |
| S7 and shared window (6, 7, 15, 13) | No | 2027-01-03 to 06 |
| Evaluation of 2026 (8, 9, 11) | No | From 2027-01-01 |
| Another computer (14) | No | — |
| **The owner's yes to put the functions in his database** | **Yes** | When he wants |
| **The connection of the web** | **Yes** | After it |

**Would it spoil the windows?** Looked at one by one: it adds two roles, one schema and permissions to read. It changes no row, view nor function of `market`, and the evaluators do not look at it. A question of the web lasts 5 seconds at most, and the job would wait for it. Two precautions: not during a run, and the web is not open for the first time in the middle of one.

## 5. Verified, not verified and proposed

| Verified by Claude | Not verified | Proposed |
| --- | --- | --- |
| Files = Binance, whole | The owner's PostgreSQL, apart from the job | Put in `roles.sql` and `prices.sql` |
| 127 gaps absent | The load of the job in launchd today: ChatGPT saw it | Connect the web |
| 24 of 24 runs, by the log | Roles and permissions on his server | Price of now |
| The functions, on a disposable server | That the web paints the same figure | Ask again for the whole history once a month |

ChatGPT's figures agree: 525,459 candles before the run of 18:10, that brought 58 more; 127 gaps in 16 hours; XMR perpetual.

## 6. Decisions

| Id | Who | Decision |
| --- | --- | --- |
| M-1 | ChatGPT | Is the data equal to Binance, and are the 127 gaps closed as absent? |
| M-2 | ChatGPT | Can `prices.sql` be put in the owner's database before 3 January, with the analysis of part 4? |
| M-3 | Oscar | Yes or no to putting in the two roles and the four functions: only prices, only reading, no signal. It needs its own installer, with its way back, that is not made yet |
| M-4 | Oscar | Yes or no to the price of now, asked for to Binance and labelled provisional |

## 7. Files

New: `V2/10 Web/database/prices.sql` and `test_prices.py`; `MARKET_DATA/` with `PRICE_CONTRACT.md`, `PRICE_TEST_RUN.txt`, `BINANCE_LIVE.json`, `GAPS.csv`, `reconcile.py` and `RECONCILE.command`; this page. Changed: `V2_DECISION_LOG.md`, `V2_7_WEB.md`, one line in its dependencies, `MASTER_STATUS.md`, `V2_CHATGPT_AUDIT.md` and the board. Not touched: the pages of the web, `web.sql`, `roles.sql` and everything of production.

Time: about 13 minutes of 30. Additional cost: 0 USD.
