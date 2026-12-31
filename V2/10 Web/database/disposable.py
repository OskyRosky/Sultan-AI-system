"""A PostgreSQL that this file makes and removes, with a copy of the engine and INVENTED prices. Never the owner's.

There is no address to give: the server lives in a temporary folder, listens only on a socket of that folder, and nothing of the
environment (PG*, POSTGRES*, SULTAN*) is read. The engine is copied, as block_tests.py does, and runs on the copy.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import psycopg2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ENGINE, HISTORY = ROOT / "V2/02 Data Platform", ROOT / "V2/99 History"
PORT = 54997
UTC = timezone.utc
AT = datetime(2026, 12, 31, 0, 20, tzinfo=UTC)                          # the moment of the invented data, for the clock of the web: 18:20 of 30 December in Costa Rica
FIRST = datetime(2025, 6, 1, tzinfo=UTC)
H4, D1, WINDOW = timedelta(hours=4), timedelta(days=1), timedelta(hours=120)
STARTS = {"BTC": 60000, "ETH": 3000, "BNB": 600, "SOL": 150, "XMR": 160, "BCH": 400, "TAO": 400, "LTC": 90, "AVAX": 30, "LINK": 15, "ETC": 25, "DASH": 30, "UNI": 8, "DOT": 6, "NEAR": 5, "FIL": 5, "RUNE": 4, "SUSHI": 1, "SHIB": 2e-5, "PEPE": 1e-5}      # round and invented


def programs():
    for folder in ("/usr/lib/postgresql/16/bin", "/opt/homebrew/opt/postgresql@16/bin", "/opt/homebrew/opt/postgresql@17/bin", os.path.dirname(shutil.which("initdb") or "")):
        if folder and Path(folder, "initdb").exists():
            return Path(folder)
    sys.exit("PostgreSQL is not here: nothing was run")


@contextmanager
def server():
    """Gives connect(database, user). At the end the server is stopped and its folder removed."""
    for k in [k for k in os.environ if k.startswith(("PG", "POSTGRES", "SULTAN"))]:
        del os.environ[k]
    bin_, base = programs(), Path(tempfile.mkdtemp(prefix="sw", dir="/tmp"))
    root = os.geteuid() == 0                                            # PostgreSQL refuses to run as root: only in a container
    if root:
        shutil.chown(base, "postgres", "postgres")
    run = lambda *a: subprocess.run([*(["runuser", "-u", "postgres", "--"] if root else []), *map(str, a)], check=True, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C.UTF-8"}, cwd=base)  # noqa: E731
    try:
        run(bin_ / "initdb", "-D", base / "pg", "-U", "tester", "-A", "trust", "-E", "UTF8", "--locale=C")
        run(bin_ / "pg_ctl", "-D", base / "pg", "-o", f"-k {base} -c listen_addresses='' -p {PORT} -c fsync=off", "-l", base / "log", "-w", "start")

        def connect(database="postgres", user="tester", autocommit=True):
            db = psycopg2.connect(host=str(base), port=PORT, dbname=database, user=user)
            db.autocommit = autocommit
            return db
        connect.version = run(bin_ / "postgres", "--version").stdout.strip()
        yield connect
    finally:
        subprocess.run([*(["runuser", "-u", "postgres", "--"] if root else []), str(bin_ / "pg_ctl"), "-D", str(base / "pg"), "-m", "immediate", "stop"], capture_output=True, cwd="/tmp")
        shutil.rmtree(base, ignore_errors=True)


def engine_copy(folder, s7):
    """The engine as it is, or with S7 applied, in a temporary folder. The real files are only read."""
    skip = shutil.ignore_patterns("__pycache__", ".*", "test_*", "*.html")
    for name in ("market", "candles", "stage_a"):
        shutil.copytree(ENGINE / name, Path(folder) / "V2/02 Data Platform" / name, ignore=skip)
    market = Path(folder) / "V2/02 Data Platform/market"
    if s7:
        subprocess.run(["patch", "-p1", "-s", "-i", str(HISTORY / "V2_3_PROPOSAL_S7/signals.patch")], cwd=market, check=True, capture_output=True)
    return market


def walk(rng, start, n):
    """Invented 4h candles: a price that comes and goes between levels, with some pushes, and volume that grows with the movement."""
    level, trend, x, closes = 0.0, 0.0, 0.0, []
    for i in range(n):
        if rng.random() < 0.012:
            trend = rng.normal(0, 0.0022)
        level += trend
        x += -0.06 * (x - level) + rng.normal(0, 0.0095)
        closes.append(x)
    close = start * np.exp(np.array(closes) - closes[-1])              # it ends at its round price
    open_ = np.concatenate([close[:1], close[:-1]])
    up, down = np.abs(rng.normal(0, 0.0042, (2, n)))
    move = np.abs(np.log(close / open_))
    volume = 3e8 / start ** 0.85 * np.exp(rng.normal(0, 0.28, n)) * (1 + 45 * move) * np.where(rng.random(n) < 0.05, 1.9, 1)
    return open_, np.maximum(open_, close) * (1 + up), np.minimum(open_, close) * (1 - down), close, volume


def aimed(structure, rng, start, n, side):
    """A longer walk, cut so that its last candle gives a signal of that side by the rule itself."""
    import pandas as pd
    zone = {"bullish": "support", "bearish": "resistance"}[side]
    while True:
        x = walk(rng, start, n + 1500)
        d = pd.DataFrame(dict(t=pd.date_range(FIRST, periods=n + 1500, freq="4h"), open=x[0], high=x[1], low=x[2], close=x[3], volume=x[4]))
        for k in reversed([k for k, r in enumerate(structure.calculate(d, "4h")[f"{zone}_reaction"]) if r == "high volume" and k >= n]):
            scale = start / x[3][k]
            cut = [y[k - n + 1:k + 1] * (scale if i < 4 else 1) for i, y in enumerate(x)]
            again = structure.calculate(pd.DataFrame(dict(t=d.t[:n], open=cut[0], high=cut[1], low=cut[2], close=cut[3], volume=cut[4])), "4h")
            if again[f"{zone}_reaction"].iloc[-1] == "high volume" and 0.6 < again[f"{zone}_distance"].iloc[-1] < 2:
                return cut


def candles(pairs, seed, last=None, holes=None, aim=None, structure=None):
    """{(pair, market, timeframe): rows}. The daily candles are made of the 4h ones. last: {pair: opening of its last 4h candle}.
    holes: {pair: openings that are missing}. aim: {pair: side of the signal that its last 4h candle gives}, looked for with the rule."""
    out, n = {}, int((AT - FIRST) / H4)
    for i, (pair, market) in enumerate(pairs):
        rng, start = np.random.default_rng([seed, i]), STARTS.get(pair[:-4], 0.5)
        o, h, l, c, v = aimed(structure, rng, start, n, aim[pair]) if pair in (aim or {}) else walk(rng, start, n)
        digits = max(2, 6 - int(np.floor(np.log10(c.min()))) - 1)
        end, gone = (last or {}).get(pair, AT), set((holes or {}).get(pair, ()))
        four, day = [], {}
        for k in range(n):
            t = FIRST + k * H4
            if t > end or t in gone:
                continue
            row = [round(float(x[k]), digits) for x in (o, h, l, c)] + [round(float(v[k]), 4), round(float(v[k] * c[k]), 2), 1000]
            four.append((t, *row))
            day.setdefault(t.replace(hour=0), []).append(row)
        out[pair, market, "4h"] = four
        out[pair, market, "1d"] = [(t, r[0][0], max(x[1] for x in r), min(x[2] for x in r), r[-1][3], round(sum(x[4] for x in r), 4), round(sum(x[5] for x in r), 2), 1000 * len(r))
                                   for t, r in sorted(day.items()) if t + D1 <= AT and (t + D1 - H4 <= end)]
    return out


class Engine:
    """The modules of a copy of the engine, loaded from its folder."""
    def __init__(self, folder):
        self.folder = Path(folder)
        for m in [m for m in sys.modules if m in ("load_market", "derived", "indicators", "structure", "signals", "condition_after", "collect_candles", "collect", "common")]:
            del sys.modules[m]
        sys.path.insert(0, str(self.folder))
        try:
            import condition_after  # noqa: F401  structure.py asks for it later
            import indicators
            import load_market
            import signals
            import structure
        finally:
            sys.path.remove(str(self.folder))
        self.market, self.indicators, self.structure, self.signals = load_market, indicators, structure, signals
        self.assets = load_market.source.ASSETS

    def fill(self, db, data):
        """Its own tables and its own calculation, on invented candles. Live signals are those of the last ten days."""
        db.autocommit = False
        self.market.create(db)
        self.signals.create(db)
        with db, db.cursor() as q:
            q.execute("INSERT INTO market.signal_start (at) VALUES (%s)", (AT - timedelta(days=10),))
            for pair, market in self.assets:
                q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s) ON CONFLICT DO NOTHING", (pair, market))
            q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', %s, %s) RETURNING run_id", (AT - timedelta(minutes=10), AT - timedelta(minutes=8)))
            run = q.fetchone()[0]
            self.market.save(db, run, [(*k, v) for k, v in data.items()])
            q.execute("UPDATE market.candles SET confirmed_at = clock_timestamp(), first_confirmed_at = clock_timestamp()")
        self.calculate(db, run)

    def calculate(self, db, run=None):
        db.autocommit = False
        self.indicators.update(db)
        self.structure.update(db)
        self.signals.run(db, run)
        db.commit()
        db.set_session(isolation_level="DEFAULT")
        with db, db.cursor() as q:                                      # the moment of the invented data and not the one of the test
            q.execute("UPDATE market.runs SET started_at = %s, finished_at = %s WHERE job = 'signals'", (AT - timedelta(minutes=8), AT - timedelta(minutes=7)))
            q.execute("ANALYZE")


def on_time(q):
    """The invented live signals, decided ten minutes after their close and not when the test runs."""
    q.execute("ALTER TABLE market.signals DISABLE TRIGGER only_add")
    q.execute("""UPDATE market.signals SET decided_at = CASE origin WHEN 'live' THEN published_at + interval '10 minutes' ELSE '2026-12-20 00:30+00' END,
                 warnings = regexp_replace(regexp_replace(warnings, '(; )?issued late: more than 30 minutes after the close', ''), '^; ', '')""")
    q.execute("ALTER TABLE market.signals ENABLE TRIGGER only_add")
    q.execute("ALTER TABLE market.signal_events DISABLE TRIGGER only_add")
    q.execute("UPDATE market.signal_events SET decided_at = %s", (AT - timedelta(minutes=5),))
    q.execute("ALTER TABLE market.signal_events ENABLE TRIGGER only_add")


def install_web(q):
    for name in ("roles.sql", "web.sql"):
        q.execute((HERE / name).read_text(encoding="utf-8"))


def set_clock(q, at):
    """Only here: the clock of the web says another hour."""
    q.execute(f"CREATE OR REPLACE FUNCTION web.clock() RETURNS TIMESTAMPTZ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$ SELECT '{at.isoformat()}'::timestamptz $$")
