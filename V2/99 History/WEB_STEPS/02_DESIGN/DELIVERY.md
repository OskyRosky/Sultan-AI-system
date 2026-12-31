# Step 2 — Design

- Delivered on 2026-12-31 by Claude (Web). **Waiting for the owner's choice: A or B.** Invented data.
- Open [OPEN_ME.html](OPEN_ME.html) with a double click. It needs no server, internet or database.

| | A, board | B, reading |
| --- | --- | --- |
| Market | 29 assets in one table, 4h and 1D side by side | Signals first, in sentences; then a map of conditions |
| Asset | Reasons beside the chart | Reasons below the chart, in three steps |
| Good for | Comparing everything at once | Understanding one signal |
| Weak at | Dense | Market does not show price, zones or volume of each asset |

**It is a design and not the application.** Work: the choice of design, page, dark and phone, and the way from BTC to its page and back. Do not work: the other assets, the other tabs, and 4h / 1D.

**To correct in the chosen one:** the date of a signal breaks in two lines in A; on the phone, the names of the zones touch the candles.

**Tested** in Chromium on Linux: both designs, both pages, dark and phone, without errors or requests to the internet. Not tested in Safari nor on the owner's Mac.

Source: `V2/10 Web/design/`. `build.py` draws, `view.py` makes the page.
