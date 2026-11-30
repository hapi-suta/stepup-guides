# Build 01: Files and Paths: Write the Report Safely

**Objective:** Find files with `pathlib`, see why `~` and encodings catch people out, watch a report get wiped by a half-finished write, then write `write_report`, a function that replaces a report all at once or not at all, and prove it with tests.

**Estimated Time:** 45-60 minutes

**Prerequisites:**
- Module 03 finished (`python -m pytest -q` passes, `logparse.py` defines `severity_summary`)
- You have read the concept note "How a Python Project Is Put Together"

---

## What you are building

Your agent's tools so far only read. An on-call tool also writes: a summary for the handover, a report for the ticket. Writing has a failure mode reading does not have: a crash in the middle leaves a broken file behind, and the next person reads it.

| Function | Takes | Does | SQL comparison |
|---|---|---|---|
| `write_report(text, path)` | the text and where to put it | writes a temporary file, then swaps it into place in one move | `BEGIN; ... COMMIT;` instead of a half-applied change |

---

## Step 1 - Go to the course folder

On your **ai-lab** server, as **ec2-user**:

```bash
cd ~/agentic-ai
```

---

## Step 2 - Start the Python prompt

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python
```

---

## Step 3 - A path is not just text

Still on **ai-lab**, as **ec2-user**, at the Python `>>>` prompt:

```
>>> from pathlib import Path
>>> home = Path.home()
>>> home
>>> log = home / "agentic-ai" / "data" / "postgresql.log"
>>> log
>>> log.exists()
>>> log.name
>>> log.suffix
>>> log.parent
```

`from pathlib import Path` loads the `Path` type from Python's standard library. `Path.home()` is your home folder. The `/` operator joins path parts, so you never glue strings together with slashes by hand. `.exists()` asks the filesystem, `.name`, `.suffix` and `.parent` take the path apart without touching the disk.

Expected output (yours will differ):

```text
>>> home
PosixPath('/home/ec2-user')
>>> log
PosixPath('/home/ec2-user/agentic-ai/data/postgresql.log')
>>> log.exists()
True
>>> log.name
'postgresql.log'
>>> log.suffix
'.log'
>>> log.parent
PosixPath('/home/ec2-user/agentic-ai/data')
```

`PosixPath` means a Linux-style path. It is a value with its own type, like `str` or `int`, so it knows how to do path things.

**Read the docs:** [pathlib: Object-oriented filesystem paths](https://docs.python.org/3.12/library/pathlib.html)

---

## Step 4 - The tilde belongs to the shell

Still at the Python `>>>` prompt:

```
>>> Path("~/agentic-ai").exists()
>>> Path("~/agentic-ai").expanduser()
>>> Path("~/agentic-ai").expanduser().exists()
```

Predict first: the folder `~/agentic-ai` certainly exists. What will the first line say?

Expected output (yours will differ):

```text
>>> Path("~/agentic-ai").exists()
False
>>> Path("~/agentic-ai").expanduser()
PosixPath('/home/ec2-user/agentic-ai')
>>> Path("~/agentic-ai").expanduser().exists()
True
```

When you type `~` at the shell prompt, **bash** replaces it with your home folder before the command even starts. Python does not. To Python, `~` is just a folder name, and there is no folder called `~` here. `.expanduser()` does the replacement on purpose. Remember this one: it comes back.

**Read the docs:** [Path.expanduser](https://docs.python.org/3.12/library/pathlib.html#pathlib.Path.expanduser)

---

## Step 5 - Read a file, and say how it is encoded

Still at the Python `>>>` prompt:

```
>>> text = log.read_text(encoding="utf-8")
>>> len(text.splitlines())
>>> text.splitlines()[0]
>>> "café".encode("utf-8")
>>> "café".encode("latin-1")
>>> Path("/tmp/cafe.log").write_bytes("café".encode("latin-1"))
>>> Path("/tmp/cafe.log").read_text(encoding="utf-8")
```

`.read_text()` opens the file, reads it all and closes it again. `.splitlines()` cuts the text into a list of lines. `.encode()` shows the bytes that a piece of text becomes on disk. `.write_bytes()` writes raw bytes. The last line reads those bytes back as UTF-8.

Expected output (yours will differ):

```text
>>> len(text.splitlines())
15
>>> text.splitlines()[0]
'2026-11-04 02:00:01 UTC [1201] LOG:  checkpoint starting: time'
>>> "café".encode("utf-8")
b'caf\xc3\xa9'
>>> "café".encode("latin-1")
b'caf\xe9'
>>> Path("/tmp/cafe.log").write_bytes("café".encode("latin-1"))
4
>>> Path("/tmp/cafe.log").read_text(encoding="utf-8")
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  ...
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 3: unexpected end of data
```

A file on disk is bytes. Text is bytes plus an agreement about what they mean, the **encoding**. The same `é` is two bytes in UTF-8 and one byte in Latin-1. Read with the wrong agreement and Python refuses. It is the same problem as a database created with `ENCODING 'LATIN1'` and a client that sends UTF-8. That is why every file in this track is opened with `encoding="utf-8"` written out, instead of trusting the server's default.

**Read the docs:** [Path.read_text](https://docs.python.org/3.12/library/pathlib.html#pathlib.Path.read_text), [Standard encodings](https://docs.python.org/3.12/library/codecs.html#standard-encodings)

---

## Step 6 - Watch a report disappear

Still at the Python `>>>` prompt:

```
>>> old = Path("/tmp/demo-report.txt")
>>> old.write_text("yesterday's good report\n", encoding="utf-8")
>>> old.read_text(encoding="utf-8")
>>> f = open(old, "w", encoding="utf-8")
>>> old.read_text(encoding="utf-8")
>>> f.close()
```

The second line writes a good report. Then `open(old, "w")` opens the same file for writing, and you read it again **before writing anything new**.

Expected output (yours will differ):

```text
>>> old.write_text("yesterday's good report\n", encoding="utf-8")
24
>>> old.read_text(encoding="utf-8")
"yesterday's good report\n"
>>> f = open(old, "w", encoding="utf-8")
>>> old.read_text(encoding="utf-8")
''
```

Opening a file with `"w"` empties it at once. If your program crashed right after that line, yesterday's good report would be gone and no new one written. Anyone reading the file in that moment sees nothing, or half a report. It is an `UPDATE` with no transaction: whatever was done before the crash is what you are left with.

**Read the docs:** [open() and its modes](https://docs.python.org/3.12/library/functions.html#open)

---

## Step 7 - Leave the Python prompt

Still at the Python `>>>` prompt:

```
>>> exit()
```

---

## Step 8 - Make a folder for reports

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
mkdir reports
```

