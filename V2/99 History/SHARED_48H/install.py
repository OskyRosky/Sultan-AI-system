"""One installation of S7, the follow-up of Block 4 and the run of 9:05. On the owner's Mac, with the Python of the daily job. How to use it: README.md.

  install.py check                   looks at everything that is needed, and changes nothing. Before its day it does not look at the database nor at the job
  install.py apply "WORDS OF OSCAR"  backup, change, first run and verification. If something fails before the first run, all goes back by itself
  install.py verify                  looks again at what was installed, and changes nothing
  install.py rollback "WORDS OF OSCAR"   files, database and schedule as they were in the backup. What there was is kept in another one

Files, database and schedule are always of the same version: if they are not, the job is left stopped, and it is said. Nothing is done before the two tests in progress end. No key is printed. It gives no order, and calculates no outcome.
"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HISTORY, MARKET, EVALUATION = "V2/99 History", "V2/02 Data Platform/market", "V2/06 Evaluation"
APPROVED = "tools/orchestrator/jobs/v2_3_evaluator/source/V2/02 Data Platform/market"
BACKUPS = "_local/installation"                                         # outside Git
COSTA_RICA = timezone(timedelta(hours=-6))
FROM = datetime(2027, 1, 3, 18, 40, tzinfo=COSTA_RICA)                   # the seven days of Block 1 have ended, with their last candle
OLD, NEW = "TIMES = ((7, 10), (9, 30),", "TIMES = ((9, 5), (9, 30),"
TESTS = (("test_update.py", "[(7, 10), (9, 30), (10, 10), (14, 10), (18, 10)]", "[(9, 5), (9, 30), (10, 10), (14, 10), (18, 10)]"),
         ("test_validation.py", "import validation as V\n", "import validation as V\n\nV.TIMES = install_job.TIMES = V.INSTALLED[0]                              # the invented days of these tests are of the schedule with 7:10; one of them puts the one of 9:05\n"))
TIMES = [(9, 5), (9, 30), (10, 10), (14, 10), (18, 10)]
TABLES = {"versions", "publication", "comparisons", "readings", "shares", "sensitivity", "limits", "followup"}
# {file: (fingerprint of now, fingerprint once installed)}. With any other thing on disk it stops
FILES = {
    "signals.py": ("92a3f2965d4c7caeeff35e55249647d9886f5ee6ad63b3e3661dc05c3591fd15", "ba169751efa489dc43874ead81914284e37efecb662b85c151cc2ed97f323460"),
    "signals.sql": ("841244ca39ec274e3a652a2d7766b2624bdf03b0097772c185a59d8de0cc0520", "42b0bd7daa78da4ac97c77e434b7f3822cfa63eab7e8e45423326d90112f67a0"),
    "schema.sql": ("cf877f0ecf51c505dca76b93aeefe609629c8cd30e573fd43e78048e0bb6d376", "d1abbfde00082328f96b952214ca735b0f538c0511a27b6892c0eada81c598b5"),
    "load_market.py": ("9b30c20ada0823e6b685b3a4be5fca53fc89119c9d8a2bc609614a8f19452725", "e58f0438624dbdeb332ad8962b29001edf62fe7f57752a026029ed49f0b84d01"),
    "update_market.py": ("d0b457ce7d545c42318a5e28ce3e56a8683796ff5f2d975ff103acadc43d5430", "a10515989a26eac4fc6a0ba0c8d93bb662bad7c676d124797bf18f431c1f2255"),
    "install_job.py": ("5b1c0c83fde0b3387f7d456d3de17dad2f36f33a912d60d90a91459cdef3708d", "9e6e955ae5b3ca0fb724372e6d8bf3f3e154e11fcda1dacbe580c640eae64c62"),
    "validation.py": ("b5821fa361427ddc73a40767922029ebe4b8118f0c1fb2be2b7207762175e8af", "18475df24cff10490b0b55112e4dbfb90abe38a98a20b95f7ff59ae8e3dfa55a"),
    "signals_evidence.py": ("817adc6978b446b7727723f295ffce435a848c10352b55e1aa9333a8b6275b63", "cb545d86324bd9ac93694677bf3eb386b2a115680103972f90d75649fd3a8b63"),
    "test_validation.py": ("f5995626b9a137fcdf554cb9fe24fa9a65cf7a44d3e2976931f9af9ebc85b42b", "720642688a19bbf8de50db29eef9293a3d88cba216b267bffd0678f02ed76549"),
    "test_update.py": ("8bd231f88699d150a8f0182b7c198fcc288344e3ada5b7415b9c8a8e2770924a", "8fcb8c23376a989bf9c808d74fd6cf70e3ce2331e8ccc2db7c1cdc15411fca28"),
}


NOT_THERE, TRIES = 113, 40                                               # what `launchctl print` answers for a job that is not loaded; twenty seconds


class Stop(Exception):
    """What is said, and nothing else is done."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def staged(root):
    """{file: its bytes once installed}, made on a copy with the approved patches and files."""
    with tempfile.TemporaryDirectory() as folder:
        for n in FILES:
            shutil.copy(root / MARKET / n, folder)
        for patch in ("V2_3_PROPOSAL_S7/signals.patch", "V2_4_INTEGRATION/followup.patch"):
            if subprocess.run(["patch", "-p1", "-s", "-i", str(root / HISTORY / patch)], cwd=folder, capture_output=True).returncode:
                raise Stop(f"{patch} cannot be put on the files of now")
        for n in ("validation.py", "signals_evidence.py", "test_validation.py"):
            shutil.copy(root / APPROVED / n, folder)
        job = Path(folder) / "install_job.py"
        if job.read_text(encoding="utf-8").count(OLD) != 1:
            raise Stop("the schedule of install_job.py is not the one of now")
        job.write_text(job.read_text(encoding="utf-8").replace(OLD, NEW), encoding="utf-8")
        for n, a, b in TESTS:                                           # two tests that say the hours. The evaluator has its own of 9:05
            text = (Path(folder) / n).read_text(encoding="utf-8")
            if text.count(a) != 1:
                raise Stop(f"{n} is not the one of now")
            (Path(folder) / n).write_text(text.replace(a, b), encoding="utf-8")
        return {n: (Path(folder) / n).read_bytes() for n in FILES}


