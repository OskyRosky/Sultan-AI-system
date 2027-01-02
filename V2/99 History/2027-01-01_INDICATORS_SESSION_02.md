# V2 — Technical measures for the web: two corrections of the installer, M-8. Session 02 (2027-01-01)

**Author: Claude (Build), implementer. The two corrections: confirmed by ChatGPT. One more of M-8, the receipts, in [session 03](2027-01-01_INDICATORS_SESSION_03.md), that rules over this page where they differ, fingerprints included.** M-7, the function: favorable audit of ChatGPT, relayed by the owner at 18:20. **M-9: NOT AUTHORIZED. Nothing is installed.** Build stays at 43 of 56. No commit, no push, no cost.

## 1. The two corrections

| # | What was wrong, found by ChatGPT | What it does now |
| --- | --- | --- |
| 1. Authorization | It only looked whether the fingerprint was somewhere in the page. One that said PENDING or NOT AUTHORIZED, with it, opened the gate | **The whole page is compared, to the letter.** It has one state, `AUTHORIZED BY OSCAR`, the date, and the fingerprint of this very installer. There is no place for a condition, a draft nor another state: one word more or less is a no |
| 2. `verify` by itself | It ran at any hour, without the lock of the daily job, and without asking where it was | The hours and the lock of the other two. Then, **before looking at anything:** both receipts, the server and the database of both, the function and the eight objects of M-3 by their number and mark, and no download working. Its connection cannot write, and the key of the web has to lead to the same database |

`INDICATORS_AUTHORIZATION.md` **does not exist**, and this page does not take its place. Claude writes it only after Oscar says that he authorizes M-9, and after M-8 is approved. Like any file of his Mac, it is a guard against a mistake, and not a signature.

## 2. Tests

| Test | Before | After |
| --- | --- | --- |
| Without authorization; pending, rejected and draft, with the right fingerprint; wrong fingerprint; and 18 more: 23 pages | **18 pages were accepted** | The 23 refused, without looking at the server |
| The right one | — | It installs |
| `verify` alone: 5 hours near a run, the lock taken, a run that works | **It ran** | It stops before looking |
| `verify` alone: 6 receipts that are missing or wrong, another mark, another server, another database, a key that leads somewhere else | **It ran,** and with the key it only noticed afterwards, for another reason | It stops |
| The daily job called in the middle of `verify` | — | It does not begin, and can after it |
| **The whole set of the installer** | 11 of 11, without these | **12 of 12:** one was replaced and one is new |
| The SQL of Web, again, with 525,720 candles | 14 of 14 | 14 of 14 |

Output: [before](MARKET_DATA/INDICATORS_M8_BEFORE.txt), [after](MARKET_DATA/INDICATORS_TEST_RUN.txt).

## 3. Fingerprints

| File | SHA-256 | |
| --- | --- | --- |
| `install_indicators.py` | `2527360c8d373c1facd6b09cda7ab95237cfd72d1d3bd589a5750a87ac433fa0` | **New** |
| `test_install_indicators.py` | `64f23540c419f3d98569468195954f5cae416f9384c6ceb1171d4d1045779fc3` | **New** |
| `indicators.sql` | `9c31e4ce813f1de540b05371a85d3a4be46e94350db0da50397cc091ed9d4730` | As it was |
| `install_prices.py` | `fe043b940ac9496daf26b5f2d3ff462ca28229e9d3d28e749db0440b777d317e` | As it was |

## 4. Decisions

| Id | Who | Decision |
| --- | --- | --- |
| M-8 | ChatGPT | Are the two corrections right? |
| M-9 | Oscar | Installing it, only after M-8 |

Nothing else changes of [session 01](2027-01-01_INDICATORS_SESSION_01.md): P7-1 goes on being of Web.

## 5. Files

New: this page and `INDICATORS_M8_BEFORE.txt`. Changed: `install_indicators.py`, `test_install_indicators.py`, `INDICATORS_TEST_RUN.txt`, the heading of session 01, `V2_CHATGPT_AUDIT.md`, `V2_DECISION_LOG.md`, `MASTER_STATUS.md` and the board. Not touched: the SQL, everything of M-3, the tables of `market`, the daily job, signals and rule 1.0.
