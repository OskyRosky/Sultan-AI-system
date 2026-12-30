# V2 — Automatic evidence and hours of the daily job

- Prepared on 2026-12-29. Approved by the owner: evidence from 2027-01-03, and H-1. **Nothing is installed nor changed.**
- **H-1 goes in the shared installation with S7 and the follow-up:** [SHARED_48H](SHARED_48H/README.md). Its steps replace those of part 2.
- Both start only when the two tests have ended **and their evidence is saved**.

## 1. Before anything

| Step | When | Who |
| --- | --- | --- |
| 48 hours of V2.3: `V2_3_OPERATION.md` | 2026-12-30, after 9:40 Costa Rica | The owner runs it, Claude reads it |
| Acceptance of V2.3 | After ChatGPT's audit | The owner |
| Seven days of V2.1: output of `punctuality.py` saved in `V2_1_PUNCTUALITY.md` | 2027-01-03, after 18:40 | The owner runs it, Claude records it |
| Installation of what follows | After that | **The owner, with one command.** Claude cannot install jobs on his Mac |

## 2. H-1: hours of the daily job

The Mac is on from about 9:00 to 20:00.

| Now | Proposed | Why |
| --- | --- | --- |
| 7:10 | **9:05** | At 7:10 it is off |
| 9:30, 10:10, 14:10, 18:10 | The same | They follow the closes of 10:00, 14:00 and 18:00 |
| When he logs in | The same | It covers a Mac that was off |

**A detail found while preparing it.** Taking 7:10 away without putting anything has a cost: if the Mac was asleep and not off, macOS runs the missed 7:10 as soon as it wakes up, and that is what brings the night candles. Without it they
would wait until 9:30. With 9:05 they arrive at the same time as today. **Approved by the owner on 2026-12-29.**

- It changes `TIMES` in `install_job.py`, and nothing else of the collection. The 48-hour evaluator compares that list with its own, frozen one, and refuses to judge if they differ. That is right: its test will have ended. Its file is kept as it is, as evidence.
- The tests of that list are changed with it. Afterwards, one day of runs is looked at, and it goes back with one command if something fails.
- The night closes keep arriving late, at about 9:05. With the Mac Mini it is looked at again: it is outside this block.

## 3. Automatic evidence

A job apart, `com.sultan.market.evidence`, at 10:40 and 18:40. Not a step of the daily one: if it fails or takes long, the collection does not notice.

| Requirement | How |
| --- | --- |
| It only reads | Session opened as read-only, with 10 seconds for each query. It creates no table and asks nothing to Binance |
| It does not disturb | If the daily job is running, it waits, up to 40 minutes, and then writes "not done: the job was still running". It takes none of its locks. **And if the job starts later, it gives way:** see below |
| It does not start before | It refuses any date before 2027-01-03 18:40 Costa Rica, and also if the two pieces of evidence of part 1 are not there |
| It does not fail in silence | It writes "started" before and "ended" after. If the former one did not end, or a turn is missing, the next report says it in its first line. A failure gives a notice on the Mac |
| Dates | Start, end and last candle, in UTC and in Costa Rica |
| Nothing of the reserve | Counts and states. No signal one by one, no price after a signal, and no result of V2.4, published or not |
| It accepts nothing | It says "measured", never "verified" nor "accepted". It does not touch the status documents nor the board |
| No commit nor push | It writes in `logs/evidence/`, outside Git |

What each report has:

| Part | Source |
| --- | --- |
| Each run since the former report, with its hour, result and signals tied to it | `market.runs`, `market.signal_work` |
| The 58 series: last candle, whether it is up to date, missing and waiting for a second read | `market.coverage`, `market.signals_now` |
| Time between each close and its final candle | `market.candles` |
| The record against the calculation from zero, once a day, at 18:40 | The function that exists in `signals_evidence.py` |
| Candles corrected by Binance, and events of the signals, in numbers | `market.candle_changes`, `market.signal_events` |

### If the daily job starts when the evidence is already working

**It could stop the collection, and it was found while preparing this control.** Reading does not block writing. But each daily run begins with `schema.sql`, which replaces views and touches the definition of tables, and for that PostgreSQL waits until nobody is reading them. It has no limit of time there: a long reading would keep the download waiting.

| Rule | |
| --- | --- |
| Short readings | Each query in its own transaction, closed at once, and at most 10 seconds. Nothing is calculated with a transaction open |
| It gives way | Before each query it looks at whether the job has started. If so, it closes its connection, waits for the end, and starts the report again from the beginning |
| One moment | A report never mixes data from before and after a run |
| It says so | "Interrupted by the run of 10:10, repeated at 10:14". After three interruptions, "not done", with its notice |

The same holds for the web, which will read at any hour: its limit is 5 seconds for each query, and criterion 11 of V2.7 looks at it.

A `latest.json` with the date and the result lets Claude, and the page one day, know whether it is alive: **no report for more than 26 hours is a failure, and not an absence of problems.**

**Its limit:** if the Mac is off there is no report. The next one says which turns are missing.

## 4. How it is accepted

| Test | Expected |
| --- | --- |
| It tries to write in a disposable database | Refused |
| Before its date, and without one of the two pieces of evidence | It does nothing, and says why |
| With the daily job running | It waits; the job ends in its usual time |
| **The job starts when the evidence has already begun,** in each of its queries, and with one made slow on purpose | The job waits 10 seconds at most, ends well and gives the same result as without evidence. The report starts again and says it |
| Stopped in the middle | The next report says it |
| With PostgreSQL off | Failure, notice, and the collection untouched |
| Search in its files for hits, misses, sides or prices of a signal | None |
| Three days on the owner's Mac | Two reports a day, or the missing turn said |