def state(root, which):
    return [n for n, marks in FILES.items() if sha((root / MARKET / n).read_bytes()) != marks[which]]


def modules(root):
    sys.path.insert(0, str(root / MARKET))
    import install_job
    import load_market
    return install_job, load_market


def client(db):
    """The folder with pg_dump and pg_restore of the same version as the server: with another one, what is saved could not be put back."""
    major = db.info.server_version // 10000
    for folder in (*os.environ.get("PATH", "").split(":"), *(f"{p}/opt/postgresql@{major}/bin" for p in ("/opt/homebrew", "/usr/local")), f"/Applications/Postgres.app/Contents/Versions/{major}/bin", f"/Library/PostgreSQL/{major}/bin"):
        if all((Path(folder) / n).is_file() for n in ("pg_dump", "pg_restore")):
            said = subprocess.run([Path(folder) / "pg_dump", "--version"], capture_output=True, text=True).stdout
            if re.search(rf"\) {major}(\.|\s|$)", said):
                return Path(folder)
    raise Stop(f"pg_dump and pg_restore of PostgreSQL {major} are not on this computer")


def tool(db, name, *args):
    i = db.info
    env = {**os.environ, "PGPASSWORD": i.password or "", "PGHOST": i.host, "PGPORT": str(i.port), "PGUSER": i.user}
    r = subprocess.run([str(client(db) / name), *map(str, args)], env=env, capture_output=True, text=True)
    if r.returncode:
        raise Stop(f"{name} failed: {r.stderr.strip()[-300:]}")
    return r.stdout


def ask(db, sql, *args):
    with db, db.cursor() as q:
        q.execute(sql, args or None)
        return q.fetchall() if q.description else None


def picture(db, schema="market", until=None):
    """{table: (rows, a sum of all their values)}. until: only what was there in that picture, for the signals."""
    out = {}
    for (t,) in ask(db, "SELECT tablename FROM pg_tables WHERE schemaname = %s ORDER BY 1", schema):
        out[t] = [str(x) for x in ask(db, f"SELECT count(*), COALESCE(sum(hashtextextended(x::text, 0)::numeric), 0) FROM {schema}.{t} x")[0]]
    return out


