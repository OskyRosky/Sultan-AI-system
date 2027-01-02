# V2 — Technical measures for the web: audit of Build and installer. Session 01 (2027-01-01)

**Author: Claude (Build). The SQL is of Web, and Build judges it here. The installer is of Build. M-7: favorable audit of ChatGPT. M-8: two corrections, made in [session 02](2027-01-01_INDICATORS_SESSION_02.md), that rules over this page where they differ, fingerprints included.** Build stays at **43 of 56**. **Nothing is installed.** No commit, no push, no cost.

## 1. Answer

- **The function is right, and can be installed as it is:** `web.price_indicators`, `9c31e4ce…`. No correction is asked for.
- **It has an installer of its own,** with its receipt and its way back. The one of M-3 does not change.
- **One minor defect, in the page and not in the function:** an open page does not always notice that an old candle was corrected. Part 3. It is of Web, and does not stop the installation.
- **It waits for two things:** the audit of ChatGPT (M-7 and M-8) and the words of Oscar (M-9).

## 2. What was looked at in the SQL

Web's 14 tests, repeated by Build with the candles of today, 525,662: **14 of 14.** Its own evidence was not written over.

| Point | Found | |
| --- | --- | --- |
| Official source | `market.indicators_final` is the one that the schema calls the only source of anything definitive. The function reads it and repeats none of its rules | Right |
| Confirmed candles | A measure is given only if the candle, **and all those before it in its series,** were read twice with the same values. Otherwise the candle is there, and its measures empty | Right |
| Version of the formulas | Only version 1. If Build raises it, it gives nothing. If somebody changes `indicators.py` without raising it, the function does not know: the installer and the page compare its fingerprint | Right |
| Pages | The same candles, order and word about the earlier ones as `web.price_candles`, also with gaps. A question that is not right gives no rows | Right |
| Permissions | Only `sultan_web` executes it. Rights of `sultan_web_owner`, fixed `search_path`. **No permission more in `market`** | Right |
| Time | 0.015 s with 1,000 candles, here. The web waits for 2 s | Right |
| A correction, in the database | The series leaves the view at once, and comes back calculated from its first candle. What a corrected candle said before is in `market.candle_changes`; **the measures of before are not kept,** and the function gives the ones of now | Right, and it is said |
| Does it say something of a hidden signal? | No. Six of the nine are not in rule 1.0. The ATR is, and comes from public candles with a public formula. Neither pivots, volume of the rule, zones nor conditions | Right |
| Are the explanations of `technical-words.ts` the formulas? | The six, read against `indicators.py`: they are | Right |

**One thing to know.** If `market` is put back from a backup, as the way back of 3 January does, PostgreSQL has no statistics for a while and the function takes more than 5 s: the web says that the measures did not answer, and the prices stay. With `ANALYZE`, that PostgreSQL does by itself a little later, 0.01 s again. Seen here.

## 3. Defect P7-1, of Web: an open page and a correction

After each download the page asks for the last 200 candles again, and compares the measures of **the first one** of them with what it held (`rewritten`, in `lib/technical.ts`). Only if they differ does it ask for the history again.

| What is corrected, and how far back | Not noticed |
| --- | --- |
| The close, 215 to 700 candles | 1 of 60 |
| The close, 700 to 1,000 | 6 of 59 |
| The close, 1,000 to 2,000 | 29 of 59 |
| **The highest, at any distance from 215** | **179 of 180** |

The highest only enters the ATR and the 52 weeks, and the exponential means forget. Then the old part of that page keeps measures of before, **and the candle its former price,** until it is opened again. [Output](MARKET_DATA/INDICATORS_REVISION_PROBE.txt).

- **How much it matters:** little. Only in a page that was open, and in the 24 runs of the job looked at until 31 December, Binance corrected no candle. The database and a page that is opened again are right.
- **Proposed to Web:** after a download that left something new, ask again for all that is held, and not only for the last 200. It needs nothing of Build.

## 4. With M-3

