# V2 — Technical measures for the web: the receipts, last correction of M-8. Session 03 (2027-01-01)

**Author: Claude (Build), implementer. M-8, and M-7: APPROVED by ChatGPT, and M-9 authorized by Oscar, on 2027-01-02: [session 04](2027-01-02_INDICATORS_SESSION_04.md). The rest of this page is as it was written.** ChatGPT confirmed the two corrections of [session 02](2027-01-01_INDICATORS_SESSION_02.md), and found one more, relayed by the owner at 18:36. **M-9: NOT AUTHORIZED. Nothing is installed.** Build stays at 43 of 56. No commit, no push, no cost.

## 1. The correction

| What was wrong | What it does now |
| --- | --- |
| `verify` compared only the objects that the receipt of M-3 named: with none, or with some, it was satisfied. It did not look at its state | **The receipt has to be whole:** state `installed and verified`, the number of its installation, its server, and exactly the eight objects of M-3, each one with its number, and the mark of that installation on the two roles and the schema. Then **the eight that are in the database, and only they, have to be those** |
| The same with the receipt of the function: its state was not looked at | The same rule, with its one object |
| A receipt that could not be read ended in an error of Python | It stops and says why |

Everything of this is looked at before verifying. The receipt of M-3 that there is on his Mac was read, and is whole: 8 of 8.

## 2. Tests

| 75 receipts that are not valid: 52 of M-3 and 23 of the function | Before | After |
| --- | --- | --- |
| Without objects, without one of them, only one of them, one more, another number, another mark; seven states that are not the right one; another installation, without server, half written, empty | **38 were believed;** 11 ended in an error; 26 were refused | **75 refused,** without beginning to verify |
| The two that are valid, before and after | It verifies | It verifies |
| **The whole set of the installer** | 12 of 12, without this one | **13 of 13** |

Output: [before](MARKET_DATA/INDICATORS_M8_RECEIPTS_BEFORE.txt), [after](MARKET_DATA/INDICATORS_TEST_RUN.txt).

## 3. What happened meanwhile with the SQL of M-7

At 18:41, while this was tested, `indicators.sql` was changed in the repository, with three columns more, and its test too. It was not Build; it looks like the work of Web for P7-1. **The installer saw that it was not the approved one and stopped.** At 18:45 the file was the approved one again. The tests of part 2 were repeated whole on a copy apart, with the approved one.

If Web needs another version, **it is another function: M-7 is judged again, and the installer changes its fingerprint,** and so M-8 too. It is better to decide it before M-9, and not after.

## 4. Fingerprints

| File | SHA-256 | |
| --- | --- | --- |
| `install_indicators.py` | `9d19043ab05f4ce0e78f4d216d910776403670483195b985d88e82bc7dd3a8c7` | **New** |
| `test_install_indicators.py` | `14200a03d10827c3585123bc2a9af47c3231083e5f9bb687a59ac410baf679e8` | **New** |
| `indicators.sql` | `9c31e4ce813f1de540b05371a85d3a4be46e94350db0da50397cc091ed9d4730` | The approved one |
| `install_prices.py` | `fe043b940ac9496daf26b5f2d3ff462ca28229e9d3d28e749db0440b777d317e` | As it was |

## 5. Decisions

| Id | Who | Decision |
| --- | --- | --- |
| M-8 | ChatGPT | Is the correction right? |
| P7-1 | Oscar and ChatGPT, with Web | Is it solved in the page, with the SQL as it is, or with another version of the function? |
| M-9 | Oscar | Installing it, after the two |

## 6. Files

New: this page and `INDICATORS_M8_RECEIPTS_BEFORE.txt`. Changed: `install_indicators.py`, `test_install_indicators.py`, `INDICATORS_TEST_RUN.txt`, the heading of session 02, `V2_CHATGPT_AUDIT.md`, `V2_DECISION_LOG.md`, `MASTER_STATUS.md` and the board. Not touched: the SQL and the pages of Web, everything of M-3, production, the daily job, signals and rule 1.0.