---

## Step 9 - Write write_report in a new file

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi report.py
```

Press `i`, type this, then `Esc`, `:wq`, `Enter`.

```python
import os
from pathlib import Path


def write_report(text, path):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return path
```

| Line(s) | What it does |
|---|---|
| `path = Path(path)` | Accepts a string or a `Path` and makes sure it is a `Path` from here on |
| `tmp = path.with_name(path.name + ".tmp")` | The same folder and name with `.tmp` added: `reports/summary.txt.tmp`. Same folder on purpose, see `os.replace` |
| `with open(tmp, "w", encoding="utf-8") as out:` | Opens the **temporary** file for writing. The real report is not touched yet. `with` closes the file when the block ends, which also pushes everything you wrote out of Python's buffer |
| `out.write(text)` | Writes the text |
| `os.replace(tmp, path)` | Swaps the finished temporary file into the real name in one step. Readers see the old report or the new one, never a mix. This is only guaranteed inside one filesystem, which is why `tmp` is in the same folder |
| `except Exception:` | If anything above failed... |
| `tmp.unlink(missing_ok=True)` | ...delete the half-written temporary file (and do not complain if it was never created)... |
| `raise` | ...then raise the same error again. Cleaning up is not the same as hiding the failure |
| `return path` | Hands back where the report went |

**Read the docs:** [os.replace](https://docs.python.org/3.12/library/os.html#os.replace), [PurePath.with_name](https://docs.python.org/3.12/library/pathlib.html#pathlib.PurePath.with_name), [The with statement](https://docs.python.org/3.12/reference/compound_stmts.html#the-with-statement)

---

## Step 10 - Write a real report

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -c "from logparse import severity_summary; from report import write_report; print(write_report(severity_summary() + '\n', 'reports/summary.txt'))"
```

Your `severity_summary` from Module 03 makes the text, `write_report` puts it on disk, and `print` shows the path it returned. The `+ '\n'` ends the report with a newline, as every text file should.

Expected output (yours will differ):

```text
reports/summary.txt
```

---

