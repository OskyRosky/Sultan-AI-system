"""Install or refresh the automatic download on this Mac, run it once and show the result.

  poetry run python "V2/02 Data Platform/market/install_job.py"            install
  poetry run python "V2/02 Data Platform/market/install_job.py" --remove   uninstall

It creates one launchd job, com.sultan.market.update. V1's two jobs are not touched.
"""
import os
import plistlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
NAME = "com.sultan.market.update"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{NAME}.plist"
LOG = REPO / "logs" / "market_update.log"
TIMES = ((7, 10), (9, 30), (10, 10), (14, 10), (18, 10))                             # the Mac's own clock


def plist():
    return dict(
        Label=NAME,
        # caffeinate keeps the Mac awake while the download runs, not before
        ProgramArguments=["/usr/bin/caffeinate", "-i", sys.executable, str(HERE / "update_market.py")],
        WorkingDirectory=str(REPO),
        StartCalendarInterval=[dict(Hour=h, Minute=m) for h, m in TIMES],
        RunAtLoad=True,                                  # also when the owner logs in: covers a Mac that was off
        StandardOutPath=str(LOG),
        StandardErrorPath=str(LOG),
    )


def main():
    domain = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{NAME}"], capture_output=True)
    if "--remove" in sys.argv:
        PLIST.unlink(missing_ok=True)
        print("Removed. The data stays.")
        return 0
    LOG.parent.mkdir(exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(plistlib.dumps(plist()))
    start = LOG.stat().st_size if LOG.is_file() else 0
    for _ in range(5):                                   # bootout may need a moment to finish
        done = subprocess.run(["launchctl", "bootstrap", domain, str(PLIST)], capture_output=True, text=True)
        if done.returncode == 0:
            break
        time.sleep(2)
    else:
        print(f"NOT INSTALLED: {done.stderr.strip()}")
        return 1
    print(f"Installed: every day at {', '.join(f'{h}:{m:02d}' for h, m in TIMES)}. First run in progress, please wait...")
    for _ in range(300):
        time.sleep(2)
        text = LOG.read_bytes()[start:].decode(errors="replace") if LOG.is_file() else ""
        last = [line for line in text.splitlines() if "new candles" in line or "confirmed" in line or "PROBLEM" in line or "RESULT" in line]
        if any("RESULT" in line for line in last):
            print("\n".join(last))
            return 0 if "RESULT: OK" in last[-1] else 1
    print(f"No result after 10 minutes. See {LOG}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
