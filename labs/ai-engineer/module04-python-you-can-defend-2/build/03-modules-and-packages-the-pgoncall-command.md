# Build 03: Modules and Packages: the pgoncall Command

**Objective:** Move your three modules into a package called `pgoncall`, break the imports on purpose and fix them, give the package an entry point, describe it in `pyproject.toml`, install it, and run `pgoncall` from any folder and from a brand-new virtual environment.

**Estimated Time:** 45-60 minutes

**Prerequisites:**
- Build 02 finished (`config.py` defines `load_config` and every test passes)

---

## What you are building

Today `~/agentic-ai` is a folder of loose files. `python -c "from logparse import ..."` only works when you are standing in that folder. A **package** is a folder of modules with a name, and an **installed** package works from anywhere. At the end of this build:

```text
~/agentic-ai/
    pyproject.toml          how to install the package, and the command it provides
    pgoncall/
        __init__.py         marks the folder as a package
        logparse.py         Module 03
        report.py           Build 01
        config.py           Build 02
        cli.py              the command line entry point (new)
    tests/                  the tests, now importing from pgoncall
    tools.py  agent.py      the agent from Module 02, unchanged
```

---

## Step 1 - Go to the course folder

On your **ai-lab** server, as **ec2-user**:

```bash
cd ~/agentic-ai
```

---

