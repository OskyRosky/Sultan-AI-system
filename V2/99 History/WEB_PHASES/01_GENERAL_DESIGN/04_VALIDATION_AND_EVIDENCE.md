# Phase 1 — Validation and evidence

- Claude (Web), 2026-12-31. **What follows is what Claude tested on its own work. It is not an audit.**

## Result

| Check | Where | Result |
| --- | --- | --- |
| Types and build | Linux, Node 22.24.0 | Correct |
| Backend, `tests/api.test.mts` | The same | 9 of 9 |
| Browser, `tests/browser_check.py` | Chromium | 39 of 39 |
| Known vulnerabilities, `npm audit` of production | Registry | 0 |
| Installation, build and start with `START_V2.command` | The owner's Mac | Correct, 2026-12-31 11:49. Built again at 11:55 with the corrections |
| The five sections in Chrome | The owner's Mac | The five open, 11:55. [Picture from his Mac](screenshots/6_mac_chrome_general.jpg) |
| Status board, `--check` | The owner's Mac | It matches its documents |

## Found on the way and corrected

| Defect | Correction |
| --- | --- |
| On the wide screen of the owner, the map of the market left half of its panel empty | The map fills its panel |
| Without a signal in force, the chart opened an old one and moved months back | "Sin señal confirmada nueva", with the state of the market. An old one is only opened by choosing it |
| Names of zones and levels one over another | Levels on the left and zones on the right |
| The button of the empty view had no visible text | Visible |
| "En orden" with series not up to date | "Con avisos" |

## Limits and pending

- **Nothing real is connected.** No figure of the platform is of the market, except the documents of Metodología.
- It does not deliver any of the 12 official criteria: they need the real source, the reserve and an audit.
- Not tested: Safari, a real phone, a screen reader, and the chart with a finger.
- The chart holds the last 1,100 candles of 4h and 578 of 1D. The whole history belongs to its phase.
- The explanation in Spanish of the rule is written by Claude. It gives no numbers, and the official text is beside it in English. It has to be reviewed.
- `V2/10 Web/design/` and `WEB_STEPS/` are of the rejected designs. They stay until the owner decides.
- Condition of past candles and history of runs: the functions of the web do not give them yet.

## Output

```text
ok 1 - the operational view gives no data, and it is the one by default
ok 2 - every answer of the demonstration says that it is synthetic, and none is kept
ok 3 - the universe is the 29 assets of Build, in two timeframes
ok 4 - the 58 series: columns of one length, gaps counted, signals on their candle
ok 5 - General adds what the series say
ok 6 - what is not in the closed lists is refused, always with the same answer
ok 7 - only this computer, and only reading
ok 8 - the methodology is read from the frozen rule and its fingerprint is the approved one
ok 9 - the source has no address, key nor package of a database or an exchange
# pass 9
# fail 0

ok   opens on General, in the demonstration
ok   menu: Precios históricos
ok   menu: Señales y motores
ok   menu: Salud del sistema
ok   menu: Metodología
ok   menu: General
ok   29 tiles in the market
ok   positions, P&L and Fear & Greed not available
ok   a tile opens its asset
ok   the picker has the 29
ok   search and Enter choose the asset
ok   the timeframe changes and stays in the address
ok   a series without a definitive reading says so
ok   the box of a candle has its values
ok   the wheel zooms
ok   the range changes the chart
ok   another signal changes its explanation
ok   state and verification, always two labels
ok   no signal in force is told as a state, and no old one is opened
ok   the probability is not estimated
ok   a layer can be hidden
ok   the five steps of the rule
ok   the bearish side is its mirror
ok   light mode
ok   and it stays after reloading
ok   operational /: no synthetic value
ok   operational /precios: no synthetic value
ok   operational /senales: no synthetic value
ok   operational /salud: no synthetic value
ok   without the backend it says that there is no connection
ok   no error in the console and no request to another site
ok   phone: the menu opens, goes and closes
ok   contrast, dark: the lowest of the text colours is 6.36:1
ok   contrast, light: the lowest of the text colours is 4.99:1
ok   nothing is wider than a screen of 360
ok   nothing is wider than a screen of 768
ok   nothing is wider than a screen of 1024
ok   nothing is wider than a screen of 1512
ok   nothing is wider than a screen of 2560
```

## For ChatGPT

- Judge: does any synthetic figure appear without its label, or any figure in the operational view? Does the Spanish of Metodología say something different from the rule? Are the differences of [01_DESIGN.md](01_DESIGN.md) acceptable?
- Repeat: open `START_V2.command`; then, in `V2/10 Web/platform`, `npm test`, and `python3 tests/browser_check.py` with Playwright.
- Git: no commit nor push by Claude, as the owner ordered. To publish: `V2/10 Web/platform`, `WEB_PHASES/01_GENERAL_DESIGN`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/`.
