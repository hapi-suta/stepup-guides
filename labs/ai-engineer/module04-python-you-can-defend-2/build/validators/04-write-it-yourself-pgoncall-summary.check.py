# Instructor check for pgoncall summary. Runs against the learner's pgoncall/cli.py with
# cases they never saw; their own test file plays no part.
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, ".")
from pgoncall.cli import main  # noqa: E402

work = Path(tempfile.mkdtemp(prefix="pgoncall-check-"))
os.environ["PGONCALL_CONFIG"] = str(work / "absent.json")
os.environ.pop("PGONCALL_LOG", None)
LOG = work / "pg.log"
LOG.write_text("\n".join([
    "2026-11-05 01:00:00 UTC [100] ERROR:  disk full",
    "2026-11-05 01:00:01 UTC [101] FATAL:  no space left",
    "2026-11-05 01:00:02 UTC [102] ERROR:  disk full",
    "2026-11-05 01:00:03 UTC [103] LOG:  checkpoint",
    "2026-11-05 01:00:04 UTC [104] ERROR:  disk full",
    "2026-11-05 01:00:05 UTC [105] ERROR:  timeout",
    "2026-11-05 01:00:06 UTC [106] WARNING:  slow",
]) + "\n", encoding="utf-8")
QUIET = work / "quiet.log"
QUIET.write_text("2026-11-05 01:00:00 UTC [100] LOG:  all good\n", encoding="utf-8")
fails = []


def run(argv, env=None):
    saved = dict(os.environ)
    os.environ.update(env or {})
    out, err = io.StringIO(), io.StringIO()
    code = None
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
    except SystemExit as stop:
        code = stop.code
    finally:
        os.environ.clear()
        os.environ.update(saved)
    return code, out.getvalue(), err.getvalue()


def check(name, fn):
    try:
        if not fn():
            fails.append(name)
    except Exception as e:  # noqa: BLE001
        fails.append(f"{name} ({type(e).__name__})")


def text_ok():
    code, out, _ = run(["summary", "--log", str(LOG), "--top", "2"])
    return code == 0 and out == (f"log: {LOG}\nrecords: 7\ntop errors:\n"
                                 "  3  disk full\n  1  no space left\n")


def none_ok():
    code, out, _ = run(["summary", "--log", str(QUIET)])
    return code == 0 and out == f"log: {QUIET}\nrecords: 1\ntop errors:\n  (none)\n"


def json_ok():
    code, out, _ = run(["summary", "--log", str(LOG), "--format", "json"])
    r = json.loads(out)
    return code == 0 and r == {"log": str(LOG), "records": 7,
                               "by_severity": {"ERROR": 4, "FATAL": 1, "LOG": 1, "WARNING": 1},
                               "top_errors": [{"message": "disk full", "count": 3},
                                              {"message": "no space left", "count": 1},
                                              {"message": "timeout", "count": 1}]}


def json_none_ok():
    code, out, _ = run(["summary", "--log", str(QUIET), "--format", "json"])
    return code == 0 and json.loads(out)["top_errors"] == []


def config_layers_ok():
    cfg = work / "cfg.json"
    cfg.write_text(json.dumps({"log_file": str(LOG), "top": 1}), encoding="utf-8")
    code, out, _ = run(["summary"], {"PGONCALL_CONFIG": str(cfg)})
    return code == 0 and out.startswith(f"log: {LOG}\nrecords: 7\n") and out.count("\n  ") == 1


def options_win_ok():
    cfg = work / "cfg2.json"
    cfg.write_text(json.dumps({"log_file": str(QUIET), "top": 1}), encoding="utf-8")
    code, out, _ = run(["summary", "--log", str(LOG), "--top", "3"],
                       {"PGONCALL_CONFIG": str(cfg), "PGONCALL_LOG": str(QUIET)})
    return code == 0 and out.startswith(f"log: {LOG}\n") and out.count("\n  ") == 3


def output_ok():
    target = work / "out" / "r.json"
    target.parent.mkdir()
    target.write_text("old", encoding="utf-8")
    code, out, _ = run(["summary", "--log", str(LOG), "--format", "json", "--output", str(target)])
    return (code == 0 and out == f"wrote {target}\n"
            and json.loads(target.read_text(encoding="utf-8"))["records"] == 7
            and os.listdir(target.parent) == ["r.json"])


def missing_ok():
    gone = work / "gone" / "pg.log"
    code, out, err = run(["summary", "--log", str(gone)])
    return code == 1 and out == "" and err.startswith("pgoncall: ") and str(gone) in err


def bad_config_ok():
    cfg = work / "bad.json"
    cfg.write_text('{"top": "x"}', encoding="utf-8")
    code, out, err = run(["summary", "--log", str(LOG)], {"PGONCALL_CONFIG": str(cfg)})
    return code == 1 and out == "" and err.startswith("pgoncall: ")


def usage(argv):
    code, out, _ = run(argv)
    return code == 2 and out == ""


check("text output, --top 2", text_ok)
check("text output with no errors says (none)", none_ok)
check("json output", json_ok)
check("json output with no errors", json_none_ok)
check("log and top come from the config file", config_layers_ok)
check("--log and --top win over config and environment", options_win_ok)
check("--output writes the file, replaces the old one, leaves no .tmp", output_ok)
check("missing log: exit 1, message on stderr only", missing_ok)
check("invalid config: exit 1, message on stderr only", bad_config_ok)
check("--top -1 is a usage error (2)", lambda: usage(["summary", "--log", str(LOG), "--top", "-1"]))
check("--top abc is a usage error (2)", lambda: usage(["summary", "--log", str(LOG), "--top", "abc"]))
check("unknown command is a usage error (2)", lambda: usage(["explode"]))
for f in fails:
    print("FAIL:", f)
sys.exit(1 if fails else 0)
