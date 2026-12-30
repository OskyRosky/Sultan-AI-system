# V2.3 — 48 hours of operation, adapted to the owner's hours

- Proposed by Claude on 2026-12-29 and corrected the same day after rounds 17 to 22 of Codex. **Not used yet:** it waits for its audit, and then Claude puts it in the engine.
- The owner approved adapting the validation to 9:00 to 20:30, Costa Rica, on condition that it is audited first.
- Windows 1 and 2 stay failed, with their rule and their file. This one judges only from window 3 on.

| Id | Condition | How |
| --- | --- | --- |
| E1 | Exemptions fixed beforehand | Only by the hour: every run of the installed schedule inside 9:00 to 20:30 is asked for. 9:05 too, once it is installed. Today only 7:10 is exempt, and if it takes place and is not sound, it fails: one that says that it ended well, or that another was working, needs that sound run in the database. With the Mac on, or without evidence that it was off, it has to have a start in the log within 30 minutes of that time: a later one proves nothing |
| E2 | The candles of the night, within 30 minutes | From the first boot of that day, the earliest of what the run says, with seconds, and `last reboot`, with minutes; if the job had started before that, after 6:00, from that start, by the log or by the database, whatever boot came later. **Nothing gives more time, a later close neither**: with the Mac switched on before 5:30, the candle of 6:00 cannot be in time and the window fails. One second more fails. Without the evidence of the boot, it fails |
| E3 | Missing, late or failed runs of the day | They fail. A run counts only if a start of launchd in the log ended well and has its same beginning and its same end, within 10 seconds (in the real ones, 2 at most); and at its time, or in the start of the session. The run that opens the window too, and it has to be of a scheduled time or within 30 minutes of a boot: one of 10:45 is not, even if it is the first of the day. The log's time has the same limit as the database's. A start in the log that failed or has no end makes the window fail, also if the database does not know it. A new beginning is the same start only 60 seconds after it said that it would try again, and twice at most. An error of Python without an hour is a start that died |
| E4 | Two nights | Whole nights only, whatever the start |
| E5 | The schedule | The one of `install_job.py` has to be one of the two approved lists, the same as the installed file and the one that launchd has loaded, and the file not changed since before the window. An entry with anything else than hour and minute, both whole numbers, or any other change, the Python that runs it included, in the file or in what launchd has loaded, of the installed job, is not approved. Since the last boot, the starts that launchd counts have to be those of the log: installing it again puts that count to zero |
| E6 | Former evidence | Each window has its page and its counts from 3 on, with the fingerprint of the counts in the page, and in the name of the counts. The page says the run that opens it and is refused for another, and a run opens one window only: those of windows 1 and 2, runs 8 and 10, open none. The counts say whether they are of the window or of the whole record. The counts are there before the page that names them, so a cut at any point leaves a page with its counts. With its verdict, it is read-only and is not written again. Window 1: `V2_3_OPERATION_WINDOW_1.md` |
| E7 | Nothing else is easier | See below |
| E8 | It only reads, and gives `judge` its evidence | `gather`: runs with their boot, log of the job, installed and loaded schedule, starts counted by launchd, boots and times switched off, and the second read of the values of now of each corrected candle: they need their own sound run. A correction after the end changes nothing of the window, with its second read or without it. One corrected before the end and again after it fails, because the second read of the values in between is not kept. The record by origin: decisions, events, what can be verified and counts, [real example](../../../../../V2/99%20History/V2_3_RECORD_BY_ORIGIN.md) |
| E9 | Tests | 83 of 83, in `V2/99 History/V2_3_TEST_RUN.txt` |

**What changed in the 31 former tests.** Their content and what they expect stay. They needed: the evidence that did not exist, attempts, schedule and boots, made by their own helper; the boot of the runs that begin in the start of the session or before their time; the list of hours, taken from the schedule; and one message, "the schedule of install_job.py is not the approved one that is installed". 50 tests are new. Each condition added after rounds 18 to 22 was taken away on a copy, 54 of them one by one: every time some test failed.

**It is less than before in one thing:** nothing shows that the job works at night, because it does not run then. What it shows is that the night is recovered.

**It depends on the owner in two things:** switching on after about 9:28 loses the run of 9:30, and the window fails. And at night the Mac has to be off, or on: asleep, it wakes by itself for a moment and takes longer than 30 minutes to bring the night, as on 2026-12-29, when it took 33.

**What it cannot prove,** and says so: launchd forgets its count when the Mac is switched off. So a start that died without writing one word is not seen by itself: with the Mac on, the window fails because that hour has no start in the log; with the Mac off, launchd starts nothing. A start of an hour that is asked for cannot be lost either, because its run would be missing. And that a schedule was changed and put back in a day before the last boot is only seen by the date of its file.

Its tests are run by `V2/99 History/block_tests.py`.

Calendar, if it is approved in time: from the run of 10:10 of 2026-12-30 to 2027-01-01 at about 10:12. The first run can be chosen afterwards, because the job does not change; the rule cannot.

The answers to round 23 are in [session 01 of Block 3](../../../../../V2/99%20History/2026-12-30_BLOCK_03_SESSION_01.md).

## Answers to round 21

| Id | Your finding | Now |
| --- | --- | --- |
| E1 | Switched off in the very minute of an exempt run | The list of the system has minutes only: it proves that the Mac was off if that minute had ended before the run. If not, the run has to have left its word |
| E2 | 9:03 of the list and 9:03:01 of the run are the same boot | One entry of that minute is that boot. A second one of the same minute is another, and counts |
| E3 | The log could say an earlier hour than the schedule | Both moments, of the log and of the database, have to be at the hour or later |
| E5 | launchd could have something else that starts the job | What it has loaded can only start by its calendar, and with the session if the file says so: no interval, no keeping alive, no file, port nor event |
| E8 | A later correction hid any fault of its asset | Only what that correction explains is left out: that its own series waits, and the signals from that candle on. Limit: another fault of that same series that waits for its second read at that moment cannot be told apart |
| E9 | The test did not see the query of `boot_at`; a correction could be treated by a run that did not reach it | The answer of the test has the columns that the query names. The run has to reach the corrected candle |

## Answers to round 22

| Id | Your finding | Now |
| --- | --- | --- |
| E1 | Off and on again in the minute before an exempt run | It proves that the Mac was off only if nothing in the list switches it on between that and the run, that same minute included |
| E2 | A candle of the night corrected before its limit | What counts are its new values: their second read and their signals have the same limit. If it was corrected again after the limit, nobody knows what was ready, and it fails |
| E3 | The opening run could have one of its two moments before its time | Both have to be at the hour or later, as in the others |
| E5 | launchd could have another variable, or anything that nobody looked at | It is the other way now: `KEYS`, `PROPERTIES` and `VARIABLES` are all that `launchctl print` may say of the job, and with anything else it is not accepted |
| E8 | What a later correction explains was guessed | Nothing is guessed nor hidden. What is out of date in a series corrected after the window is written in the page, and there is no verdict, NOT COMPLETE, until it is gone. This replaces the limit of round 21 |
| E9 | No test of a socket | Any key that is not in the list, sockets among them |