def signals(db, last):
    """The decisions and events of before: nothing may change them."""
    return [[str(x) for x in ask(db, f"SELECT count(*), COALESCE(sum(hashtextextended(x::text, 0)::numeric), 0) FROM market.{t} x WHERE {k} <= %s", n)[0]] for t, k, n in (("signals", "signal_id", last[0]), ("signal_events", "event_id", last[1]))]


@contextmanager
def quiet(load_market):
    """With the lock of the daily job taken: one that starts says that another is running, and ends."""
    path = Path(load_market.source.RAW) / "update.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("the daily job is running: it ends in about two minutes") from None
        yield


def launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def stop_job(install_job):
    """Out of launchd, and its file out of the folder that is read when the session begins: until it is installed again nothing starts it. With the lock taken, so nothing is cut in the middle.

    Only when launchd says that it does not have it. While it has it, or says anything else, it stops here: files, database and that file stay as they are."""
    launchctl("bootout", f"gui/{os.getuid()}/{install_job.NAME}")
    for _ in range(TRIES):                                               # bootout may need a moment to finish
        said = launchctl("print", f"gui/{os.getuid()}/{install_job.NAME}").returncode
        if said == NOT_THERE:
            break
        time.sleep(0.5)
    else:
        raise Stop(f"launchd {'still has the job' if said == 0 else 'does not say whether it has the job'}: it cannot be stopped safely. Files, database and its plist were not touched")
    Path(install_job.PLIST).unlink(missing_ok=True)


def loaded(install_job):
    return launchctl("print", f"gui/{os.getuid()}/{install_job.NAME}").returncode == 0


def start_job(root):
    """The installer of the job that is there now: it writes its file, loads it and waits for its first run."""
    r = subprocess.run([sys.executable, str(root / MARKET / "install_job.py")], capture_output=True, text=True, cwd=root)
    print(r.stdout.strip())
    return r.returncode


def put(root, files):
    for n, data in files.items():
        path = root / MARKET / n
        part = path.with_name(n + ".part")
        part.write_bytes(data)
        shutil.copymode(path, part)
        os.replace(part, path)


CREATE = "import sys; sys.path[:0] = sys.argv[1:]; import load_market as m, signals, store; db = m.connect(); m.create(db); signals.create(db); store.create(db)"


def now():
    return datetime.now(COSTA_RICA)


def version(root):
    """0: files and database are both those of before. 1: both are the installed ones. None: anything else, and with that the job is never started."""
    files = next((k for k in (0, 1) if not state(root, k)), None)
    db = None
    try:
        db = modules(root)[1].connect()
        new, tables, aside, mark = ask(db, """SELECT ARRAY[to_regclass('market.candle_loads') IS NOT NULL, to_regclass('market.loads_noted') IS NOT NULL, to_regnamespace('evaluation') IS NOT NULL],
            (SELECT array_agg(c.relname::text) FROM pg_class c JOIN pg_trigger g ON g.tgrelid = c.oid AND g.tgname = 'only_add' AND g.tgenabled = 'O' WHERE c.relnamespace = to_regnamespace('evaluation')),
            EXISTS (SELECT 1 FROM pg_namespace WHERE nspname IN ('market_aside', 'evaluation_aside')), obj_description(to_regclass('market.signals_now'), 'pg_class')""")[0]
    except Exception:                                                   # what cannot be known is not of any version
        return None
    finally:
        if db is not None:
            db.close()
    base = 0 if not any(new) else 1 if all(new) and set(tables or ()) == TABLES else None
    return files if files is not None and files == base and not aside and mark == f"signals.sql {sha((root / MARKET / 'signals.sql').read_bytes())}" else None


def resume(root, wanted):
    """The job again, only if files and database are of the same version, one of `wanted`. Its schedule is the one of those files."""
    install_job, _ = modules(root)
    if version(root) not in wanted:
        raise Stop("THE JOB IS LEFT STOPPED, and nothing starts it by itself: files and database are not of the same version, or that cannot be known. Do not install it by hand: `rollback` again, once the cause is gone")
    code = start_job(root)
    if not loaded(install_job):
        raise Stop("files and database are right together, but launchd did not take the job: it will when the session begins again, or with install_job.py")
    return code


