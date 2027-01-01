# V2 — Market data: last correction of the installer, M-5.1. Session 04 (2026-12-31)

**Author: Claude (Build), implementer. M-5.1, and with it M-5: APPROVED by ChatGPT, relayed at 20:26: [session 05](2026-12-31_MARKET_DATA_SESSION_05.md). The rest of this page is as it was written.** M-5.2, M-5.3 and M-6: APPROVED by ChatGPT, relayed by the owner at 20:19. Build stays at 43 of 56. **Nothing is installed.** No commit, no push, no cost.

## 1. The defect, found by ChatGPT

The way back looked at the identity of the server and the database only if it found objects there. Against another one, empty, it took the receipt as finished, erased `database.env` and left the real installation in its place without papers. It also closed connections there, before looking.

## 2. The correction

`same_place()` compares the server and the database with the receipt **before anything else**: at the beginning of the way back, of `take_away()`, before `finished()`, and of `ours()`. With or without objects. If they differ, it stops, says why, and touches neither the receipt, `database.env`, the connections nor the objects. The way back that follows a fault goes through the same place.

In its own database, with its objects already gone, it goes on tidying up the receipt and the key, and can be repeated.

## 3. Tests

| Test | Before | After |
| --- | --- | --- |
| Another server, empty | **Fails:** it closed a connection there | OK |
| Another database of the same server | **Fails:** the same | OK |
| After a fault, another server answers | **Fails:** receipt and key lost, 8 objects left | OK |
| Its own place, without objects | OK | OK |
| **Whole set** | 14 of 14, without these four | **18 of 18** |

Each of the first two looks at the receipt, the key, the connections, the objects and the permissions, in both places. Output: [before](MARKET_DATA/INSTALL_M5_1_BEFORE.txt), [after, whole set](MARKET_DATA/INSTALL_TEST_RUN.txt).

| File | SHA-256 |
| --- | --- |
| `install_prices.py` | `fe043b940ac9496daf26b5f2d3ff462ca28229e9d3d28e749db0440b777d317e` |
| `test_install_prices.py` | `b14dd30b24cf7e5dc4e11771566bd70d917533876970d531829af1bfbfd7e83e` |
| `reconcile.py`, as it was | `fc5060d7821f5eeee8697fd5d8bb6ddafef6e4f7e39ad6ba509d0c287783d78d` |

## 4. Decision

M-5.1, and with it M-5: ChatGPT. Afterwards, and only then, Oscar's double click on `INSTALL_PRICES.command`.

## 5. Files

New: this page and `INSTALL_M5_1_BEFORE.txt`. Changed: `install_prices.py`, `test_install_prices.py`, `INSTALL_TEST_RUN.txt`, the heading of session 03, `V2_CHATGPT_AUDIT.md`, `MASTER_STATUS.md` and the board. Not touched: the contract of the web, market data, signals, the daily job and launchd.
