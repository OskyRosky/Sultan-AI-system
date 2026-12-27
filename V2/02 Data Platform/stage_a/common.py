"""V2.1 Stage A: shared definitions. Standard library only."""
import csv
import io
import zipfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "data" / "raw" / "v2_stage_a"            # ignored by Git
STEP = {"4h": 4 * 3600_000, "1d": 24 * 3600_000}      # milliseconds
FLOOR = Decimal(50_000_000)
FIELDS = ("open", "high", "low", "close", "base", "quote", "trades")


def ms(text):
    """UTC text, 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM', to milliseconds."""
    fmt = "%Y-%m-%d %H:%M" if " " in text else "%Y-%m-%d"
    return int(datetime.strptime(text, fmt).replace(tzinfo=timezone.utc).timestamp()) * 1000


def utc(value):
    return datetime.fromtimestamp(value / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def months(first, last):
    """'YYYY-MM' from first to last, both included."""
    y, m = map(int, first.split("-"))
    while f"{y:04d}-{m:02d}" <= last:
        yield f"{y:04d}-{m:02d}"
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


def previous_month(now):
    return (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")


# Pilot of the V2.1 record. Listing and end times come from dated notices, never from the
# download. `first`/`last` bound the search window that keeps two assets or two listings apart.
# No `end` means the pair still traded when the window closes.
INTERVALS = [
    dict(id="LUNA-old", pair="LUNAUSDT", asset="Terra, original chain (now LUNC)",
         listed="2020-08-21 10:00", end="2022-05-13 00:40", first="2017-08-01", last="2022-05-20",
         listed_source="https://medium.com/terra-money/luna-listed-on-binance-3a1717aa9d1e",
         end_source="https://it.finance.yahoo.com/news/binance-comes-good-threat-delists-032637962.html"),
    dict(id="LUNA-2.0", pair="LUNAUSDT", asset="Terra 2.0, a different asset, same ticker",
         listed="2022-05-31 06:00", end=None, first="2022-05-20", last="2023-01-01",
         listed_source="https://tokeninsight.com/zh/news/binance-will-list-terra-2.0-luna-in-the-innovation-zone-on-may-31",
         end_source=None),
    dict(id="FTT-1", pair="FTTUSDT", asset="FTX Token, first listing",
         listed="2019-12-20 03:00", end="2022-11-15 04:30", first="2017-08-01", last="2023-05-01",
         listed_source="https://www.binance.com/en/support/articles/360038147271",
         end_source="https://fxnewsgroup.com/forex-news/cryptocurrency/binance-to-remove-several-ftt-pairs-from-list-of-trading-instruments/"),
    dict(id="FTT-2", pair="FTTUSDT", asset="FTX Token, second listing",
         listed="2023-09-22 08:00", end=None, first="2023-05-01", last=None,
         listed_source="https://www.binance.com/en/support/announcement/fe93095a80944d31b42fa7eb2afdb12c",
         end_source=None),
    dict(id="XMR", pair="XMRUSDT", asset="Monero",
         listed="2019-03-15 04:00", end="2024-02-20 03:00", first="2017-08-01", last="2024-07-01",
         listed_source="https://www.binance.com/en-NG/support/announcement/360025316371",
         end_source="https://www.binance.com/en/support/articles/f73b083ba6834771b07dbe5319917ae5"),
    dict(id="BCHSV", pair="BCHSVUSDT", asset="Bitcoin SV",
         listed="2018-11-16 08:00", end="2019-04-22 10:00", first="2017-08-01", last="2020-01-01",
         listed_source="https://www.coinspeaker.com/binance-bitcoin-cash-abc-bitcoin-cash-sv/amp",
         end_source="https://www.binance.com/en/support/articles/360026666152"),
    dict(id="MATIC", pair="MATICUSDT", asset="Polygon, replaced by POL",
         listed="2019-04-26 15:00", end="2024-09-10 03:00", first="2017-08-01", last="2025-01-01",
         listed_source="https://www.coinspeaker.com/binance-results-matic-network-ieo/amp",
         end_source="https://www.binance.com/en/support/articles/6a6de383727f4659a3050f7982e1620f"),
]
A4_DAYS = ("2025-05-26", "2025-06-01")
REVIEW = dict(ranking="2026-01-04", first="2025-12-29", last="2026-01-04", history="2025-01-04")


def parse_row(r):
    """One kline, REST or archive. Position 5 is base volume, position 7 quote asset volume."""
    t = int(r[0])
    if t > 10 ** 14:                                  # spot archive uses microseconds from 2025
        t //= 1000
    return t, dict(zip(FIELDS, [Decimal(str(r[i])) for i in (1, 2, 3, 4, 5, 7)] + [int(r[8])]))


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode()
    return [parse_row(r) for r in csv.reader(io.StringIO(text)) if r and r[0].isdigit()]


def merge(batches):
    """Rows by opening time, and the times at which two copies disagree."""
    out, conflicts = {}, set()
    for rows in batches:
        for t, row in rows:
            if t in out and out[t] != row:
                conflicts.add(t)
            out.setdefault(t, row)
    return out, conflicts


def grid(start, stop, step):
    """Opening times of every candle that overlaps [start, stop)."""
    return list(range(start - start % step, stop, step))


def stretches(times, step):
    """Consecutive opening times grouped as (first, last, count)."""
    out = []
    for t in sorted(times):
        if out and t == out[-1][1] + step:
            out[-1] = (out[-1][0], t, out[-1][2] + 1)
        else:
            out.append((t, t, 1))
    return out