def needs(root):
    """[(what, None or why not)] before anything is changed. Before its day, neither the database nor its key nor the lock of the job is touched."""
    out = []

    def look(what, why):
        try:
            out.append((what, why() or None))
        except Stop as e:
            out.append((what, str(e)))
        except Exception as e:                                          # the database, a file: said without its text, that could have the address
            out.append((what, type(e).__name__))
    page = root / HISTORY / "V2_3_OPERATION_WINDOW_3.md"
    look("From 3 January 2027, 18:40 Costa Rica", lambda: now() < FROM and "not yet")
    look("Between 9:00 and 20:15", lambda: not 9 * 60 <= now().hour * 60 + now().minute <= 20 * 60 + 15 and "outside Oscar's hours")
    look("Window 3 has its last verdict, written", lambda: not (page.is_file() and re.search(r"^- Verdict: (PASSED|FAILED), final$", page.read_text(encoding="utf-8"), re.M)) and f"{page.name} is not there, or is not final")
    look("The evidence of the seven days is written", lambda: not (root / HISTORY / "V2_1_PUNCTUALITY.md").is_file() and "V2_1_PUNCTUALITY.md is not there")
    look("The files of production are the known ones", lambda: ", ".join(state(root, 0)))
    look("With the approved changes they give the tested ones", lambda: ", ".join(n for n, d in staged(root).items() if sha(d) != FILES[n][1]))
    if any(why for _, why in out):
        return [*out, ("The database and the daily job", "not looked at: what is above comes first")]
    install_job, load_market = modules(root)
    look("No scheduled run in the next 20 minutes", lambda: any(0 <= (h * 60 + m) - (now().hour * 60 + now().minute) <= 20 for h, m in install_job.TIMES) and "wait until it ends")

    def idle():
        path = Path(load_market.source.RAW) / "update.lock"
        if path.is_file():
            with open(path) as lock:                                    # to read: the file does not change
                try:
                    fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
                except BlockingIOError:
                    return "the daily job is running: it ends in about two minutes"
    look("The daily job is not running", idle)

    def database():
        db = load_market.connect()
        try:
            client(db)
            size = ask(db, "SELECT pg_database_size(current_database())")[0][0]
            if shutil.disk_usage(root).free < 3 * size:
                return "there is not enough disk for the backup"
        finally:
            db.close()
    look("The database answers, and can be saved and put back", database)
    look("Files and database are both those of before", lambda: version(root) != 0 and "they are not, or something of this is in already")
    return out


def words_of(text):
    if len(text.strip()) < 15:
        raise Stop("Oscar's words are missing")
    return text.strip()


def folders(root):
    return sorted((p for p in (root / BACKUPS).glob("*") if (p / "manifest.json").is_file()), key=lambda p: p.name)


def save(root, db, words):
    """Files and database, and the proof that the copy can be read. The schedule is in the files: install_job.py writes it."""
    folder = root / BACKUPS / now().strftime("%Y-%m-%d_%H%M%S")
    folder.mkdir(parents=True)
    os.chmod(folder, 0o700)
    for n in FILES:
        shutil.copy2(root / MARKET / n, folder / n)
    dump(db, folder / "database.dump")
    last = ask(db, "SELECT (SELECT COALESCE(max(signal_id), 0) FROM market.signals), (SELECT COALESCE(max(event_id), 0) FROM market.signal_events)")[0]
    value = dict(at=now().isoformat(), words=words, files={n: sha((folder / n).read_bytes()) for n in FILES}, dump=sha((folder / "database.dump").read_bytes()), picture=picture(db), last=list(last), signals=signals(db, last))
    (folder / "manifest.json").write_text(json.dumps(value, indent=1))
    return folder


def dump(db, path):
    there = [n for (n,) in ask(db, "SELECT nspname FROM pg_namespace WHERE nspname IN ('market', 'evaluation')")]
    tool(db, "pg_dump", "-Fc", "-f", path, *(x for n in there for x in ("-n", n)), db.info.dbname)
    os.chmod(path, 0o600)
    listed = tool(db, "pg_restore", "--list", path)
    if any(f"TABLE DATA {n} " not in listed for n in there):
        raise Stop("the copy of the database cannot be read back")