## Step 2 - Find every import of your modules

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
grep -n -E "^(from|import) (logparse|config|report)" *.py tests/*.py
```

`grep -n` prints matching lines with their line numbers. `-E` allows the `(a|b)` "either-or" pattern. The pattern finds lines that **start** (`^`) with `from` or `import` followed by one of your three module names.

Expected output (yours will differ):

```text
tests/test_config.py:5:from config import DEFAULTS, load_config
tests/test_logparse.py:3:from logparse import count_by_severity, load_log, parse_line
tests/test_report.py:5:from report import write_report
tests/test_top_errors.py:3:from logparse import top_errors
```

This is the list of lines that will break when the modules move. If your list also shows `tools.py` or `agent.py` (because of Module 03's assignment), write those lines down: you fix them in Step 7.

---

## Step 3 - Make the package folder

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
mkdir pgoncall
```

---

## Step 4 - Move the three modules into it

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
mv logparse.py config.py report.py pgoncall/
```

`mv` with several files and a folder at the end moves all of them into that folder. The trailing `/` makes it clear that `pgoncall` is a folder.

---

## Step 5 - Mark the folder as a package

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
touch pgoncall/__init__.py
```

`touch` creates an empty file. A folder with an `__init__.py` is a regular **package**: Python runs this file the first time anything imports `pgoncall`. Yours stays empty.

**Read the docs:** [Python tutorial: Packages](https://docs.python.org/3.12/tutorial/modules.html#packages)

---

## Step 6 - Break the tests

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q
```

Predict first: how many of the test files will even start?

Expected output (yours will differ):

```text
tests/test_config.py:5: in <module>
    from config import DEFAULTS, load_config
E   ModuleNotFoundError: No module named 'config'
...
ERROR tests/test_top_errors.py
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!!
4 errors in 0.09s
```

`ModuleNotFoundError` means Python looked for a module called `config` in every folder on its search path and found none. The file is still there, in `pgoncall/`, but nothing told Python to look there. Every import must now say which package the module is in.

**Read the docs:** [ModuleNotFoundError](https://docs.python.org/3.12/library/exceptions.html#ModuleNotFoundError), [The import system: searching](https://docs.python.org/3.12/reference/import.html#searching)

---

## Step 7 - Fix the imports in the tests

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
sed -i -E 's/^from (logparse|config|report) import/from pgoncall.\1 import/' tests/*.py
```

`sed` edits text with a rule. `-i` changes the files in place, `-E` allows the same either-or pattern as `grep`. The rule `s/old/new/` replaces `from config import` with `from pgoncall.config import`, and the same for the other two: `\1` puts back whichever name matched inside the brackets.

This is one of the few times this track uses a command to edit code: the change is mechanical and identical in four files. If Step 2 also listed `tools.py` or `agent.py`, open each with `vi` now and make the same change by hand.

---

## Step 8 - Run the tests again

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q
```

Expected output (yours will differ):

```text
............................                                             [100%]
28 passed in 0.06s
```

The same tests as at the end of Build 02, passing against the code in its new place. Nothing inside the three modules had to change, because none of them imports another.

---

## Step 9 - Write the entry point

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi pgoncall/cli.py
```

Type this, then save and quit.

```python
import sys

from pgoncall.logparse import severity_summary


def main():
    print(severity_summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

| Line(s) | What it does |
|---|---|
| `from pgoncall.logparse import severity_summary` | The package-qualified import you just fixed in the tests |
| `def main():` | The **entry point**: the one function that runs when someone runs the command |
| `return 0` | The **exit code**. `0` means success to the shell, to cron and to any script that runs your command, the same convention `psql` and `pg_ctl` follow |
| `if __name__ == "__main__":` | Python sets `__name__` to `"__main__"` only in the file you **run**. In a file that is **imported** it is the module's name. So this line means "only when run directly" |
| `sys.exit(main())` | Runs `main` and hands its return value to the shell as the exit code |

**Read the docs:** [`__main__`: top-level code environment](https://docs.python.org/3.12/library/__main__.html), [sys.exit](https://docs.python.org/3.12/library/sys.html#sys.exit)

---

## Step 10 - Run the module

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pgoncall.cli
```

`python -m pgoncall.cli` runs the module `cli` inside the package `pgoncall`, as the main program.

Expected output (yours will differ):

```text
LOG=5 FATAL=5 ERROR=2 WARNING=1 HINT=1 DETAIL=1
```

---

## Step 11 - Import it instead

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -c "import pgoncall.cli; print(pgoncall.cli.__name__)"
```

Predict first: will the severity summary print?

Expected output (yours will differ):

```text
pgoncall.cli
```

Imported, `__name__` is `pgoncall.cli`, not `"__main__"`, so `main()` did not run. That is what lets a test file import `main` and call it on its own terms, which is exactly what Build 04 does. Module 03's assignment hit the opposite problem: importing `agent.py` started the agent.

---

## Step 12 - Describe the project

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi pyproject.toml
```

Type this, then save and quit.

```toml
[build-system]
requires = ["setuptools==84.2.1"]
build-backend = "setuptools.build_meta"

[project]
name = "pgoncall"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
pgoncall = "pgoncall.cli:main"

[tool.setuptools]
packages = ["pgoncall"]
```

| Line(s) | What it does |
|---|---|
| `[build-system]` | Which tool turns this folder into an installable package. `setuptools` is the standard one, pinned to an exact version like your `requirements.txt` |
| `[project]` | The package's name, version and the Python it needs |
| `dependencies = []` | Libraries the package itself needs. None: it uses only the standard library. `pytest` and `anthropic` stay in `requirements.txt`, because they are for you and the agent, not for `pgoncall` |
| `pgoncall = "pgoncall.cli:main"` | Creates a command called `pgoncall` that calls the function `main` in `pgoncall/cli.py` |
| `packages = ["pgoncall"]` | Says exactly which folder to install. Without it, setuptools would see `tools.py`, `agent.py`, `scratch.py` and `tests/` next to each other and refuse to guess |

**Read the docs:** [Writing your pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/), [Entry points specification](https://packaging.python.org/en/latest/specifications/entry-points/), [setuptools: Configuring setuptools using pyproject.toml](https://setuptools.pypa.io/en/latest/userguide/pyproject_config.html)

---

## Step 13 - Install the package in editable mode

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
pip install -e .
```

`pip install .` installs the project in the current folder (`.`). `-e` means **editable**: instead of copying your files into the virtual environment, pip points at them, so every change you save in `pgoncall/` is live without installing again. pip downloads the pinned setuptools into a temporary build area first.

Expected output (yours will differ):

```text
Obtaining file:///home/ec2-user/agentic-ai
  Installing build dependencies ... done
  Checking if build backend supports build_editable ... done
...
Successfully built pgoncall
Installing collected packages: pgoncall
Successfully installed pgoncall-0.1.0
```

You may also see two `[notice]` lines saying a newer pip exists. Ignore them: your pip works, and upgrading it is not part of this build.

**Read the docs:** [pip: Local project installs (editable)](https://pip.pypa.io/en/stable/topics/local-project-installs/)

---

## Step 14 - Go somewhere else

Still on **ai-lab**, as **ec2-user**:

```bash
cd /tmp
```

Every `python -c "from logparse ..."` so far only worked inside `~/agentic-ai`. Now you leave it on purpose.

---

## Step 15 - Run your command from there

Still on **ai-lab**, as **ec2-user**, inside `/tmp`:

```bash
pgoncall
```

Expected output (yours will differ):

```text
LOG=5 FATAL=5 ERROR=2 WARNING=1 HINT=1 DETAIL=1
```

`pip` wrote a small `pgoncall` program into `.venv/bin`, which is on your `PATH` because the virtual environment is active. It imports `pgoncall.cli` and calls `main()`. Your code is now a command, like `psql`.

---

## Step 16 - Make an empty virtual environment

Still on **ai-lab**, as **ec2-user**, inside `/tmp`:

```bash
python3.12 -m venv /tmp/cleanroom
```

A second, empty virtual environment with nothing installed. It is the "fresh server" test: does your package carry everything it needs, or does it only work on the machine where you built it?

---

## Step 17 - Install pgoncall into it

Still on **ai-lab**, as **ec2-user**, inside `/tmp`:

```bash
/tmp/cleanroom/bin/pip install -q ~/agentic-ai
```

Calling the clean environment's own `pip` by its full path installs into that environment, not into your `.venv`. No `-e` this time: the files are copied, as they would be on another server. `-q` keeps pip quiet: if it prints nothing, or only the `[notice]` about a newer pip, it worked.

---

## Step 18 - Run it from the clean environment

Still on **ai-lab**, as **ec2-user**, inside `/tmp`:

```bash
/tmp/cleanroom/bin/pgoncall
```

Expected output (yours will differ):

```text
LOG=5 FATAL=5 ERROR=2 WARNING=1 HINT=1 DETAIL=1
```

It works with nothing installed except your package and the standard library. If it had needed a library you forgot to list in `dependencies`, this is where you would have found out, instead of on the on-call server at 3 a.m.

---

## Step 19 - Remove the clean environment

Still on **ai-lab**, as **ec2-user**, inside `/tmp`:

```bash
rm -rf /tmp/cleanroom
```

`rm -rf` deletes a folder and everything in it without asking. Check the path twice before you press `Enter`: it is the one command in this track that cannot be undone.

---

## What you can now explain

- The difference between a module, a package and an installed package
- Why moving a file breaks its imports, and what `ModuleNotFoundError` means
- What `if __name__ == "__main__":` protects, and who benefits from it
- What each section of `pyproject.toml` is for, and why `pytest` is not in `dependencies`
- What `-e` changes about `pip install`
- Why a clean virtual environment is the cheapest "works on my machine" test there is
