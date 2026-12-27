# V2.1 Local Evidence

Read-only checks of V1's files on 2026-12-26, for the [V2.1 scope](V2_1_DATA_AND_FEATURES.md).
Reproduce with `python3 -B diagnostic_v2_1_inputs.py`. The files grow twice a day, so
totals that include December 2026 will rise; anything before 2026 should not change.

## 1. What `volume` measures

Base volume: bitcoins or ethers, not dollars.

- V1 calls `ccxt.binance.fetch_ohlcv` (`V1/02 Data Platform/flows/ingest_ohlcv_flow.py`)
  and keeps six fields. `poetry.lock` pins ccxt 4.5.51. In that version, `parse_ohlcv`
  returns position 5 for spot pairs and leaves out position 7, quote asset volume.
- Binance documents position 5 as `Volume` and position 7 as
  [`Quote asset volume`](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints).
- Size agrees: BTCUSDT on 2026-05-11 shows 12,951.76 at a price near 81,700. As bitcoins
  that is about USD 1,058 million; as dollars it would be absurd.
- V1's contract says only "Volumen negociado", with no unit.

## 2. Candles read before they closed

V1's `ingested_at` is the start of the run. All early rows are from 10 and 11 May 2026.
Rows are per asset; BTC and ETH are identical in pattern.

| Timeframe | Early rows | Candles affected | Result today |
| --- | --- | --- | --- |
| 4h | 10 | 2026-05-10 20:00 and 2026-05-11 00:00 | **Not final.** No version was read after the close |
| 4h | | 2026-05-11 12:00 | Correct. The early row equals the one read later |
| 4h | | 2026-05-11 16:00 | A correct version exists; the D2 reader takes the early one |
| 1D | 8 | 2026-05-10 and 2026-05-11 | A correct version exists; the D2 reader takes the early one |

That is five wrong candles per asset, ten in all. Example: BTC on 11 May is read with a
volume of 303 instead of 12,952.

**Why.** Files are named with random identifiers. The D2 diagnostic keeps the last row in
file-name order, not the most recent. V1's PostgreSQL table keeps the last write; it was
not checked.

**Independent confirmation.** The final daily candle holds more volume than its six 4-hour
candles: 193.46 and 2,836.50 BTC are missing on 10 and 11 May, and 3,139.25 and 58,166.35
ETH. This also explains the daily differences reported earlier.

**Still possible.** V1 decides whether a candle is closed with the clock after the
download. A candle downloaded just before its close can pass. No case was found after
11 May.

**Effect on D2: none.** Before 2026 there are no early rows, no versions that differ, and
the 3,049 complete days match their six 4-hour candles in both assets. V1's raw files
hold two or more equal reads after the close for 19,853 of 20,497 4-hour candles and
3,393 of 3,419 daily ones, per asset. Another 642 and 26 have one read; two 4-hour candles
have none. No reads after the close disagree.

## 3. Frozen baseline inputs

Candles that open before 2026-01-01, as the D2 diagnostic reads them. SHA-256 of one line
per candle: opening time in seconds, then open, high, low, close and volume.

| Series | Candles | SHA-256 |
| --- | --- | --- |
| BTCUSDT 4h | 18,337 | `4036617ba3f9531e80920322d4142bdd276d4097de9235bad361a72a46fa939c` |
| BTCUSDT 1d | 3,059 | `22e9ad8323c7543e0595907accdc1f1caa0aacee681ebd1258befabeec4ce719` |
| ETHUSDT 4h | 18,337 | `041cfd7a8a499575672b6d7f92dcb8ddb946a1ae5d39b116bf05f50046e8bfd0` |
| ETHUSDT 1d | 3,059 | `3c7881721e0305fa3b9c95e7e28a51c0e275c7490e23fcacbc0c325fd95d6dda` |

## 4. Where 533 → 484 → 465 and 110 → 107 → 104 come from

Reproduced. **Provisional**, because the third number uses an approximation.

| Step | 4h | 1D | Fields and dates |
| --- | --- | --- | --- |
| Research cases of rule 1.0, BTC and ETH | 533 | 110 | Candles from 2017-08-17 to 2025-12-31 |
| Signal closes on or after 2018-08-17 | 484 | 107 | 12 calendar months after the first daily candle |
| Seven-day mean of daily close × base volume at least 50M, as first reported | 465 | 104 | Seven days ending at the signal close |
| Same, with the O-2 timetable | 465 | **103** | Seven days before the candle opened |

The missing input is the traded quote amount, which V1 does not store. It cannot be
rebuilt, but it can be bounded: it lies between low × volume and high × volume.

| Counts with the floor | 4h | 1D, as reported | 1D, O-2 |
| --- | --- | --- | --- |
| Lower bound to upper bound | 464 to 465 | 103 to 104 | 103 to 103 |
| USDT at 0.95 to 1.05 USD | 463 to 467 | 103 to 106 | 102 to 104 |

Seven-day windows under 50M by the approximation: 98 for BTC, the last ending 2017-11-28;
336 for ETH, the last ending 2020-01-08.

## Not checked

PostgreSQL, any live Binance or CoinMarketCap request, the Binance archive, and the
listing dates of the pilot pairs. No signal outcome was computed.
