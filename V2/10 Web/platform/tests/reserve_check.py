"""The reserve of 2026, from the server to the page. INVENTED DATA. Needs the platform built and running.

A copy of the platform is served from a temporary folder with hidden signals added to its data (`can_be_shown` false), some as the database gives them,
with nothing but their asset and timeframe, and others, worse, with everything in them. Every answer and every asset page has to be the same as without them.
  python3 reserve_check.py      Exit code 1 if anything fails.
"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent.parent; A=os.environ.get("SULTAN_URL","http://127.0.0.1:3001"); B="http://127.0.0.1:3099"
get=lambda u:urllib.request.urlopen(u).read(); fail=0
def ok(n,c):
    global fail; fail|=not c; print("ok  " if c else "FAIL",n)
with tempfile.TemporaryDirectory() as d:
    d=Path(d)/"platform"; shutil.copytree(ROOT,d,symlinks=True,ignore=lambda at,names:{n for n in names if n in("cache","dev") or n.endswith(".zip") or n=="node_modules" and Path(at)==ROOT}); (d/"node_modules").symlink_to(ROOT/"node_modules"); added=0; seen=[]
    for f in sorted((d/"src/server/demo/data").glob("*USDT.json")):
        x=json.loads(f.read_text()); model=next((s for s in x["signals"]),None)
        for tf in("4h","1d"):
            x["signals"].append(dict(pair=x["pair"],timeframe=tf,can_be_shown=False,on_chart=False)); added+=1
            if model:
                for side in("bullish","bearish"):                      # in force, issued and drawable, if the filter did not work
                    x["signals"].insert(0,{**model,"timeframe":tf,"side":side,"can_be_shown":False,"on_chart":True,"state":"issued","candle":"2026-12-29T16:00:00Z","published_at":"2026-12-29T20:00:00Z","window_end":"2027-01-03T20:00:00Z","close":123456.78}); added+=1
        f.write_text(json.dumps(x)); seen.append(x["pair"])
    p=subprocess.Popen([str(ROOT/"node_modules/.bin/next"),"start","-H","127.0.0.1","-p","3099"],cwd=d,env={**os.environ,"SULTAN_REPO":str(ROOT.parents[2])},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    try:
        for _ in range(60):
            try: get(B+"/api/v1/status?view=demo"); break
            except Exception: time.sleep(.5)
        routes=["overview","market","health","status",*(f"asset?pair={x}" for x in seen),*(f"series?pair={x}&timeframe={t}" for x in seen for t in("4h","1d"))]
        bad=[r for r in routes if get(f"{A}/api/v1/{r}{'&' if '?' in r else '?'}view=demo")!=get(f"{B}/api/v1/{r}{'&' if '?' in r else '?'}view=demo")]
        ok(f"{added} hidden signals in {len(seen)} assets: the {len(routes)} answers are the same, byte by byte",not bad and added>100 and len(seen)==29); print(bad[:5]) if bad else None
        with sync_playwright() as w:
            b=w.chromium.launch(); g=b.new_page(viewport=dict(width=1440,height=900)); diff=[]
            for x in seen:
                t=[]
                for u in(A,B): g.goto(f"{u}/activo?activo={x}"); g.wait_for_selector("[data-asset]"); g.wait_for_selector("[data-group]"); [g.locator("[data-period]").nth(n).wait_for() for n in(0,1)]; g.wait_for_timeout(500); t.append(g.inner_text("main").replace(g.inner_text("[data-live]"),""))      # the invented price of now goes by the clock of each server
                if t[0]!=t[1] or "123,456" in t[1]: diff.append(x)
            ok("and the 29 asset pages say the same",not diff); print(diff) if diff else None
    finally: os.killpg(p.pid,15); p.wait()
sys.exit(fail)
