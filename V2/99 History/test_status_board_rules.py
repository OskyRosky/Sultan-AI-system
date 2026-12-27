"""Check that build_status_board.py enforces the block cycle.

Every case runs in a temporary copy; the real documents are never changed. The
cases assume the V2.0 state of 2026-12-26 (MASTER_STATUS rev 0.14).
Usage: python3 test_status_board_rules.py
"""
import shutil,subprocess,sys,tempfile,re
from pathlib import Path
SRC=Path(__file__).resolve().parent.parent; M,L,R="MASTER_STATUS.md","V2_DECISION_LOG.md","V2_0_PLANNING_AND_DECISIONS.md"
bad=0
def run(name,edits,expect,args=(),build_first=False,board=None):
    global bad
    with tempfile.TemporaryDirectory() as t:
        v=Path(t)/"V2"; shutil.copytree(SRC,v); h=v/"99 History"
        for f,fn in edits:
            p=h/f; old=p.read_text() if p.exists() else ""; new=fn(old); assert new!=old,(name,f); p.write_text(new)
        if board: b=v/"STATUS_BOARD.html"; o=b.read_text(); n=board(o); assert n!=o,name; b.write_text(n)
        x=subprocess.run([sys.executable,str(h/"build_status_board.py"),*args],capture_output=True,text=True)
        msg=(x.stdout+x.stderr).strip(); ok=(x.returncode==0)==(expect is None) and (expect is None or expect in msg)
        bad+=not ok; print("PASS" if ok else "FAIL","| rc",x.returncode,"|",name,"|",msg[:190])
ph=lambda p,blk="V2.0":(M,lambda s:re.sub(rf"(\| {re.escape(blk)} \|.*?\| )(In progress|Not started)( \|)",rf"\g<1>{p}\3",s,count=1))
alldone=(R,lambda s:re.sub(r"\| — \| Open \|","| [log](V2_DECISION_LOG.md) | Done |",s))
def gate(g,by,d="2026-12-26",f=R): return (f,lambda s:s.replace(f"| {g} | — | — | Not given |",f"| {g} | {d} | {by} | test |"))
aud=lambda who,crit,v:(R,lambda s:s+f"| 2026-12-26 | {who} | {crit} | {v} | test |\n")
cell=lambda frm,to:(R,lambda s:re.sub(rf"(\| (?:Done|Open) \| ){frm} \|",rf"\1{to} |",s))
setc=lambda n,v:(R,lambda s:re.sub(rf"(?m)^(\| {n} \| .*\| Done \| )\w+ \|$",rf"\g<1>{v} |",s))
dl=gate("Delivered","Claude (General)"); acc=gate("Accepted","Owner")
dec=lambda n:(L,lambda s:s.replace("| OPEN |","| DECIDED 2026-12-26 |",n))
undecided=lambda *ids:(L,lambda s:re.sub(rf"(?m)^(\| (?:{'|'.join(ids)}) \|.*\| )DECIDED \S+ \|$",r"\1OPEN |",s))
IMP="V2_2_TEST.md"
rec=lambda auth:(IMP,lambda s:f"""# t
## Gates
| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-26 | Claude (General) | t |
| Authorized | {auth} | t |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |
## Acceptance criteria
| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | t | — | Open | Pending |
## Audit record
| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |
""")
link=(M,lambda s:re.sub(r"(\| V2\.2 \|.*\| )— \|",r"\1[r](V2_2_TEST.md) |",s,count=1))
print("-- reported audit cases")
run("Delivered with criteria open",[ph("Delivered"),dl],"2 of 7 criteria still open")
run("Accepted, all Verified, empty audit record, no acceptance",[ph("Accepted"),alldone,cell("Pending","Verified")],"audit record says Pending")
run("Accepted, verdicts recorded, 'Not given'",[ph("Accepted"),alldone,dl,aud("Owner and ChatGPT","All","Verified"),cell("Pending","Verified")],"needs a dated Accepted gate")
run("--check, visible 0 of 8 changed to 8 of 8",[],"does not match",["--check"],board=lambda s:s.replace("0 of 8","8 of 8"))
run("--check, link altered",[],"does not match",["--check"],board=lambda s:s.replace("V2_D1_","V2_D2_",1))
run("--check, source changed",[(M,lambda s:s.replace("review the V2.1 scope","review something else"))],"does not match",["--check"])
run("--check, untouched",[],None,["--check"])
print("-- other rejections")
run("Done without evidence link",[(R,lambda s:s.replace("| — | Open |","| trust me | Done |",1))],"without a link")
run("Broken evidence link",[(R,lambda s:s.replace("(V2_D1_HIST","(V2_DX_HIST"))],"does not reach")
run("Audited without verdicts",[ph("Audited"),alldone,dl],"without a Verified verdict")
run("Claude as auditor",[aud("Claude","1","Verified")],"cannot audit")
run("Accepted by Claude",[ph("Accepted"),alldone,dl,aud("Owner","All","Verified"),cell("Pending","Verified"),gate("Accepted","Claude (General)")],"must be given by Owner")
run("Rejected but phase unchanged",[aud("ChatGPT","4","Rejected"),setc(4,"Rejected")],"rejection means Returned")
run("Rejection hidden as Pending",[aud("ChatGPT","4","Rejected"),setc(4,"Pending")],"audit record says Rejected")
run("Impossible date",[ph("Delivered"),alldone,gate("Delivered","Claude (General)","2026-13-40")],"not a YYYY-MM-DD")
run("V2.2 authorized with only D1 decided",[undecided("D2","D3"),rec("2026-12-26 | Owner"),link,ph("Authorized","V2.2")],"D2, D3 is undecided")
run("V2.2 in progress, D1-D3 decided, no authorization",[rec("— | —"),link,ph("In progress","V2.2")],"needs a dated Authorized gate")
run("V2.1 as drafted, moved to in progress without authorization",[(M,lambda s:s.replace("| D1 | Scoped |","| D1 | In progress |"))],"needs a dated Authorized gate")
run("Decision row deleted",[(L,lambda s:re.sub(r"\| D2 \|.*\n","",s)),(L,lambda s:s.replace("| OPEN |","| DECIDED 2026-12-26 |")),rec("2026-12-26 | Owner"),link,ph("Authorized","V2.2")],"D2 is undecided")
link5=(M,lambda s:re.sub(r"(\| V2\.5 \|.*\| )— \|",r"\1[r](V2_2_TEST.md) |",s,count=1))
run("V2.5 outside delivery, all decided and authorized",[rec("2026-12-26 | Owner"),link5,ph("Authorized","V2.5")],"outside the first delivery")
print("-- valid paths")
run("Delivered complete",[ph("Delivered"),alldone,dl],None)
run("Returned with recorded rejection",[ph("Returned"),alldone,dl,aud("ChatGPT","3","Rejected"),setc(3,"Rejected")],None)
run("Redelivered after rejection",[ph("Delivered"),alldone,dl,aud("ChatGPT","4","Rejected"),setc(4,"Pending")],None)
run("Audited",[ph("Audited"),alldone,dl,aud("Owner and ChatGPT","All","Verified"),cell("Pending","Verified")],None)
run("Accepted by Owner",[ph("Accepted"),alldone,dl,aud("Owner and ChatGPT","All","Verified"),cell("Pending","Verified"),acc],None)
run("V2.2 scoped, not authorized",[rec("— | —"),link,ph("Scoped","V2.2")],None)
run("V2.2 authorized, D1-D3 decided",[rec("2026-12-26 | Owner"),link,ph("Authorized","V2.2")],None)
print("unexpected results:",bad); sys.exit(bool(bad))
