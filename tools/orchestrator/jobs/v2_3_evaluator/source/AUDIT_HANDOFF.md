# V2.3 — 48 hours of operation, adapted to the owner's hours

- Proposed by Claude on 2026-12-29. **Not in the repository and not used yet:** it waits for ChatGPT's audit, and then the owner puts it there.
- The owner approved adapting the validation to 9:00 to 20:30, Costa Rica, with ChatGPT's conditions.
- Windows 1 and 2 stay failed, with their rule and their file. This one judges only from window 3 on.

| Condition | How |
| --- | --- |
| Exemptions fixed beforehand | `DEMANDED`: 9:30, 10:10, 14:10 and 18:10. Only 7:10 is exempt. If 9:05 takes its place (H-1), it is not asked for by itself: the night is |
| The candles of the night, within 30 minutes | Final and treated by their signals within 30 minutes of the boot of that day. If the Mac was on or asleep, from the first run after 6:00. One second more fails |
| Missing or failed runs of the day | They fail, as before. So does an exempt run that takes place and is not sound |
| Two nights | A window with fewer than two nights does not pass. It has to start in the run of 10:10, or later that day |
| The same schedule installed | Only one of the two approved lists of `install_job.py` |
| Former evidence preserved | Each window has its own file, `V2_3_OPERATION_WINDOW_N.md`, from 3 on. One that has its verdict is not written again |

**It is less than before in one thing:** nothing shows that the job works at night, because it does not run then. What it shows is that the night is recovered.

**It depends on the owner in one thing:** switching on after 10:00 loses the run of 9:30, and the window fails.

Tests: 43 of 43. The 31 of rounds 7 to 11 are the same ones, judged with the former hours, but for the line that compares the list; 12 are new.

```bash
python run_tests.py ~/Trading/Sultan-AI-system          # NumPy, pandas and psycopg2. No database
```

Calendar, if it is approved in time: from the run of 10:10 of 2026-12-30 to 2027-01-01 at about 10:12. The first run can be chosen afterwards, because the job does not change; the rule cannot.

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |
