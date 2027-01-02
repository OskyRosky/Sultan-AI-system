# V2 — Technical measures for the web: installation, M-9. Session 04 (2027-01-02)

**Author: Claude (Build), implementer.** Build stays at 43 of 56. No commit, no push, no cost.

## 1. Decisions

| Id | Who | State |
| --- | --- | --- |
| M-7, the function | ChatGPT | **Approved,** relayed by the owner on 2027-01-02 at 06:57 |
| M-8, the installer | ChatGPT | **Approved,** the same |
| M-9, installing it | Oscar | **Authorized** at 06:57: "I authorize M-9, the installation of the approved read-only technical indicators function." |

[The page that opens the installer](MARKET_DATA/INDICATORS_AUTHORIZATION.md) was written by Claude after those words. It is good only for `install_indicators.py`, `9d19043a…`.

## 2. State

**Authorized and ready. Not installed when this page was written:** Claude does not reach the PostgreSQL of the owner nor starts programs on his Mac. What is missing is his double click on `MARKET_DATA/INSTALL_INDICATORS.command`.

Looked at before: the fingerprints of the installer, the SQL, `install_prices.py`, `indicators.py` and `derived.py` are the approved ones; the receipt of M-3 is whole; and there is neither a receipt nor a page of this.

| On 2 January, Costa Rica | |
| --- | --- |
| It can be done | 7:16 to 8:49, 10:16 to 13:54, 14:16 to 17:54, and from 18:16 |
| If the hour is wrong | It stops by itself, and nothing changes |

## 3. The evidence, once it is installed

| What | Where | Right if |
| --- | --- | --- |
| Installed and verified | [INDICATORS_INSTALLED.md](MARKET_DATA/INDICATORS_INSTALLED.md) | It is there, with that title. If it is not, it is not installed: see `INDICATORS_LAST_RUN.md` |
| The 58 series | The same | As many candles as there are, and every value equal to the table of Build |
| Only reading | The same | 7 forbidden things refused; 0 permissions added in `market` |
| The prices of M-3 | The same | 8 of 8 objects, and the same answers |
| Receipt | The same, and `_local/web/indicator_installation.json`, outside Git | 1 function, "installed and verified" |
