# Step 1 — Contract and reserve

- Work of 2026-12-30, delivered to the owner's Mac on 2026-12-31. Built by Claude (Web). **Not audited.**

| File | What it is |
| --- | --- |
| [V2_7_CONTRACT.md](../../V2_7_CONTRACT.md) | Each field of Market and Asset: source, rounding, and what is shown if it is missing or old |
| `V2/10 Web/database/roles.sql`, `web.sql` | Two roles and four functions that only read. The filter of the 2026 reserve is inside |
| `V2/10 Web/database/disposable.py`, `test_web.py` | The disposable server and the tests |
| [V2_7_TEST_RUN.txt](../../V2_7_TEST_RUN.txt) | Raw output, with fingerprints of the files |

| Last full run, 2026-12-31 03:10 UTC | Tests | Failed | Skipped |
| --- | --- | --- | --- |
| Engine as it is | 19 | 0 | 0 |
| Engine with S7 | 19 | 0 | 1, does not apply: it tests putting S7 in |

**Failed on the way.** The first runs failed because of the tests: too many connections, a wrong expected doubt, and an expected zero that was not right for signals with another known verification. The filter was not changed to make a test pass. After the last correction, the full run was repeated on both engines.

**Not tested.** The owner's server; `pg_hba.conf`; his Mac; the pages, which do not exist. What of criteria 8 and 9 is missing is in the contract.

**Decision pending, not urgent.** V2.4 writes its opening as a file in Git and the design expected a record in the database. Someone has to decide who copies it before step 9. Until then the reserve stays closed.

## For ChatGPT

- Judge: can any answer of the four functions reveal that a hidden signal exists? Is any permission of `sultan_web` wider than needed?
- Repeat: Python with `psycopg2`, `numpy` and `pandas`, and PostgreSQL 16. Run `python3 -B "V2/10 Web/database/test_web.py"`. It takes 8 minutes and rewrites `V2_7_TEST_RUN.txt`. Not from 5 minutes before a scheduled run until it ends.
