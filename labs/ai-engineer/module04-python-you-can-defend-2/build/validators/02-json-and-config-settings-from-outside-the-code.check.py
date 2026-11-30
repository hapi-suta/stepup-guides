# Instructor check for load_config. Runs against the learner's code with cases they never
# saw; their own test file plays no part.
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, ".")
try:
    from pgoncall import config as mod
except ImportError:
    import config as mod

work = Path(tempfile.mkdtemp(prefix="config-check-"))
fails = []
HOME_LOG = str(Path.home() / "agentic-ai" / "data" / "postgresql.log")


def with_config(settings, env_log=None, raw=None):
    path = work / f"c{len(os.listdir(work))}.json"
    if raw is not None:
        path.write_text(raw, encoding="utf-8")
    elif settings is not None:
        path.write_text(json.dumps(settings), encoding="utf-8")
    os.environ["PGONCALL_CONFIG"] = str(path)
    os.environ.pop("PGONCALL_LOG", None)
    if env_log is not None:
        os.environ["PGONCALL_LOG"] = env_log
    return mod.load_config()


def rejects(settings=None, raw=None, word=None):
    try:
        with_config(settings, raw=raw)
    except ValueError as e:
        return word is None or word in str(e)
    return False


def check(name, fn):
    try:
        if not fn():
            fails.append(name)
    except Exception as e:  # noqa: BLE001
        fails.append(f"{name} ({type(e).__name__}: {e})")


check("no file gives log_file and top 3",
      lambda: with_config(None) == {"log_file": HOME_LOG, "top": 3})
check("file sets log_file, top stays 3",
      lambda: with_config({"log_file": "/srv/pg.log"}) == {"log_file": "/srv/pg.log", "top": 3})
check("PGONCALL_LOG wins over the file",
      lambda: with_config({"log_file": "/srv/pg.log", "top": 7}, env_log="/env/pg.log")
      == {"log_file": "/env/pg.log", "top": 7})
check("unknown setting rejected and named", lambda: rejects({"logfile": "/x"}, word="logfile"))
check("a password setting is rejected", lambda: rejects({"password": "x"}, word="password"))
check("top as text rejected", lambda: rejects({"top": "3"}, word="top"))
check("negative top rejected", lambda: rejects({"top": -1}))
check("broken JSON rejected", lambda: rejects(raw='{"top": 5,}'))


def fresh_copy():
    first = with_config(None)
    first["top"] = 99
    return with_config(None)["top"] == 3


check("each call returns a fresh copy of the defaults", fresh_copy)
for f in fails:
    print("FAIL:", f)
sys.exit(1 if fails else 0)
