"""V2.1 Stage A: shared definitions. Standard library only."""
import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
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


# Pilot of the V2.1 record. Listing and end times come from dated notices, never from the
# download. `first`/`last` bound the search window that keeps two assets or two listings apart.
# No `end` means the pair still traded when the window closes; `last` is then a fixed cut-off,
# so the expected count never depends on what was downloaded.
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
         listed="2023-09-22 08:00", end=None, first="2023-05-01", last="2026-12-01",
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


def listings(note):
    """Known listings of a project as a list; one entry may be written without the list."""
    return [e for e in (note if isinstance(note, list) else [note]) if isinstance(e, dict)]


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


# --- What a stored file is worth -------------------------------------------------------

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_log(raw=None):
    """Latest download record of each file. A file that was set aside has none."""
    path, out = (raw or RAW) / "manifest.jsonl", {}
    for line in path.read_text().splitlines() if path.is_file() else []:
        e = json.loads(line)
        if e.get("event") == "set aside":
            out.pop(e["file"], None)
        else:
            out[e["file"]] = e
    return out


def downloaded(path, log, status=200):
    """The file is the one the provider answered with that status, unchanged since."""
    e = log.get(path.relative_to(RAW).as_posix())
    return bool(e and e["status"] == status and path.is_file() and sha256(path) == e["sha256"])


def archive_state(path, log):
    """'verified', 'not published', or the reason why the file is not evidence.

    Verified needs the provider's own checksum file, downloaded as such, to name this file and
    match it. A fingerprint computed here never replaces it. Collection and analysis both call this.
    """
    check = path.with_name(path.name + ".CHECKSUM")
    if downloaded(path, log, 404) and b"NoSuchKey" in path.read_bytes():
        return "not published"
    if not path.is_file():
        return "not downloaded"
    if not downloaded(path, log):
        return "no valid download record"
    if not downloaded(check, log):
        return "published checksum missing"
    m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(\S+)\s*", check.read_text(errors="replace"))
    if not m or m.group(2) != path.name:
        return "published checksum unreadable"
    if m.group(1).lower() != sha256(path):
        return "checksum mismatch"
    try:
        return "verified" if read_zip(path) else "archive is empty"
    except (zipfile.BadZipFile, ValueError, IndexError, ArithmeticError):
        return "archive unreadable"


def candle_state(path, log):
    """Live endpoint: 'ok', 'empty', 'ticker unknown', or 'failed: ...'. Only 'ok' has rows."""
    if downloaded(path, log):
        try:
            body = json.loads(path.read_text())
            if isinstance(body, list):
                return ("ok" if body else "empty"), [parse_row(x) for x in body]
        except (ValueError, IndexError, TypeError, ArithmeticError):
            pass
        return "failed: malformed response", []
    if downloaded(path, log, 400):
        try:
            if json.loads(path.read_text()).get("code") == -1121:
                return "ticker unknown", []
        except (ValueError, AttributeError):
            pass
    e = log.get(path.relative_to(RAW).as_posix())
    return (f"failed: HTTP {e['status']}, curl {e['curl_exit']}" if e else "failed: not requested"), []


# --- What a CoinMarketCap answer proves ------------------------------------------------
# Error codes as Claude knows them from CoinMarketCap's documentation; not re-read in this pass.
# An unknown code is never read as a plan limit.
CMC_CODES = {1001: "invalid credentials", 1002: "invalid credentials", 1005: "invalid credentials", 1007: "invalid credentials",
             1003: "account or payment state", 1004: "account or payment state", 1006: "explicit plan restriction",
             1008: "rate limit", 1009: "rate limit", 1010: "rate limit", 1011: "rate limit"}


def ranking_outcome(entry, content):
    """(outcome, detail, data). Only 'ok' has data; only 'explicit plan restriction' can support
    the limitation route of A3, and then only for a key confirmed to be on the free plan."""
    if entry is None:
        return "not requested", "", None
    if entry.get("outcome") == "missing credentials":
        return "missing credentials", "no CMC_PRO_API_KEY in .env", None
    status = entry["status"]
    if entry["curl_exit"] or not status:
        return "network or proxy failure", f"curl exit {entry['curl_exit']}, no answer from the provider", None
    try:
        body = json.loads(content)
        info = body["status"]
        code, message = int(info["error_code"]), str(info.get("error_message") or "")
    except (ValueError, KeyError, TypeError):
        body, code, message = None, None, ""
    detail = f"HTTP {status}, error_code {code}" + (f", message: {message}" if message else "")
    if body is None:                                  # not CoinMarketCap's own format
        if status == 200:
            return "malformed response", detail, None
        if status in (401, 403, 407, 451):
            return "access blocked, source unknown", detail + "; proxy, region or firewall, not a plan limit", None
        return ("rate limit" if status == 429 else "transient failure" if status in (408, 500, 502, 503, 504)
                else "unclassified error"), detail, None
    if code:
        kind = CMC_CODES.get(code)
        if kind == "explicit plan restriction" and not (status == 403 and message):
            kind = None
        return kind or ("rate limit" if status == 429 else "transient failure" if status >= 500 else "unclassified error"), detail, None
    if status != 200:
        return ("transient failure" if status >= 500 else "unclassified error"), detail, None
    data = body.get("data")
    if data in (None, []):
        return "empty response", detail, None
    try:
        ranks = [a["cmc_rank"] for a in data]
        assert all(type(n) is int and n > 0 for n in ranks) and len(set(ranks)) == len(ranks)
        assert all(a["symbol"] and a["name"] and Decimal(str(a["quote"]["USD"]["price"])) > 0 for a in data)
    except (AssertionError, KeyError, TypeError, ArithmeticError):
        return "malformed response", detail + "; ranks, names or prices are missing or repeated", None
    return "ok", detail, data


def ranking_file(path, log):
    entry = log.get(path.relative_to(RAW).as_posix())
    if entry and entry["sha256"] and not downloaded(path, log, entry["status"]):
        return "malformed response", "the stored file changed after the download", None
    return ranking_outcome(entry, path.read_bytes() if entry and entry["sha256"] else b"")
