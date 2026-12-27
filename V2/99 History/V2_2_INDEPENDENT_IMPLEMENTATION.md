# V2.2 criterion 5 — Specification for an independent implementation

- Prepared by Claude (Build) on 2026-12-27. **Not done yet: it needs another author.**
- Claude cannot be the author: he read the reference code before writing `structure.py`. Neither can the
  auditor who has read either of them.

## Who can do it

A person, or a new chat of any model, that has never seen the files below and receives only this page, the
rule and the input files.

**Never open:** `diagnostic_d2_signal_rules.py`, `diagnostic_d2_visual.py`, `structure.py`,
`indicators.py`, `check_structure.py`, `independent.py`, any test of them, `V2_2_EVIDENCE.md`, the visual
review, or the tables of the database.

## The package

`independent.py prepare` writes one file, `data/curated/v2_independent/V2_2_clean_room.zip`, with the
[brief](V2_2_CLEAN_ROOM_BRIEF.md), an exact extract of the rule and the twelve inputs. The author receives that file
and nothing else: neither this page nor access to the repository.

## What to read

`V2_D2_RULE_1_0.md`: section 1, with "Broken trend and recovery", and the table of lengths in section 7.
Nothing else in that file is needed. If the text allows two readings, choose one, write it down and do
not ask Claude: an ambiguity in the rule is a result worth having.

## Input

Six assets and two timeframes, fixed in advance. Folder `data/curated/v2_independent/input/`, outside Git;
`python3 "V2/02 Data Platform/market/independent.py" prepare` writes it, run by Oscar or Claude. Columns:
`open_time_utc, open, high, low, close, volume`; volume is in coins. One row per closed candle, oldest first.
A missing candle is simply absent.

| File | Candles | SHA-256 |
| --- | --- | --- |
| `BTCUSDT_4h.csv` | 20,501 | `1b6331a60cb40111f983c91f1f02c9dfbdd61ab3e8e07ba08f4248809252bbf4` |
| `BTCUSDT_1d.csv` | 3,419 | `0c15f0fe4c98d0e2930f95e0c401c8769bae0f926624ad507018b90ec29ed342` |
| `ETHUSDT_4h.csv` | 20,501 | `722983dd823137f7e0f489994e8e68dffa79b3d5c7c1b20efae2f6d4ed6b58b3` |
| `ETHUSDT_1d.csv` | 3,419 | `39b2a38d6676a80cb86a6ab5f8b42cd68999e8c62ddd758b8dbdef37e6f35504` |
| `SOLUSDT_4h.csv` | 13,977 | `c7977335f5e0321bfb553cb7237957a15529bcea87233cc3b3d8a9d88873ddbc` |
| `SOLUSDT_1d.csv` | 2,329 | `87bdb1864e51f38afc62fcc490971f35ca872b15c24b9d8c4bbcaa6ee0d91136` |
| `ADAUSDT_4h.csv` | 19,050 | `c6601d85579612f23c3704c7622d28809426319742814e717325dd22e3ae39b1` |
| `ADAUSDT_1d.csv` | 3,176 | `78fb29031fa4bb497aab08d61e750df5a73d9ff0756afcff9dbc650a32b6e84e` |
| `LINKUSDT_4h.csv` | 17,409 | `f1c58ea3c445654be48bc9f72e11f6c5f979af86ae2fff320eff49d283b5ebc4` |
| `LINKUSDT_1d.csv` | 2,902 | `10b9bdacfbf8e27eef20bbf3a032f388b2ff8984a247dba10485cb5136969c42` |
| `PEPEUSDT_4h.csv` | 7,992 | `7e35b354e10e8ae6d8b3298a675cb3cdb1b5d5de425e1120f50c8189c3e2ce7d` |
| `PEPEUSDT_1d.csv` | 1,332 | `36696cd48a16a16b6c04a8afaa1d730ab9517c8346d94395e54d125af07eada0` |

## Output

One CSV per input, with the same name, in `data/curated/v2_independent/output/`. One row per input candle, in
the same order. Leave a cell empty when the rule gives nothing.

| Column | Content |
| --- | --- |
| `open_time_utc` | Copied from the input |
| `condition` | `rising`, `falling`, `ranging` or `indeterminate`, at the close of the candle |
| `support_low`, `support_high` | The support zone that the rule uses for this candle |
| `resistance_low`, `resistance_high` | The resistance zone, likewise |
| `support_reaction` | `high volume` or `ordinary volume` if there is a bullish reaction |
| `resistance_reaction` | The same for a bearish reaction |
| `volume_ratio` | Only with a reaction: volume against the mean that the rule names |
| `support_distance`, `resistance_distance` | Only with a reaction on that side: from the close to the invalidation, in ATR |

Every column stays empty while the candle has fewer than the 150 earlier candles that the rule requires.
Numbers with full precision, without rounding.

## Delivery

The twelve files, the code, and a list of the readings chosen. State in writing that no forbidden file was
opened. Do not compute hits, misses or returns.

## Comparison

Oscar or Claude runs `python3 "V2/02 Data Platform/market/independent.py" compare`. It first checks the twelve
inputs against the fingerprints above, which are fixed in the code, and compares nothing if one is missing or
differs. Words must be equal and
numbers equal within one part in a thousand million. Every difference is explained from the text of the
rule: a mistake of either side, or an ambiguity. An unexplained difference fails the criterion. The rule is
not changed here.