| Before this | What is done |
| --- | --- |
| `ROLLBACK_PRICES.command` finds a function that is not in its receipt | It stops and touches nothing: tried. **The order is: first `ROLLBACK_INDICATORS.command`, and then that one** |
| `install_prices.py verify` says that the functions are not the five approved | It is right, and harmless. With this installed, the one to use is `install_indicators.py verify` |
| The receipt, the key, the roles and the five functions | Not touched. The installer looks at them before and after, and with one difference it goes back |

## 5. The installer

`MARKET_DATA/install_indicators.py`. It uses the guards of `install_prices.py`, with its approved fingerprint, and does not copy them.

| Part | What it does |
| --- | --- |
| Gate | **Without `INDICATORS_AUTHORIZATION.md`, with the fingerprint of the installer and the words of Oscar, it does nothing.** That page is not there: a double click today only says so |
| Before | Same hours and lock as M-3. Fingerprints of the SQL, of `indicators.py` and of `derived.py`. The prices installed, by their receipt. The 58 series calculated. The function not there |
| Install | One COMMIT, with its mark and its receipt on the disk before it |
| Verify, as `sultan_web` | The 58 series whole: equal to the table of Build to the last bit, and calculated again from the candles. Owner, text, permissions, time, and 7 forbidden things |
| After | `market`, the permissions, the five functions and what they answer: the same |
| If anything fails | It takes the function away, looks again with a new connection, and says what it saw |
| The page that the web looks for | `INDICATORS_INSTALLED.md`: the last thing that is written, and the first one that is taken away |

**11 of 11 tests,** on a disposable PostgreSQL 16 with the prices put in by their own installer: [output](MARKET_DATA/INDICATORS_TEST_RUN.txt).

| Tried | |
| --- | --- |
| There and back, whole | 525,662 candles, 4,647,931 values. 14 seconds here. Afterwards, everything as before |
| Without authorization, or with one of another version | It does nothing |
| 7 reasons not to start, and the hour and lock of the job | Nothing touched |
| 6 faults on purpose, and a value spoiled by 0.001 % in the table | Taken away by itself, and the prices stay |
| Something of somebody else: on top, with the same name, without receipt, another server, another database | Not touched |
| The server stopped at three moments, and the process killed at two | The way back leaves everything as before, and can be repeated |
| The daily job | It never works at once with this. Its schema, of now and with S7, runs over the function. The restoration of 3 January too |

## 6. What is not verified

His PostgreSQL: the function is not there, and nothing of this has been run on his Mac. Whether the 58 series are equal there is what the installation says.

**The windows:** nothing of the job, its hours, the signals, rule 1.0 nor the evaluators changes. It adds one function that nobody of Build calls. Proposed: not on 3 January from 18:40, when S7 is put in, so as not to do two things at once.

## 7. Decisions

| Id | Who | Decision |
| --- | --- | --- |
| M-7 | ChatGPT | The function `web.price_indicators`, `9c31e4ce…`, and this audit of Build |
| M-8 | ChatGPT | The installer and its way back |
| M-9 | Oscar | Installing it. Only after M-7 and M-8 |
| P7-1 | Web | The correction of part 3 |

## 8. Files

New, in `MARKET_DATA/`: `install_indicators.py`, `INSTALL_INDICATORS.command`, `ROLLBACK_INDICATORS.command`, `test_install_indicators.py`, `INDICATORS_TEST_RUN.txt`, `INDICATORS_REVISION_PROBE.txt`; and this page. Changed: `V2_CHATGPT_AUDIT.md`, `V2_DECISION_LOG.md`, `MASTER_STATUS.md` and the board. Not touched: everything of M-3, the SQL and the pages of Web, the daily job, signals and rule 1.0.

| File | SHA-256 |
| --- | --- |
| `install_indicators.py` | `a60810de204c1642b8e749bf23e498d41b351823bae2bee22437c92ed6278e88` |
| `test_install_indicators.py` | `c298de99943e954df8a297c6367910b205e7d69e06bf95dc8f9f8d964cade076` |
| `indicators.sql` | `9c31e4ce813f1de540b05371a85d3a4be46e94350db0da50397cc091ed9d4730` |
| `install_prices.py` | `fe043b940ac9496daf26b5f2d3ff462ca28229e9d3d28e749db0440b777d317e` |