## Step 11 - Read the report

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
ls -a reports
```

`ls -a` lists every file in the folder, including hidden ones.

Expected output (yours will differ):

```text
.  ..  summary.txt
```

One file, and no `summary.txt.tmp` left over. The temporary file was renamed, not copied.

---

## Step 12 - A file you may not read

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -c "from logparse import load_log; load_log('/etc/shadow')"
```

`/etc/shadow` holds the server's password hashes and only root may read it. You are asking your log reader to open it as **ec2-user**.

Expected output (yours will differ):

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/home/ec2-user/agentic-ai/logparse.py", line 23, in load_log
    with open(path) as log:
         ^^^^^^^^^^
PermissionError: [Errno 13] Permission denied: '/etc/shadow'
```

A missing file is `FileNotFoundError`, a file you may not read is `PermissionError`. Both are kinds of `OSError`, so one `except OSError` handles both. You will need that in Build 04. If you see no error at all, you are running as root: stop and log in as **ec2-user**.

**Read the docs:** [OS exceptions (PermissionError, FileNotFoundError)](https://docs.python.org/3.12/library/exceptions.html#os-exceptions)

---

## Step 13 - Paste the tests for write_report

This is a supplied test file, so it is pasted, not typed. Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
cat > tests/test_report.py <<'EOF'
import os

import pytest

from report import write_report


def test_write_report_writes_the_text(tmp_path):
    target = tmp_path / "summary.txt"
    write_report("FATAL=5\n", target)
    assert target.read_text(encoding="utf-8") == "FATAL=5\n"


def test_write_report_replaces_an_old_report(tmp_path):
    target = tmp_path / "summary.txt"
    target.write_text("old\n", encoding="utf-8")
    write_report("new\n", target)
    assert target.read_text(encoding="utf-8") == "new\n"


def test_failed_write_keeps_the_old_report(tmp_path):
    target = tmp_path / "summary.txt"
    target.write_text("old\n", encoding="utf-8")
    with pytest.raises(TypeError):
        write_report(None, target)
    assert target.read_text(encoding="utf-8") == "old\n"


def test_failed_write_leaves_no_temporary_file(tmp_path):
    target = tmp_path / "summary.txt"
    write_report("ok\n", target)
    with pytest.raises(TypeError):
        write_report(None, target)
    assert os.listdir(tmp_path) == ["summary.txt"]


def test_write_report_accepts_a_string_path(tmp_path):
    target = tmp_path / "summary.txt"
    assert write_report("x\n", str(target)) == target
EOF
```

| Line(s) | What it does |
|---|---|
| `tmp_path` | A fresh empty folder pytest creates for each test, so tests never touch your real `reports/` |
| `write_report(None, target)` | `None` is not text, so `out.write(None)` raises `TypeError` in the middle of the write: a crash you can repeat on demand |
| `assert target.read_text(...) == "old\n"` | The claim of this whole build: a failed write leaves the old report exactly as it was |
| `os.listdir(tmp_path) == ["summary.txt"]` | And it leaves no `.tmp` file behind |

**Read the docs:** [pytest: tmp_path](https://docs.pytest.org/en/stable/how-to/tmp_path.html)

---

## Step 14 - Run the new tests

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q tests/test_report.py
```

Expected output (yours will differ):

```text
.....                                                                    [100%]
5 passed in 0.03s
```

To see that `test_failed_write_keeps_the_old_report` really checks something, change `open(tmp, "w", ...)` to `open(path, "w", ...)` in `report.py`, run the tests, watch two fail, then put `tmp` back.

---

## Step 15 - Write a sixth test yourself

<!-- solo -->

No code is given for this step. Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi tests/test_report.py
```

At the bottom, with two blank lines above it, write a test named `test_missing_folder_raises`. Its claim: writing a report into a folder that does not exist (for example `tmp_path / "no-such-folder" / "summary.txt"`) raises `FileNotFoundError`. You wrote a test with `pytest.raises` in Module 03. Save and quit.

---

## Step 16 - Run every test

<!-- solo -->

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q
```

With no file name, pytest runs every test in the project: Module 03's and the six new ones.

Expected output (yours will differ):

```text
...................                                                      [100%]
19 passed in 0.03s
```

Your number may be higher if you added tests in Module 03's assignment. What matters is that nothing fails.

---

## What you can now explain

- Why `Path("~/x")` does not exist for Python when `ls ~/x` works in the shell
- What an encoding is, and why you write `encoding="utf-8"` instead of trusting the default
- What `open(path, "w")` does to a file before you write a single byte
- How `write_report` makes sure a reader sees the old report or the new one, never half of one
- Why the `except` block ends with `raise`
