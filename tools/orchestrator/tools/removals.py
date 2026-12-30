"""python3 tools/removals.py      takes away each control, one by one and in copies, and looks that a test notices it. A minute or two"""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; TMP = tempfile.TemporaryDirectory(); S = Path(TMP.name)
Z,I="test_orchestrator.Zone.","test_orchestrator.Integrity."; W="test_real.Walls."
C="test_orchestrator."
M=[("1 only the zone",'if folder.parent != place or not','if not',Z+"test_only_the_zone"),
("1 real zone",'if ZONE.is_symlink() or not ZONE.is_dir() or Path(os.path.realpath(ZONE)) != ZONE:','if False:',Z+"test_links_do_not_lead_out"),
("1 own jobs as they came",'if own and not bundled(folder, content):','if False:',Z+"test_the_two_jobs_of_the_program_only_as_they_came"),
("1 only two own jobs",'folder.parent == HERE and folder.name in BUNDLED and','HERE in folder.parents and',Z+"test_the_two_jobs_of_the_program_only_as_they_came"),
("2 connected",'        if str(folder) not in connected():\n            sys.exit("Only the pilot is authorized: the owner has not','        if False:\n            sys.exit("Only the pilot is authorized: the owner has not',Z+"test_connected_authorized_and_as_it_was"),
("2 seal",'if line["seal"] != seal(files, job["_tools"]):','if False:',Z+"test_what_changes_has_to_be_authorized_again"),
("2 seal of the python",'return sha(dump([files, used]))','return sha(dump([files]))',Z+"test_another_python_has_to_be_authorized_again"),
("3 ignored",'if git("check-ignore", "-q", "--no-index", p)[0] != 0:','if False:',Z+"test_git_has_to_say_that_it_does_not_see_it"),
("3 registered and in sight",'if code or seen.strip():','if code:',Z+"test_git_has_to_say_that_it_does_not_see_it"),
("4 hard links",' or info.st_nlink != 1:\n                    no',' or False:\n                    no',Z+"test_links_do_not_lead_out"),
("4 what is opened",' or info.st_nlink != 1:\n                    no',' or False:\n                    no',Z+"test_what_is_looked_at_is_what_is_opened"),
("4 kinds",'if not n.endswith(KINDS) or','if',Z+"test_no_repository_key_nor_credential"),
("5 other repos",'if any(is_repository(p) for p in (LOCAL,','if any(False for p in (LOCAL,',Z+"test_another_repository_above_or_inside"),
("6 claude reads",'"(deny file-read-data)", ','',W+"test_nobody_reads_what_is_of_the_user_outside_his_folder"),
("6 claude writes",'"(deny file-write*)", ','',W+"test_claude"),
("6 claude programs",'"(deny process-exec*)", ','',W+"test_claude_starts_no_other_program"),
("6 bench outside",'folder, before = bench(run),','folder, before = run.folder / "implementer",',C+"Limits.test_claude_works_outside_the_repository"),
("6 away",'    if any(is_repository(x) for x in (p, *p.parents)):','    if False:',Z+"test_the_temporary_folder_is_not_the_one_of_a_variable"),
("6 temporary",'TEMP = Path(os.path.realpath(os.confstr(65537)))','TEMP = Path(os.path.realpath(os.environ["TMPDIR"]))',Z+"test_the_temporary_folder_is_not_the_one_of_a_variable"),
("checks mandatory",'passed = verified and state["checks_ok"] is True','passed = verified',I+"test_a_failing_check_stops_the_stage_although_everything_is_verified"),
("final checks",'        if not good:\n            raise Stop("checks"','        if False:\n            raise Stop("checks"',I+"test_the_final_version_passes_the_checks_of_every_stage"),
("accepted by words",'run.problems() and run.accepted()','run.problems() and run.state["status"] == "ACCEPTED"',I+"test_accepted_is_what_the_owner_wrote"),
("state.json",'if copy_ != self.state:','if False:',I+"test_state_json_decides_nothing"),
("extra version",'elif n not in versions:','elif False:',C+"Evidence.test_every_alteration_is_noticed"),
("empty folders",' and all(p.relative_to(folder).as_posix() in parents for p in folder.rglob("*") if p.is_dir())','',C+"Evidence.test_every_alteration_is_noticed"),
("register",'if not run.lines() or not pilot_accepted() or run.problems():','if not run.lines() or not pilot_accepted():',Z+"test_the_register_cannot_be_written_by_hand"),
("python names",'job.get("python", "own") not in PYTHONS or','',Z+"test_a_job_does_not_choose_paths"),
("reads",'any(x not in READS for x in job.get("reads", []))','False',Z+"test_a_job_does_not_choose_paths"),
("python each time",'if tools(job) != job["_tools"]:','if False:',Z+"test_the_python_is_compared_before_each_use"),
("python places",'any(not any(h in p.parents for h in PYTHON_HOMES) for p in places)','False',Z+"test_only_a_python_of_a_known_place"),
("questions count",'question=None, step="implement", round=state["round"] + 1)','question=None, step="implement")',C+"Owner.test_a_question_spends_one_of_the_three"),
("extra usage before",'if extra_usage() is not False:','if False:',C+"Usage.test_extra_usage_on_or_unknown_calls_nobody"),
("extra usage while",'watch=money','watch=None',C+"Usage.test_the_provider_has_to_refuse_extra_usage"),
("sign-in said",'[:1] != ["none"]:','[:1] == ["x"]:',C+"Usage.test_without_saying_how_it_signed_in_it_is_not_taken"),
("7 project",'    if repository() != run.state["repository"]:','    if False:',Z+"test_the_project_changes_while_it_works"),
("7 git starts nothing",'git("for-each-ref"),','git("for-each-ref"), git("diff"),',Z+"test_looking_at_the_project_starts_no_program_of_its_configuration"),
("7 the files themselves",'    for n in filter(None, (parts[4][1] + parts[5][1]).split("\\0")):','    for n in ():',Z+"test_everything_that_git_knows_is_compared"),
("7 references",'git("for-each-ref"),','',Z+"test_everything_that_git_knows_is_compared"),
("altered in the middle",'    problems = run.problems()\n    if problems:','    problems = run.problems()\n    if False:',I+"test_an_alteration_in_the_middle_of_a_run"),
("evidence as a link",'sha(p.read_bytes()) if plain else "not a plain file"','sha(p.read_bytes())',C+"Evidence.test_every_alteration_is_noticed"),
("odd places",'        if self.odd():\n            sys.exit','        if False:\n            sys.exit',C+"Evidence.test_links_in_the_places_where_it_writes"),
("room",'if max(spent) >= ROOM:','if False:',C+"Usage.test_without_room_in_the_included_usage_nobody_is_called"),
("usage unknown",'if "using your subscription" not in said or','if',C+"Usage.test_without_room_in_the_included_usage_nobody_is_called"),
("provider silent",'.get("overageStatus") == "rejected" for r in rows','.get("x") is None for r in rows',C+"Usage.test_the_provider_has_to_refuse_extra_usage"),
("guard",'select.select([fd], [], [], 0.25)[0]','(time.sleep(0.25) or [])',C+"Failures.test_killed_nothing_below_stays_alive"),
("guard, after",'    if not left: break','    break',C+"Failures.test_what_stays_behind_when_the_program_ends_is_ended"),
("lock kept",'(its,) if LEASE is None else (its, LEASE)','(its,)',C+"Failures.test_the_lock_is_kept_until_nothing_is_left"),
("whole python",'whole.update(','(lambda x: 0)(',Z+"test_everything_that_a_python_has_counts"),
("recover",'            write(h, dump(old))\n','            pass\n',C+"Evidence.test_an_interruption_at_any_point_is_taken_back"),
("recover, piece",'            if target and os.path.lexists(target):\n                discard(target)\n','',C+"Evidence.test_an_interruption_at_any_point_is_taken_back"),
("pending outside",'if not re.fullmatch(r"(evidence|versions)/','if False and not re.fullmatch(r"(evidence|versions)/',C+"Evidence.test_what_is_pending_cannot_touch_what_was_there"),
("pending known piece",'raise Stop("altered", "what was pending names a piece that was there")','pass',C+"Evidence.test_what_is_pending_cannot_touch_what_was_there"),
("4 finder",'                if not finder(info):\n                    no(','                if False:\n                    no(',Z+"test_links_do_not_lead_out"),
("4 keys",'if KEYS.search(data) or','if',Z+"test_no_repository_key_nor_credential"),
("4 passwords",'CREDENTIAL.search(data) or','',Z+"test_no_repository_key_nor_credential"),
("4 bare passwords",'or any(not n.endswith(".py") or m[1].isdigit() for m in bare)','',Z+"test_no_repository_key_nor_credential"),
("5 bare",'        if bad or "HEAD" in names:','        if bad:',Z+"test_another_repository_above_or_inside"),
("5 generated",'    if strange(after):','    if False:',Z+"test_what_a_version_cannot_have"),
("7 last call",'        except Failed as e:\n            steady(run)\n','        except Failed as e:\n',Z+"test_a_change_during_a_call_that_fails_stops_the_second_try"),
("7 link of a hook",'            if p.is_symlink():\n                one(','            if False:\n                one(',Z+"test_a_hook_that_is_a_link"),
("stop everywhere",'    run = run or CURRENT\n','',C+"Failures.test_stop_is_heard_before_the_first_agent"),
("group",'if me in rows[x][:2] and x != me','if rows[x][0] == me and x != me',C+"Failures.test_an_orphan_of_the_group_is_ended"),
("narrow git",'READS = dict(git=(','READS = dict(git=(f"{TOOLS}/bin", ',W+"test_not_even_the_rest_of_the_tools"),
]
def go(x):
    k,(name,a,b,test)=x; d=S/str(k); shutil.copytree(R,d,ignore=shutil.ignore_patterns("runs","synthetic",".DS_Store","__pycache__"))
    f=d/"orchestrator.py"; s=f.read_text()
    if s.count(a)<1: return name,"NOT APPLIED"
    f.write_text(s.replace(a,b,1)); r=subprocess.run([sys.executable,"-B","-m","unittest",test],cwd=d/"tests",capture_output=True,text=True)
    return name,"caught" if r.returncode else "ESCAPED"
with ThreadPoolExecutor(8) as p: out=list(p.map(go,[x for x in enumerate(M) if x[1][3]]))
for n,o in out: print(f"{o:12}{n}")
print(sum(o=="caught" for _,o in out),"of",len(out))