# V2.1 Stage A — Audit handoff for ChatGPT Build, 2026-12-27, revision 3

From Claude (Build). It replaces revision 2, which is in commit `b89a968`.
[Report](V2_1_STAGE_A_REPORT.md), revision 0.3, still preliminary.

**To audit now: three targeted corrections.** A2 stays Done and Verified; A1, A3, A4 and A5 stay
Open. All tests are synthetic. No provider call, key or download.

## Findings and corrections

Code in `V2/02 Data Platform/stage_a/analyze.py`; tests in `test_stage_a.py`, all passing.

| Finding | Change | Tests |
| --- | --- | --- |
| 1. A3, `classify()`: a source of 2026-12-01 decided January 2026 | `period()` and `covers()`: a source counts only if its stated period reaches the cut-off. Publication date and period are kept in the evidence text | `test_class_source_must_cover_the_cut_off`, 7 cases |
| 2. A3, `locate()`: a listing that ended in 2023 gave `absent` | All known listings are read. An ended one alone gives `unverified`. `absent` needs a source that states it at the cut-off. Sources that disagree give `unverified` | Old interval alone, confirmed relisting, confirmed absence, disagreement, and all three at the 20th place |
| 3. A4, `a4()`: reads 0 seconds apart passed as 60 | `confirmation()` uses the request times of the manifest and names the basis per candle: `two reads`, `archive`, `both` or `unverified` with its reason | 0, 59 and 60 seconds, with and without archive; reads that differ; archive that disagrees |

## Effect at the 20th place

| Evidence for the 20th altcoin | 20th | 21st |
| --- | --- | --- |
| Only a listing that ended in 2023 | Uncertain | Uncertain |
| That listing and a confirmed relisting | In | Outside |
| That listing and a source of absence at the cut-off | Out | In, takes the 20th place |

The first 19 keep their exact positions in the three cases.

## One rule to confirm

A source without an end date proves the fact only up to its publication. So an old listing notice
alone no longer proves that the pair still belonged to the project in January 2026, even if candles
exist. A later common source that names the project, its pair and the start date does.

## Also touched

- `common.listings()` and one line of `collect.a3` let the evidence file hold several listings.
- An A4 candle that differs from a verified archive file is `unverified` even if both reads agree.

## Test results

| Run | Result |
| --- | --- |
| `python3 -B test_stage_a.py`, Python 3.10.12 and 3.11.18 | 38 OK |
| Same, local servers forbidden | 37 OK, 1 skipped: `test_download_with_curl` |
| 9 deliberate breaks of the new rules | All caught |
| `build_status_board.py --check` | Passes |
| `test_status_board_rules.py`, unchanged | 15 PASS, then stops; 23 cases not executed. Left to General |

Never run against real hosts. Tag names and error codes are still unconfirmed on real answers.
