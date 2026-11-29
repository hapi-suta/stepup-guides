# Instructor check for write_report. Runs against the learner's code with cases they never
# saw; their own test file plays no part. Usage: python - [module]  (default: report, or
# pgoncall.report once Build 03 has moved it).
import importlib
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, ".")
names = sys.argv[1:] or ["pgoncall.report", "report"]
write_report = None
for name in names:
    try:
        write_report = importlib.import_module(name).write_report
        break
    except ImportError:
        continue
if write_report is None:
    print("FAIL: write_report could not be imported from", " or ".join(names))
    sys.exit(1)

work = Path(tempfile.mkdtemp(prefix="report-check-"))
fails = []


def check(name, fn):
    try:
        if not fn():
            fails.append(name)
    except Exception as e:  # noqa: BLE001
        fails.append(f"{name} ({type(e).__name__}: {e})")


def new_file():
    t = work / "a" / "handover.txt"
    t.parent.mkdir()
    r = write_report("line one\nline two\n", t)
    return t.read_text(encoding="utf-8") == "line one\nline two\n" and Path(r) == t


def replaces():
    t = work / "b.txt"
    t.write_text("x" * 5000, encoding="utf-8")
    write_report("short\n", str(t))
    return t.read_text(encoding="utf-8") == "short\n"


def unicode_ok():
    t = work / "c.txt"
    write_report("café ✓\n", t)
    return t.read_bytes() == "café ✓\n".encode("utf-8")


def failure_keeps_old():
    d = work / "d"
    d.mkdir()
    t = d / "r.txt"
    t.write_text("previous good report\n", encoding="utf-8")
    try:
        write_report(12345, t)
    except Exception:  # noqa: BLE001
        pass
    else:
        return False
    return t.read_text(encoding="utf-8") == "previous good report\n" and os.listdir(d) == ["r.txt"]


def failure_raises():
    try:
        write_report(None, work / "e.txt")
    except TypeError:
        return True
    return False


check("writes a new report and returns its path", new_file)
check("replaces a longer old report completely", replaces)
check("writes UTF-8", unicode_ok)
check("a failed write keeps the old report and leaves no .tmp file", failure_keeps_old)
check("a failed write still raises the error", failure_raises)
for f in fails:
    print("FAIL:", f)
sys.exit(1 if fails else 0)