def settle(db):
    """If a former return was cut in the middle, what was set aside is what there was: it comes back first."""
    aside = [n for (n,) in ask(db, "SELECT nspname FROM pg_namespace WHERE nspname IN ('market_aside', 'evaluation_aside')")]
    if aside:
        ask(db, "DROP SCHEMA IF EXISTS market CASCADE; DROP SCHEMA IF EXISTS evaluation CASCADE; " + "; ".join(f"ALTER SCHEMA {n} RENAME TO {n.removesuffix('_aside')}" for n in aside))


def put_back(root, db, folder):
    """Files and database of a backup, both or neither. The database first, with what there is set aside; then the files; and only with both in place what was aside goes away. If anything fails, both stay as they were."""
    value = json.loads((folder / "manifest.json").read_text())
    files, there = {n: (folder / n).read_bytes() for n in FILES}, {n: (root / MARKET / n).read_bytes() for n in FILES}
    if any(sha(d) != value["files"][n] for n, d in files.items()) or sha((folder / "database.dump").read_bytes()) != value["dump"]:
        raise Stop("the backup is not the one that was made")
    settle(db)
    aside = [n for (n,) in ask(db, "SELECT nspname FROM pg_namespace WHERE nspname IN ('market', 'evaluation') ORDER BY 1")]
    try:
        ask(db, "; ".join(f"ALTER SCHEMA {n} RENAME TO {n}_aside" for n in aside))
        tool(db, "pg_restore", "--single-transaction", "--exit-on-error", "-d", db.info.dbname, folder / "database.dump")
        if picture(db) != value["picture"]:
            raise Stop("what was put back is not what was saved")
        put(root, files)
        ask(db, "; ".join(f"DROP SCHEMA {n}_aside CASCADE" for n in aside))      # evaluation has nothing of market, and the other way round neither
    except BaseException:
        try:
            put(root, there)
        finally:                                                        # each one is tried, whatever happened to the other. If one cannot, version() sees it and the job is not started
            db.rollback()
            settle(db)
        raise
    return "files and database are those of the backup, table by table"


def verify(root, folder):
    """[(what, None or why not)] once installed."""
    value, out = json.loads((folder / "manifest.json").read_text()), []
    install_job, load_market = modules(root)
    sys.path[:0] = [str(HERE)]
    import judge_window_4 as j
    validation = j.approved.load().validation
    db = load_market.connect()
    try:
        db.set_session(readonly=True)
        out.append(("The files are the tested ones", ", ".join(state(root, 1)) or None))
        out.append(("Version 3 of the signals, by its first run", None if ask(db, "SELECT max(version) FROM market.signal_versions")[0][0] == 3 else "it has not run"))
        out.append(("The tables of Block 4, protected", None if {t for (t,) in ask(db, "SELECT c.relname FROM pg_class c JOIN pg_trigger g ON g.tgrelid = c.oid AND g.tgname = 'only_add' AND g.tgenabled = 'O' WHERE c.relnamespace = to_regnamespace('evaluation')")} == TABLES else "one is missing"))
        out.append(("Every signal and event of before is the same", None if signals(db, value["last"]) == value["signals"] else "THEY CHANGED: roll back"))
        out.append(("No candle was lost", None if ask(db, "SELECT count(*) FROM market.candles")[0][0] >= int(value["picture"]["candles"][0]) else "THERE ARE FEWER: roll back"))
        text = Path(install_job.LOG).read_text(encoding="utf-8", errors="replace")
        since = datetime.fromisoformat(value["at"])
        runs = [x for x in j.executions(text, validation.log_attempts(text), validation.HERE) if x["start"]["started"] >= since]
        good = [x for x in runs if x["state"] == "ok" and x["start"]["result"] == "ok"]
        out.append(("A run since then ended well, with its follow-up", None if good else "none yet" if not runs else f"the last one: {runs[-1]['start']['result']}, follow-up {runs[-1]['state']}"))
    finally:
        db.close()
    said = launchctl("print", f"gui/{os.getuid()}/{install_job.NAME}").stdout
    times = [tuple(int(x) for x in (re.search(r'"Hour" => (\d+)', b)[1], re.search(r'"Minute" => (\d+)', b)[1])) for b in re.findall(r"descriptor = \{(.*?)\}", said, re.S)]
    out.append(("launchd has the five approved hours, 9:05 among them", None if sorted(times) == TIMES else f"it has {sorted(times)}"))
    return out


