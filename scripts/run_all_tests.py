"""One command for the complete local regression suite (no real LLM calls).

Keep the separate CI jobs as per-commit gates. This runner is for milestone
verification; it writes a new consolidated report and never resumes evaluation.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend-ecommerce"
REPORT_ROOT = ROOT / "artifacts" / "test-suite"

COMPILE_TRACKED = """
import pathlib, py_compile, subprocess, sys
root=pathlib.Path.cwd()
cache=pathlib.Path(sys.argv[1])
cache.mkdir(parents=True,exist_ok=True)
paths=subprocess.check_output(['git','ls-files','-z','--','*.py']).decode('utf-8').split('\\0')
files=[p for p in paths if p]
assert files, 'No tracked Python files'
for i,p in enumerate(files):
    py_compile.compile(str(root/p),cfile=str(cache/f'{i}.pyc'),doraise=True)
print(f'Compiled {len(files)} tracked Python source files')
"""

def isolated_env(temp):
    env = dict(os.environ)
    for key in list(env):
        if key.startswith(("AURA_GATEWAY_","AURA_MOMO_","AURA_ZALOPAY_")) or key in {"GOOGLE_API_KEY", "GEMINI_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS",
                "AURA_EMBEDDING_MODEL", "AURA_OLLAMA_URL",
                   "FLASK_SECRET_KEY", "SECRET_KEY", "ZALOPAY_KEY1", "ZALOPAY_KEY2",
                   "MOMO_ACCESS_KEY", "MOMO_SECRET_KEY", "CORS_ORIGINS", "TRUST_PROXY",
                   "FLASK_COOKIE_SECURE", "FLASK_COOKIE_SAMESITE", "MAX_PENDING_ORDERS_PER_USER",
                   "AURA_LLM_DEBUG", "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "WERKZEUG_RUN_MAIN",
                   "AURA_E2E", "AURA_E2E_BACKEND_PORT", "AURA_E2E_MARKER"}:
            env.pop(key, None)
    # Match tests/conftest.py and the independently signed webhook regression.
    # These are public synthetic fixtures, not production credentials.
    env.update(APP_ENV="test", AURA_DB_PATH=str(temp/"aura-pytest-marker.sqlite"),
               CHATBOT_MODE="rules", PYTHON_DOTENV_DISABLED="1", GEMINI_API_KEY="",
               GOOGLE_API_KEY="", GOOGLE_GENAI_USE_VERTEXAI="false",
               RAGAS_DO_NOT_TRACK="true", AURA_SKIP_AUTO_BACKUP="1",
               DISABLE_ORDER_EXPIRY_SCHEDULER="1", ALLOW_PAYMENT_SIMULATION="1",
               SECRET_KEY="full-suite-fixture-only", FLASK_SECRET_KEY="full-suite-fixture-only",
               ZALOPAY_KEY1="pytest-zalopay-key1", ZALOPAY_KEY2="pytest-zalopay-key2",
               MOMO_SECRET_KEY="pytest-momo-secret", FLASK_DEBUG="0",
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               TMPDIR=str(temp), TEMP=str(temp), TMP=str(temp))
    return env

def git_info():
    try:
        commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True,timeout=10).strip()
        dirty = bool(subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=ROOT,text=True,timeout=10).strip())
        return commit, dirty
    except (OSError, subprocess.SubprocessError):
        return None, None

def run_stage(name, command, cwd, env, out, timeout=1200):
    print(f"\nRUN  {name}", flush=True)
    started=time.monotonic()
    log=out/(name+".log")
    row={"name":name,"log":log.name,"exit_code":None}
    try:
        with log.open("wb") as stream:
            completed=subprocess.run(command,cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=timeout,check=False)
        row["exit_code"]=completed.returncode
        row["status"]="PASS" if completed.returncode==0 else "FAIL"
    except (OSError, subprocess.SubprocessError) as exc:
        row["status"]="FAIL"
        row["error"]=str(exc)
    row["seconds"]=round(time.monotonic()-started,3)
    if log.exists():
        # Show the useful test summary; retain complete logs on disk.
        tail=log.read_text(encoding="utf-8",errors="replace").splitlines()
        for line in tail[-(45 if row["status"]=="FAIL" else 12):]:
            print(line,flush=True)
    if row.get("error"):
        print(row["error"],flush=True)
    print(f"{row['status']} {name} ({row['seconds']}s)",flush=True)
    return row

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headed",action="store_true",help="Show Chromium during the E2E stage")
    args=parser.parse_args()
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not __debug__:
        raise RuntimeError("Do not run this suite with python -O; assertions are required.")
    commit,dirty=git_info()
    out=REPORT_ROOT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+"-"+uuid4().hex[:8])
    out.mkdir(parents=True,exist_ok=False)
    stages=[]
    runner_errors=[]
    started=time.monotonic()
    py=sys.executable
    try:
        with tempfile.TemporaryDirectory(prefix="aura-full-suite-") as directory:
            temp=Path(directory).resolve()
            env=isolated_env(temp)
            eval_env={**env,"APP_ENV":"evaluation","AURA_DB_PATH":str(temp/"aura-eval-marker.sqlite")}
            stages.append(run_stage("backend_pytest",[py,"-m","pytest","-q","--basetemp",str(temp/"pytest")],ROOT,env,out))
            stages.append(run_stage("python_compile",[py,"-c",COMPILE_TRACKED,str(temp/"compile")],ROOT,env,out))
            node=shutil.which("node") or "node"
            tests=sorted(str(p.relative_to(FRONTEND)) for p in (FRONTEND/"tests").glob("*.test.mjs"))
            if tests:
                stages.append(run_stage("frontend_unit",[node,"--test",*tests],FRONTEND,env,out))
            else:
                stages.append({"name":"frontend_unit","status":"FAIL","error":"No Node test files found","exit_code":None})
            # A fresh, separate directory for each smoke test; never use U3.5 results.
            for name,flag in [("rag_offline_smoke","--offline"),("rag_dry_run","--dry-run")]:
                stages.append(run_stage(name,[py,"evaluation/run_generation_eval.py",flag,"--sample","10","--results-dir",str(out/name)],ROOT,eval_env,out))
            e2e_root=out/"browser-e2e"
            command=[py,"scripts/run_browser_e2e.py","--report-root",str(e2e_root)]
            if args.headed:
                command.append("--headed")
            # E2E has its own bounded startup/request timeouts and cleanup finally.
            # Do not kill the parent midway and leave its two child servers behind.
            row=run_stage("browser_e2e_and_build",command,ROOT,env,out,timeout=None)
            stages.append(row)
            reports=list(e2e_root.glob("*/report.json"))
            if len(reports)==1:
                try:
                    report=json.loads(reports[0].read_text(encoding="utf-8"))
                    row["e2e_report"]=str(reports[0].relative_to(out))
                    row["e2e_passed"]=report["passed"]
                    row["e2e_failed"]=report["failed"]
                    row["e2e_runner_errors"]=len(report["runner_errors"])
                    if report["git_commit"]!=commit or report["failed"] or report["runner_errors"] or not report["passed"]:
                        row["status"]="FAIL"
                except (OSError,ValueError,KeyError,TypeError) as exc:
                    row["status"]="FAIL"
                    row["error"]="Invalid E2E report: "+str(exc)
            else:
                row["status"]="FAIL"
                row["error"]="Expected exactly one E2E report; found "+str(len(reports))
    except Exception as exc:
        runner_errors.append({"type":type(exc).__name__,"error":str(exc)})
        print("RUNNER ERROR:",exc,flush=True)
    final_commit,final_dirty=git_info()
    if commit is None or final_commit!=commit or final_dirty!=dirty:
        runner_errors.append({"type":"SourceState","error":"Git revision/status unavailable or changed during suite"})
    report={"protocol":"aura-full-regression-v1","git_commit":commit,"tracked_worktree_dirty_at_start":dirty,
            "utc":datetime.now(timezone.utc).isoformat(),"seconds":round(time.monotonic()-started,3),
            "llm_mode":"rules/offline/dry-run; no real judge","stages":stages,
            "passed":sum(x["status"]=="PASS" for x in stages),
            "failed":sum(x["status"]=="FAIL" for x in stages),"runner_errors":runner_errors}
    report["success"]=report["passed"]==6 and report["failed"]==0 and not runner_errors
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"\nFULL SUITE: {report['passed']}/6 stages passed, {report['failed']} failed, {len(runner_errors)} runner errors")
    print(f"Report: {out/'report.json'}",flush=True)
    return 0 if report["success"] else 1

if __name__=="__main__":
    sys.exit(main())