def show(rows):
    for what, why in rows:
        print(f"{'NO ' if why else 'OK '} {what}{f': {why}' if why else ''}")
    return not any(why for _, why in rows)


def said(e):
    return str(e) if isinstance(e, Stop) else type(e).__name__


def apply(root, words):
    words = words_of(words)
    if not show(needs(root)):
        raise Stop("nothing was changed")
    install_job, load_market = modules(root)
    db = load_market.connect()
    try:
        folder = failed = None
        with quiet(load_market):
            stop_job(install_job)
            try:
                folder = save(root, db, words)
                print(f"Saved in {folder.relative_to(root)}")
                put(root, staged(root))
                if state(root, 1):
                    raise Stop("the files are not the tested ones")
                r = subprocess.run([sys.executable, "-B", "-c", CREATE, str(root / MARKET), str(root / EVALUATION)], capture_output=True, text=True, cwd=root)
                if r.returncode:
                    raise Stop(f"the tables could not be made: {(r.stderr.strip().splitlines() or ['no reason'])[-1][:200]}")
                value = json.loads((folder / "manifest.json").read_text())
                if signals(db, value["last"]) != value["signals"]:
                    raise Stop("a signal of before changed")
                if version(root) != 1:
                    raise Stop("files and database are not of the same version")
            except BaseException as e:
                failed = said(e)
                undo(root, db, folder)
        if failed is None:
            start_job(root)
            if not loaded(install_job):                                 # it was never started: nothing has run with the new files
                failed = "launchd did not take the job"
                with quiet(load_market):
                    stop_job(install_job)
                    undo(root, db, folder)
    finally:
        db.close()
    if failed is not None:
        print(f"NOT INSTALLED: {failed}")
        resume(root, {0})
        raise Stop("all is as it was, and the job of before is installed again")
    good = show(verify(root, folder))
    print("INSTALLED AND VERIFIED" if good else "INSTALLED, NOT VERIFIED: look at what says NO. `verify` looks again; `rollback` goes back")
    return int(not good)


def undo(root, db, folder):
    """The way back inside an installation that fails. It never goes out as an error: version() decides afterwards whether the job can start."""
    try:
        db.rollback()
        if folder is not None:                                          # without a backup nothing had been changed
            print(f"Going back: {put_back(root, db, folder)}")
    except BaseException as e:
        print(f"IT COULD NOT GO BACK: {said(e)}")


def rollback(root, words):
    words = words_of(words)
    if not folders(root):
        raise Stop("there is no backup")
    folder, failed = folders(root)[-1], None
    install_job, load_market = modules(root)
    db = load_market.connect()
    try:
        with quiet(load_market):
            stop_job(install_job)
            try:
                settle(db)
                dump(db, folder / f"before_going_back_{now():%Y-%m-%d_%H%M%S}.dump")      # what was decided since then is not lost
                print(f"Gone back: {put_back(root, db, folder)}")
                (folder / f"gone_back_{now():%Y-%m-%d_%H%M%S}.txt").write_text(words)
            except BaseException as e:
                failed = said(e)
                print(f"NOT GONE BACK: {failed}")
    finally:
        db.close()
    code = resume(root, {0} if failed is None else {0, 1})
    if failed is not None:
        raise Stop("files, database and schedule are together as they were before trying, and the job goes on")
    return code


def main(args, root=ROOT):
    try:
        if args == ["check"]:
            good = show(needs(root))
            print("READY: it only waits for Oscar's words" if good else "NOT READY. Nothing was changed")
            return int(not good)
        if args == ["verify"]:
            return int(not (folders(root) and show(verify(root, folders(root)[-1]))))
        if len(args) == 2 and args[0] in ("apply", "rollback"):
            return globals()[args[0]](root, args[1])
        print(__doc__)
        return 2
    except Stop as e:
        print("STOP:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
